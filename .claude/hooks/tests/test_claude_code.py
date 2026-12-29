import json
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
REPO = HOOKS.parents[1]
SETTINGS = REPO / ".claude" / "settings.json"
sys.path.insert(0, str(HOOKS))
import claude_code  # noqa: E402

SALTEO = "import pytest\n\n@pytest.mark.skip\ndef test_algo():\n    pass\n"
SPEC = "# Spec 009 · Algo\n\n- **Historia de Jira:** MDA-9 · Algo\n"
PARAMETRIZADO = 'import pytest\n\n\n@pytest.mark.parametrize("n", [1])\ndef test_x(n):\n    assert n\n'


@pytest.fixture(autouse=True)
def sin_proyecto_de_claude(monkeypatch):
    # Si los tests corren dentro de Claude Code, CLAUDE_PROJECT_DIR apunta a otro lado.
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def git_en(carpeta):
    def git(*args):
        subprocess.run(["git", *args], cwd=carpeta, check=True, capture_output=True)
    return git


def repo_en_rama(carpeta, rama, monkeypatch):
    """Un repo de prueba como raíz del proyecto, parado en `rama`, con el spec de MDA-9."""
    git = git_en(carpeta)
    git("init", "-q", "-b", rama)
    git("-c", "user.name=Prueba", "-c", "user.email=prueba@ejemplo.com", "commit", "-q", "--allow-empty", "-m", "inicio")
    spec = carpeta / "specs" / "009-algo" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(SPEC, encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(carpeta))
    return carpeta


def repo_con_worktree(carpeta, rama_principal, rama_worktree, monkeypatch, afuera=False):
    """Un repo en carpeta/principal como carpeta de la sesión, parado en `rama_principal`, con el spec
    de MDA-9 commiteado, y un worktree parado en `rama_worktree`: en .claude/worktrees/prueba, donde
    los crea Claude Code, o con `afuera`, en carpeta/hermano (git worktree add ../hermano)."""
    principal = carpeta / "principal"
    principal.mkdir()
    git = git_en(principal)
    git("init", "-q", "-b", rama_principal)
    spec = principal / "specs" / "009-algo" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(SPEC, encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=Prueba", "-c", "user.email=prueba@ejemplo.com", "commit", "-q", "-m", "inicio")
    worktree = carpeta / "hermano" if afuera else principal / ".claude" / "worktrees" / "prueba"
    git("worktree", "add", "-q", "-b", rama_worktree, str(worktree))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(principal))
    return principal, worktree


@pytest.fixture
def fase(tmp_path, monkeypatch):
    return repo_en_rama(tmp_path, "MDA-9-algo", monkeypatch)


@pytest.fixture
def sin_fase(tmp_path, monkeypatch):
    return repo_en_rama(tmp_path, "otra-cosa", monkeypatch)


def evento(herramienta, cwd=REPO, **entrada):
    return {"hook_event_name": "PreToolUse", "tool_name": herramienta, "tool_input": entrada, "cwd": str(cwd)}


def decision(evento_):
    return claude_code.decidir(evento_)[0]


def correr(entrada):
    """Corre el adaptador como lo corre Claude Code: evento por stdin, respuesta por stdout."""
    datos = entrada if isinstance(entrada, bytes) else entrada.encode("utf-8")
    resultado = subprocess.run([sys.executable, str(HOOKS / "claude_code.py")], input=datos, capture_output=True)
    assert resultado.returncode == 0
    return resultado.stdout.decode("ascii")


# --- Terminal: comandos.py -------------------------------------------------------------------------

@pytest.mark.parametrize("herramienta, comando", [
    ("Bash", "git push origin main"),
    ("Bash", "git push --force origin evals"),
    ("Bash", "cat .env"),
    ("Bash", "git commit --no-verify -m x"),
    ("PowerShell", "Remove-Item -Recurse -Force app"),
    ("Monitor", "tail -f .env"),  # Monitor corre comandos de shell, como Bash
])
def test_comandos_que_nunca_se_frenan(herramienta, comando):
    assert decision(evento(herramienta, command=comando)) == "deny"


def test_push_de_una_rama_pide_ok(fase):
    assert decision(evento("Bash", cwd=fase, command="git push -u origin MDA-9-algo")) == "ask"


