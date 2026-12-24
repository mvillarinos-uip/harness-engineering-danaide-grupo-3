import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
REPO = HOOKS.parents[1]
SETTINGS = REPO / ".claude" / "settings.json"
sys.path.insert(0, str(HOOKS))
import claude_code  # noqa: E402

SALTEO = "import pytest\n\n@pytest.mark.skip\ndef test_algo():\n    pass\n"


@pytest.fixture(autouse=True)
def sin_proyecto_de_claude(monkeypatch):
    # Si los tests corren dentro de Claude Code, CLAUDE_PROJECT_DIR apunta a otro lado.
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def repo_en_rama(carpeta, rama, monkeypatch):
    """Un repo de prueba como raíz del proyecto, parado en `rama`, con el spec de MDA-9."""
    def git(*args):
        subprocess.run(["git", *args], cwd=carpeta, check=True, capture_output=True)

    git("init", "-q", "-b", rama)
    git("-c", "user.name=Prueba", "-c", "user.email=prueba@ejemplo.com", "commit", "-q", "--allow-empty", "-m", "inicio")
    spec = carpeta / "specs" / "009-algo" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("# Spec 009 · Algo\n\n- **Historia de Jira:** MDA-9 · Algo\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(carpeta))
    return carpeta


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
    "C:\\repo\\.env",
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


# --- Escrituras: contexto.py, spec_primero.py y tests_sin_skip.py ----------------------------------

def test_escribir_un_env_se_frena(fase):
    assert decision(evento("Write", file_path=str(fase / ".env"), content="CLAVE=1")) == "deny"


def test_escribir_un_test_con_skip_se_frena(fase):
    assert decision(evento("Write", file_path=str(fase / "tests" / "test_x.py"), content=SALTEO)) == "deny"


def test_multiedit_que_agrega_un_skip_se_frena(fase):
    edits = [{"old_string": "a", "new_string": "b"}, {"old_string": "def test_x", "new_string": "@pytest.mark.xfail\ndef test_x"}]
    assert decision(evento("MultiEdit", file_path=str(fase / "tests" / "test_x.py"), edits=edits)) == "deny"


def test_sacar_un_skip_no_se_frena(fase):
    ruta = str(fase / "tests" / "test_x.py")
    assert decision(evento("Edit", file_path=ruta, old_string="@pytest.mark.skip\n", new_string="")) is None


def test_codigo_fuera_de_la_rama_de_una_fase_se_frena(sin_fase):
    assert decision(evento("Write", file_path=str(sin_fase / "app" / "x.py"), content="x = 1\n")) == "deny"


def test_codigo_en_la_rama_de_una_fase_con_spec_no_objeta(fase):
    assert decision(evento("Write", file_path=str(fase / "app" / "x.py"), content="x = 1\n")) is None


@pytest.mark.parametrize("ruta", [".claude/settings.json", ".claude/hooks/claude_code.py", "docs/nota.md"])
def test_el_harness_y_los_docs_quedan_libres(sin_fase, ruta):
    assert decision(evento("Write", file_path=str(sin_fase / ruta), content=SALTEO)) is None


def test_un_archivo_fuera_del_proyecto_no_es_codigo_de_una_fase(sin_fase, tmp_path_factory):
    afuera = tmp_path_factory.mktemp("afuera") / "notas.txt"
    assert decision(evento("Write", file_path=str(afuera), content="x")) is None


def test_herramientas_que_no_mira_no_objeta():
    assert decision(evento("Glob", pattern="**/.env")) is None


# --- Falla cerrado (comandos, contexto) y falla abierto (spec_primero, tests_sin_skip) -------------

@pytest.fixture
def hooks_rotos(tmp_path, monkeypatch):
    """Hooks de Cursor que no responden JSON: un error del hook, no una decisión."""
    carpeta = tmp_path / "hooks"
    carpeta.mkdir()
    for script in ("comandos.py", "contexto.py", "spec_primero.py", "tests_sin_skip.py"):
        (carpeta / script).write_text("print('esto no es json')\n", encoding="utf-8")
    monkeypatch.setattr(claude_code, "HOOKS_CURSOR", carpeta)
    return carpeta


def test_si_comandos_no_responde_se_frena(hooks_rotos):
    assert decision(evento("Bash", command="ls")) == "deny"


def test_si_contexto_no_responde_se_frena(hooks_rotos):
    assert decision(evento("Read", file_path=str(REPO / "app" / "main.py"))) == "deny"


def test_si_spec_primero_y_tests_sin_skip_no_responden_no_objeta(hooks_rotos, fase):
    (hooks_rotos / "contexto.py").write_text("print('{\"permission\": \"allow\"}')\n", encoding="utf-8")
    assert decision(evento("Write", file_path=str(fase / "tests" / "test_x.py"), content=SALTEO)) is None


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
    assert hook["timeout"] > 3 * claude_code.LIMITE  # una escritura corre hasta tres hooks


def test_settings_niega_el_env_aunque_el_hook_no_corra():
    deny = configuracion()["permissions"]["deny"]
    assert {"Read(./.env)", "Edit(./.env)", "Bash(git push origin main)"} <= set(deny)


def test_el_comando_de_settings_corre_con_el_shell_del_sistema(monkeypatch):
    # Mismo comando que corre Claude Code, con este Python en lugar del «python» del PATH.
    (grupo,) = configuracion()["hooks"]["PreToolUse"]
    comando = grupo["hooks"][0]["command"]
    assert comando.startswith("python ")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(REPO))
    resultado = subprocess.run(f'"{sys.executable}" {comando[len("python "):]}', shell=True, capture_output=True,
                               input=json.dumps(evento("Bash", command="git push origin main")).encode("utf-8"))
    assert resultado.returncode == 0
    assert json.loads(resultado.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
