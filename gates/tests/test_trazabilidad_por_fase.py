"""El gate vincula por fase cuando el tasks.md de la fase trae su tabla de trazabilidad."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import trazabilidad  # noqa: E402

SPEC = """# Spec 006 · SLA vencido

- **Historia de Jira:** MDA-6 · SLA vencido

## Criterios de aceptación

- **R1.** CUANDO vence un SLA, el sistema DEBE marcar el ticket.
- **R2.** CUANDO se marca un ticket, el sistema DEBE escalarlo.
"""

# El formato de specs/006-sla-vencido/tasks.md: archivo relativo a tests/, varios tests por celda.
TABLA = """# Tareas · 006 SLA vencido (MDA-6)

- [x] **T1** Marcar y escalar.

## Trazabilidad criterio → test

| Criterio | Tests |
|---|---|
| R1 | `test_sla.py::test_r1_marca`<br>`test_sla.py::test_r1_no_marca_antes` |
| R2 | `test_sla.py::test_r2_escala` |
"""

TESTS_DE_LA_FASE = "def test_r1_marca():\n    pass\n\n\ndef test_r1_no_marca_antes():\n    pass\n\n\ndef test_r2_escala():\n    pass\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_HEAD_REF", raising=False)
    (tmp_path / "specs/006-sla").mkdir(parents=True)
    (tmp_path / "specs/006-sla/spec.md").write_text(SPEC, encoding="utf-8")
    (tmp_path / "tests").mkdir()
    return tmp_path


def escribir(repo, ruta, texto):
    (repo / ruta).write_text(texto, encoding="utf-8")


def backlog(repo, marca):
    escribir(repo, "specs/backlog.md", f"- [{marca}] 6 · MDA-6 SLA vencido\n  - Spec: [`006-sla`](006-sla/spec.md).\n")


def test_la_tabla_se_lee_con_el_formato_de_mda6(repo):
    escribir(repo, "specs/006-sla/tasks.md", TABLA)
    assert trazabilidad.tabla_de(Path("specs/006-sla/spec.md")) == {
        1: [("test_sla.py", "test_r1_marca"), ("test_sla.py", "test_r1_no_marca_antes")],
        2: [("test_sla.py", "test_r2_escala")],
    }


def test_sin_seccion_de_trazabilidad_no_hay_tabla(repo):
    escribir(repo, "specs/006-sla/tasks.md", "# Tareas\n\n- [x] **T1** Tabla de trazabilidad para el PR.\n")
    assert trazabilidad.tabla_de(Path("specs/006-sla/spec.md")) is None


def test_con_tabla_la_fase_tachada_con_sus_tests_pasa(repo, capsys):
    backlog(repo, "x")
    escribir(repo, "specs/006-sla/tasks.md", TABLA)
    escribir(repo, "tests/test_sla.py", TESTS_DE_LA_FASE)
    assert trazabilidad.main() == 0
    assert "por la tabla" in capsys.readouterr().out


def test_con_tabla_un_test_r1_de_otra_fase_no_cubre_el_r1(repo, capsys):
    # El caso que el vínculo por número deja pasar: test_r1 de MDA-1 «cubre» el R1 de MDA-6.
    backlog(repo, "x")
    escribir(repo, "specs/006-sla/tasks.md", TABLA)
    escribir(repo, "tests/test_sla.py", "def test_r2_escala():\n    pass\n")
    escribir(repo, "tests/test_tickets.py", "def test_r1_crea_un_ticket():\n    pass\n")
    assert trazabilidad.main() == 1
    assert "le faltan tests: R1" in capsys.readouterr().out


def test_con_tabla_una_fila_que_apunta_a_un_test_que_no_existe_frena(repo, capsys):
    backlog(repo, "x")
    escribir(repo, "specs/006-sla/tasks.md", TABLA)
    escribir(repo, "tests/test_sla.py", "def test_r1_marca():\n    pass\n\n\ndef test_r2_escala():\n    pass\n")
    assert trazabilidad.main() == 1
    assert "test_r1_no_marca_antes" in capsys.readouterr().out


def test_con_tabla_un_test_sin_el_id_de_su_fila_no_cuenta(repo, capsys):
    backlog(repo, "x")
    escribir(repo, "specs/006-sla/tasks.md", TABLA.replace("`test_sla.py::test_r2_escala`", "`test_sla.py::test_r1_marca`"))
    escribir(repo, "tests/test_sla.py", TESTS_DE_LA_FASE)
    assert trazabilidad.main() == 1
    assert "le faltan tests: R2" in capsys.readouterr().out


def test_con_tabla_acepta_la_ruta_desde_la_raiz_y_un_test_de_varios_criterios(repo):
    backlog(repo, "x")
    escribir(repo, "specs/006-sla/tasks.md", TABLA.replace("`test_sla.py::test_r2_escala`", "`tests/test_otro.py::test_r1_r2_marca_y_escala`"))
    escribir(repo, "tests/test_sla.py", TESTS_DE_LA_FASE)
    escribir(repo, "tests/test_otro.py", "def test_r1_r2_marca_y_escala():\n    pass\n")
    assert trazabilidad.main() == 0


def test_sin_tabla_vincula_por_numero_y_lo_avisa(repo, capsys):
    backlog(repo, "x")
    escribir(repo, "tests/test_otro.py", "def test_r1_x():\n    pass\n\n\ndef test_r2_y():\n    pass\n")
    assert trazabilidad.main() == 0
    assert "sin tabla de trazabilidad" in capsys.readouterr().out


def test_fase_sin_tachar_con_la_tabla_incompleta_solo_avisa(repo, capsys):
    backlog(repo, " ")
    escribir(repo, "specs/006-sla/tasks.md", TABLA)
    escribir(repo, "tests/test_sla.py", "def test_r2_escala():\n    pass\n")
    assert trazabilidad.main() == 0
    salida = capsys.readouterr().out
    assert "sin test R1" in salida and "test_r1_marca" in salida