@pytest.mark.parametrize("comando", ["ls -la", "python -m pytest -q", "git status"])
def test_comandos_comunes_no_objeta(comando):
    assert decision(evento("Bash", command=comando)) is None


# --- Lecturas: contexto.py -------------------------------------------------------------------------

@pytest.mark.parametrize("ruta", [
    str(REPO / ".env"),
    str(Path(REPO.anchor, "otro-repo", ".env")),  # una ruta absoluta del sistema donde corre el test
    str(REPO / ".env.local"),
    str(REPO / "secrets" / "token.txt"),
    str(REPO / "certs" / "servidor.pem"),
    str(REPO / ".cursor" / "mcp.json"),
])
def test_lecturas_de_secretos_se_frenan(ruta):
    assert decision(evento("Read", file_path=ruta)) == "deny"


@pytest.mark.parametrize("ruta", [str(REPO / ".env.example"), str(REPO / "app" / "main.py")])
def test_lecturas_comunes_no_objeta(ruta):
    assert decision(evento("Read", file_path=ruta)) is None


@pytest.mark.parametrize("entrada", [{"path": ".env"}, {"glob": "*.pem"}, {"path": "secrets/"}])
def test_grep_sobre_secretos_se_frena(entrada):
    assert decision(evento("Grep", pattern="clave", **entrada)) == "deny"


def test_grep_comun_no_objeta():
    assert decision(evento("Grep", pattern="def ", path=str(REPO / "app"))) is None


# rg --glob pasa por encima de .gitignore y de los ocultos: con «.env*», Grep lee el .env. Claude Code
# separa los patrones por espacios y comas fuera de llaves. «*.json» alcanza un mcp.json: se frena,
# aunque eso también frene buscar en todos los JSON (Límites conocidos del PR).
@pytest.mark.parametrize("glob", [".env*", "*.env*", "{.env,*.py}", "**/.env", "secrets/*", "*",
                                  "*.py .env*", "*.py,.env*", "*.json", "**/*.json"])
def test_un_glob_de_grep_que_alcanza_secretos_se_frena(glob):
    assert decision(evento("Grep", pattern="clave", path=str(REPO), glob=glob)) == "deny"


@pytest.mark.parametrize("glob", ["*.py", "**/*.md", "!.env*", "*.example", "tests/**", "*.{py,md}", "*.py !.env*",
                                  ".claude/*.json"])
def test_un_glob_de_grep_comun_no_objeta(glob):
    assert decision(evento("Grep", pattern="def ", path=str(REPO), glob=glob)) is None


# --- Escrituras: contexto.py, spec_primero.py y tests_sin_skip.py ----------------------------------

def test_escribir_un_env_se_frena(fase):
    assert decision(evento("Write", file_path=str(fase / ".env"), content="CLAVE=1")) == "deny"


def test_escribir_un_test_con_skip_se_frena(fase):
    assert decision(evento("Write", file_path=str(fase / "tests" / "test_x.py"), content=SALTEO)) == "deny"


def test_multiedit_que_agrega_un_skip_se_frena(fase):
    edits = [{"old_string": "a", "new_string": "b"}, {"old_string": "def test_x", "new_string": "@pytest.mark.xfail\ndef test_x"}]
    assert decision(evento("MultiEdit", file_path=str(fase / "tests" / "test_x.py"), edits=edits)) == "deny"


@pytest.mark.parametrize("fin_de_linea", ["\n", "\r\n"])
def test_un_edit_que_completa_un_skip_en_su_linea_se_frena(fase, fin_de_linea):
    # El Edit cambia solo «parametrize(...)» por «skip»: el «@pytest.mark.» ya estaba en la línea.
    archivo = fase / "tests" / "test_x.py"
    archivo.parent.mkdir()
    archivo.write_bytes(PARAMETRIZADO.replace("\n", fin_de_linea).encode("utf-8"))
    entrada = {"old_string": 'parametrize("n", [1])', "new_string": "skip"}
    assert decision(evento("Edit", file_path=str(archivo), **entrada)) == "deny"


def test_un_multiedit_que_completa_un_skip_en_su_linea_se_frena(fase):
    archivo = fase / "tests" / "test_x.py"
    archivo.parent.mkdir()
    archivo.write_text(PARAMETRIZADO, encoding="utf-8")
    edits = [{"old_string": "assert n", "new_string": "assert n == 1"}, {"old_string": 'parametrize("n", [1])', "new_string": "xfail"}]
    assert decision(evento("MultiEdit", file_path=str(archivo), edits=edits)) == "deny"


