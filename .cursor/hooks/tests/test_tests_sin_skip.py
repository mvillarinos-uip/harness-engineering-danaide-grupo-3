import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
HOOKS_JSON = HOOKS.parent / "hooks.json"
sys.path.insert(0, str(HOOKS))
import tests_sin_skip  # noqa: E402


def evento(ruta, contenido):
    return {"tool_name": "Write", "tool_input": {"file_path": ruta, "contents": contenido}}


def decidir(ruta, contenido):
    rutas, textos = tests_sin_skip.textos_del_evento(evento(ruta, contenido))
    return tests_sin_skip.decidir(rutas, textos)[0]


def correr(entrada):
    resultado = subprocess.run([sys.executable, str(HOOKS / "tests_sin_skip.py")], input=entrada,
                               capture_output=True, text=True)
    return json.loads(resultado.stdout)


# --- Casos que se frenan -------------------------------------------------------------------------

@pytest.mark.parametrize("contenido", [
    "@pytest.mark.skip(reason='después')\ndef test_r1_x(): ...",
    "@pytest.mark.skipif(sys.platform == 'win32', reason='x')\ndef test_r1_x(): ...",
    "@pytest.mark.xfail\ndef test_r1_x(): ...",
    "def test_r1_x():\n    pytest.skip('temporal')",
    "def test_r1_x():\n    pytest.xfail('roto')",
    "@unittest.skip('x')\ndef test_r1_x(): ...",
    "@unittest.skipIf(True, 'x')\ndef test_r1_x(): ...",
    "from pytest import mark\n\n@mark.skip\ndef test_r1_x(): ...",
    "from pytest import mark\n\n@mark.xfail(reason='x')\ndef test_r1_x(): ...",
    "@pytest.mark.parametrize('x', [pytest.param(1, marks=pytest.mark.skip)])\ndef test_r1_x(x): ...",
    "def test_r1_x():\n    raise unittest.SkipTest('x')",
    "from unittest import SkipTest\n\ndef test_r1_x():\n    raise SkipTest()",
])
def test_frena_skip_en_tests(contenido):
    assert decidir("/repo/tests/test_crear_ticket.py", contenido) == "deny"


@pytest.mark.parametrize("ruta", [
    "tests/test_x.py",
    "C:\\repo\\tests\\test_x.py",
    "/repo/app/pruebas/test_x.py",
    "/repo/tests/conftest.py",
    "/repo/conftest.py",
    "/repo/tests/humo/prueba.py",
])
def test_frena_en_cualquier_archivo_de_tests(ruta):
    assert decidir(ruta, "@pytest.mark.skip\ndef test_r1_x(): ...") == "deny"


# --- Casos que pasan -----------------------------------------------------------------------------

def test_pasa_un_test_normal():
    assert decidir("/repo/tests/test_crear_ticket.py", "def test_r1_crea_ticket(client):\n    assert True") == "allow"


@pytest.mark.parametrize("ruta", ["/repo/app/rutas_tickets.py", "/repo/docs/guia.md", "/repo/specs/001-tickets/plan.md"])
def test_pasa_si_no_es_un_archivo_de_tests(ruta):
    assert decidir(ruta, "Nunca uses @pytest.mark.skip") == "allow"


@pytest.mark.parametrize("contenido", [
    "saltear = []  # skip_list",
    "def test_r1_omitidos(): assert 'skipped' not in resultado",
    "def test_r2_x():\n    assert pytest.approx(1) == 1",
    "def test_r3_x():\n    assert marca.skipped == 0",
    "psycopg = pytest.importorskip('psycopg')  # dependencia opcional: límite documentado del hook",
])
def test_pasa_texto_parecido_que_no_es_un_salteo(contenido):
    assert decidir("/repo/tests/test_x.py", contenido) == "allow"


@pytest.mark.parametrize("ruta", [
    "/repo/.cursor/hooks/tests/test_tests_sin_skip.py",
    ".cursor/skills/cerrar-fase/tests/test_verificar_cierre.py",
    "C:\\repo\\.cursor\\hooks\\tests\\test_hooks.py",
])
def test_los_tests_del_harness_en_cursor_quedan_libres(ruta):
    assert decidir(ruta, "@pytest.mark.skip\ndef test_x(): ...") == "allow"


@pytest.mark.parametrize("ruta", [
    "/repo/.claude/hooks/tests/test_claude_code.py",
    "C:\\repo\\.claude\\hooks\\tests\\test_claude_code.py",
])
def test_los_tests_del_harness_en_claude_quedan_libres(ruta):
    assert decidir(ruta, "@pytest.mark.skip\ndef test_x(): ...") == "allow"


@pytest.mark.parametrize("ruta", [
    "/repo/.claude/worktrees/prueba/tests/test_a.py",
    "C:\\repo\\.claude\\worktrees\\prueba\\tests\\test_a.py",
    ".claude/worktrees/prueba/app/test_b.py",
])
def test_los_tests_de_un_worktree_de_claude_code_no_quedan_libres(ruta):
    assert decidir(ruta, "@pytest.mark.skip\ndef test_x(): ...") == "deny"

# --- Contrato del hook (stdin/stdout) y falla abierto --------------------------------------------

def test_stdin_deny_trae_mensaje_para_la_persona_y_para_el_agente():
    salida = correr(json.dumps(evento("/repo/tests/test_x.py", "@pytest.mark.skip\ndef test_r1_x(): ...")))
    assert salida["permission"] == "deny"
    assert "tests_sin_skip" in salida["user_message"] and "agent_message" in salida


def test_la_salida_es_ascii_para_que_un_deny_no_dependa_de_la_consola():
    entrada = json.dumps(evento("/repo/tests/test_x.py", "@pytest.mark.skip\ndef test_r1_x(): ..."))
    resultado = subprocess.run([sys.executable, str(HOOKS / "tests_sin_skip.py")], input=entrada,
                               capture_output=True, text=True)
    assert resultado.stdout.isascii()
    assert json.loads(resultado.stdout)["permission"] == "deny"


def test_stdin_allow_de_un_test_normal():
    assert correr(json.dumps(evento("/repo/tests/test_x.py", "def test_r1_x(): ..."))) == {"permission": "allow"}


@pytest.mark.parametrize("entrada", ["", "{}", "no es json", "[]", '{"tool_input": 5}', '{"tool_input": null}'])
def test_entradas_raras_dejan_pasar(entrada):
    assert correr(entrada)["permission"] == "allow"


def test_error_interno_falla_abierto(monkeypatch, capsys):
    class Roto:
        def read(self):
            raise RuntimeError("fallo inesperado")

    monkeypatch.setattr(sys, "stdin", Roto())
    with pytest.raises(SystemExit):
        runpy.run_path(str(HOOKS / "tests_sin_skip.py"), run_name="__main__")
    assert json.loads(capsys.readouterr().out)["permission"] == "allow"


# --- hooks.json ----------------------------------------------------------------------------------

def hooks_registrados():
    config = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    return [(evento_, h) for evento_, lista in config["hooks"].items() for h in lista]


def test_el_hook_esta_registrado_y_falla_abierto():
    propios = [h for _, h in hooks_registrados() if h["command"].endswith("tests_sin_skip.py")]
    assert len(propios) == 1
    assert propios[0].get("matcher") == "Write"
    assert not propios[0].get("failClosed", False)


def test_cada_script_de_hooks_json_existe():
    raiz = HOOKS_JSON.parent.parent
    for _, h in hooks_registrados():
        script = h["command"].split()[-1]
        assert (raiz / script).is_file(), f"hooks.json apunta a un script que no existe: {script}"