def test_editar_otra_linea_de_un_archivo_no_objeta(fase):
    # Mira las líneas que cambian, no el archivo entero.
    archivo = fase / "tests" / "test_x.py"
    archivo.parent.mkdir()
    archivo.write_text(SALTEO, encoding="utf-8")
    assert decision(evento("Edit", file_path=str(archivo), old_string="pass", new_string="assert True")) is None


def test_sacar_un_skip_no_se_frena(fase):
    ruta = str(fase / "tests" / "test_x.py")
    assert decision(evento("Edit", file_path=ruta, old_string="@pytest.mark.skip\n", new_string="")) is None


def test_codigo_fuera_de_la_rama_de_una_fase_se_frena(sin_fase):
    assert decision(evento("Write", file_path=str(sin_fase / "app" / "x.py"), content="x = 1\n")) == "deny"


def test_codigo_en_la_rama_de_una_fase_con_spec_no_objeta(fase):
    assert decision(evento("Write", file_path=str(fase / "app" / "x.py"), content="x = 1\n")) is None


@pytest.mark.parametrize("ruta", [
    ".claude/settings.json",
    ".claude/hooks/claude_code.py",
    "docs/nota.md",
    "gates/trazabilidad.py",
    "evals/inspect_spec.py",
])
def test_el_harness_y_los_docs_quedan_libres(sin_fase, ruta):
    assert decision(evento("Write", file_path=str(sin_fase / ruta), content=SALTEO)) is None


def test_un_archivo_fuera_del_proyecto_no_es_codigo_de_una_fase(sin_fase, tmp_path_factory):
    afuera = tmp_path_factory.mktemp("afuera") / "notas.txt"
    assert decision(evento("Write", file_path=str(afuera), content="x")) is None


def test_herramientas_que_no_mira_no_objeta():
    assert decision(evento("Glob", pattern="**/.env")) is None


# --- Worktrees de Claude Code (.claude/worktrees/): se miran como un repo, con su rama ------------

@pytest.mark.parametrize("sesion", ["principal", "worktree"])
def test_en_un_worktree_un_test_con_skip_se_frena(tmp_path, monkeypatch, sesion):
    principal, worktree = repo_con_worktree(tmp_path, "MDA-9-algo", "MDA-9-otra", monkeypatch)
    cwd = principal if sesion == "principal" else worktree
    assert decision(evento("Write", cwd=cwd, file_path=str(worktree / "tests" / "test_a.py"), content=SALTEO)) == "deny"


@pytest.mark.parametrize("sesion", ["principal", "worktree"])
def test_en_un_worktree_manda_la_rama_del_worktree(tmp_path, monkeypatch, sesion):
    # El checkout principal está en una fase con spec; el worktree no, y es el que cuenta.
    principal, worktree = repo_con_worktree(tmp_path, "MDA-9-algo", "otra-cosa", monkeypatch)
    cwd = principal if sesion == "principal" else worktree
    assert decision(evento("Write", cwd=cwd, file_path=str(worktree / "app" / "x.py"), content="x = 1\n")) == "deny"


def test_en_un_worktree_de_una_fase_con_spec_no_objeta(tmp_path, monkeypatch):
    principal, worktree = repo_con_worktree(tmp_path, "otra-cosa", "MDA-9-algo", monkeypatch)
    assert decision(evento("Write", cwd=worktree, file_path=str(worktree / "app" / "x.py"), content="x = 1\n")) is None


def test_un_worktree_en_otra_carpeta_tambien_se_mira(tmp_path, monkeypatch):
    principal, worktree = repo_con_worktree(tmp_path, "MDA-9-algo", "otra-cosa", monkeypatch, afuera=True)
    assert decision(evento("Write", cwd=principal, file_path=str(worktree / "app" / "x.py"), content="x = 1\n")) == "deny"


def test_un_repo_ajeno_no_es_codigo_de_una_fase(fase, tmp_path_factory):
    # Tampoco si la sesión hizo cd a ese repo: no comparte el .git con el proyecto.
    ajeno = tmp_path_factory.mktemp("ajeno")
    git_en(ajeno)("init", "-q", "-b", "otra-cosa")
    assert decision(evento("Write", cwd=ajeno, file_path=str(ajeno / "app" / "x.py"), content="x = 1\n")) is None


# --- Falla cerrado (comandos, contexto) y falla abierto (spec_primero, tests_sin_skip) -------------

@pytest.fixture
def hooks_rotos(tmp_path, monkeypatch):
    """Hooks de Cursor que se rompen al cargar: un error del hook, no una decisión."""
    carpeta = tmp_path / "hooks"
    carpeta.mkdir()
    for script in ("comandos.py", "contexto.py", "spec_primero.py", "tests_sin_skip.py"):
        (carpeta / script).write_text("raise RuntimeError('hook roto')\n", encoding="utf-8")
    monkeypatch.setattr(claude_code, "HOOKS_CURSOR", carpeta)
    return carpeta


def contexto_que_anda(carpeta):
    (carpeta / "contexto.py").write_text("def decidir(ruta):\n    return 'allow', ''\n", encoding="utf-8")


def test_si_comandos_se_rompe_se_frena(hooks_rotos):
    assert decision(evento("Bash", command="ls")) == "deny"


def test_si_contexto_se_rompe_se_frena(hooks_rotos):
    assert decision(evento("Read", file_path=str(REPO / "app" / "main.py"))) == "deny"


def test_un_print_de_un_hook_no_se_mezcla_con_la_respuesta(hooks_rotos, capsys):
    # stdout es el canal de la respuesta a Claude Code: un texto antes del JSON haría perder el deny.
    (hooks_rotos / "comandos.py").write_text(
        "import re\nCON_OK = re.compile(r'(?!x)x')\n\n\ndef rama_actual(cwd):\n    return ''\n\n\n"
        "def decidir(comando, rama=''):\n    print('debug:', comando)\n    return 'deny', 'prueba'\n",
        encoding="utf-8")
    assert decision(evento("Bash", command="ls")) == "deny"
    assert capsys.readouterr().out == ""


def test_si_git_se_cuelga_un_push_se_frena(monkeypatch):
    llamadas = []

    def colgado(*args, **kwargs):
        llamadas.append(kwargs)
        raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout"))

    monkeypatch.setattr(subprocess, "run", colgado)
    assert decision(evento("Bash", command="git push -u origin una-rama")) == "deny"
    # Sin timeout, un git colgado agotaría el de Claude Code, que deja pasar.
    assert llamadas and llamadas[0].get("timeout")


def test_si_spec_primero_y_tests_sin_skip_se_rompen_no_objeta(hooks_rotos, fase):
    contexto_que_anda(hooks_rotos)
    assert decision(evento("Write", file_path=str(fase / "tests" / "test_x.py"), content=SALTEO)) is None


def test_si_spec_primero_se_cuelga_no_objeta_al_vencer_el_limite(hooks_rotos, sin_fase, monkeypatch):
    contexto_que_anda(hooks_rotos)
    (hooks_rotos / "tests_sin_skip.py").write_text("def decidir(rutas, contenido):\n    return 'allow', ''\n", encoding="utf-8")
    (hooks_rotos / "spec_primero.py").write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    monkeypatch.setattr(claude_code, "LIMITE", 1)
    inicio = time.monotonic()
    assert decision(evento("Write", file_path=str(sin_fase / "app" / "x.py"), content="x = 1\n")) is None
    assert time.monotonic() - inicio < 30


# --- Contrato con Claude Code (stdin/stdout) --------------------------------------------------------

def test_un_deny_sale_en_el_formato_de_claude_code():
    salida = json.loads(correr(json.dumps(evento("Bash", command="git push origin main"))))
    propia = salida["hookSpecificOutput"]
    assert propia["hookEventName"] == "PreToolUse"
    assert propia["permissionDecision"] == "deny"
    assert "comandos" in propia["permissionDecisionReason"]


def test_sin_objecion_no_responde_nada():
    assert correr(json.dumps(evento("Bash", command="ls"))) == ""


def test_json_roto_falla_cerrado():
    assert json.loads(correr("{roto"))["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_contenido_con_acentos_no_rompe_el_hook(fase):
    # «Á» en UTF-8 lleva el byte 0x81, que cp1252 no decodifica: el evento se lee como UTF-8.
    entrada = json.dumps(evento("Write", file_path=str(fase / "app" / "x.py"), content="# Árbol → ñandú\n"), ensure_ascii=False)
    assert correr(entrada.encode("utf-8")) == ""


# --- settings.json ---------------------------------------------------------------------------------

def configuracion():
    return json.loads(SETTINGS.read_text(encoding="utf-8"))


def test_settings_registra_el_adaptador_para_cada_herramienta():
    (grupo,) = configuracion()["hooks"]["PreToolUse"]
    (hook,) = grupo["hooks"]
    herramientas = set(grupo["matcher"].split("|"))
    assert set(claude_code.COMANDOS + claude_code.LECTURAS + claude_code.ESCRITURAS) <= herramientas
    assert "claude_code.py" in hook["command"]
    # spec_primero puede tardar LIMITE; arrancar Python y correr git también lleva su tiempo. Si el
    # adaptador se pasa del timeout, Claude Code deja pasar la acción.
    assert hook["timeout"] >= 2 * claude_code.LIMITE


def test_el_comando_de_settings_no_carga_modulos_de_la_carpeta_actual(tmp_path, monkeypatch):
    # Los hooks corren en la carpeta de la sesión: un json.py ahí no puede reemplazar al de Python.
    (tmp_path / "json.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
    (grupo,) = configuracion()["hooks"]["PreToolUse"]
    argumentos = shlex.split(grupo["hooks"][0]["command"])[1:]
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(REPO))
    resultado = subprocess.run([sys.executable, *argumentos], cwd=tmp_path, capture_output=True,
                               input=json.dumps(evento("Bash", command="git push origin main")).encode("utf-8"))
    assert json.loads(resultado.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_settings_niega_el_env_aunque_el_hook_no_corra():
    deny = configuracion()["permissions"]["deny"]
    assert {"Read(./.env)", "Edit(./.env)", "Read(.env.*)", "Bash(git push * main)", "PowerShell(git push * main)"} <= set(deny)


def test_la_excepcion_de_env_example_va_despues_de_su_regla():
    # Una regla con «!» solo recorta las reglas que tiene antes.
    deny = configuracion()["permissions"]["deny"]
    for herramienta in ("Read", "Edit"):
        assert deny.index(f"{herramienta}(.env.*)") < deny.index(f"{herramienta}(!.env.example)")


def test_las_reglas_de_git_valen_en_bash_y_en_powershell():
    # Sin reglas propias de PowerShell, las de Bash apagan el tool PowerShell sin avisar.
    deny = configuracion()["permissions"]["deny"]

    def de_git(shell):
        return {regla[len(shell) + 1:-1] for regla in deny if regla.startswith(f"{shell}(git ")}

    assert de_git("Bash") and de_git("Bash") == de_git("PowerShell")


def shells():
    """Los shells con los que Claude Code corre los hooks: Git Bash o PowerShell en Windows; bash
    (o sh) en el resto. cmd no es uno de ellos."""
    if sys.platform != "win32":
        return [("bash" if shutil.which("bash") else "sh", "-c")]
    lista = [("powershell", "-NoProfile", "-NonInteractive", "-Command")]
    git = shutil.which("git")
    for carpeta in Path(git).resolve().parents if git else []:
        if (carpeta / "bin" / "bash.exe").exists():  # el bash de Git for Windows, no el de WSL
            lista.append((str(carpeta / "bin" / "bash.exe"), "-c"))
            break
    return lista


@pytest.mark.parametrize("shell", shells(), ids=lambda shell: Path(shell[0]).stem)
def test_el_comando_de_settings_corre_con_los_shells_de_claude_code(shell, monkeypatch):
    # Mismo comando que corre Claude Code, con este Python en lugar del «python» del PATH.
    (grupo,) = configuracion()["hooks"]["PreToolUse"]
    comando = grupo["hooks"][0]["command"]
    assert comando.startswith("python ")
    python = Path(sys.executable).as_posix()
    llamada = f"& '{python}'" if Path(shell[0]).stem == "powershell" else f"'{python}'"
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(REPO))
    resultado = subprocess.run([*shell, f"{llamada} {comando[len('python '):]}"], capture_output=True,
                               input=json.dumps(evento("Bash", command="git push origin main")).encode("utf-8"))
    assert resultado.returncode == 0, resultado.stderr.decode(errors="replace")
    assert json.loads(resultado.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
