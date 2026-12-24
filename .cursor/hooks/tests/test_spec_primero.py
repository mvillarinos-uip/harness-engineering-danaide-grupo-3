import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOOKS))
import spec_primero  # noqa: E402


@pytest.mark.parametrize("ruta", [
    "specs/006-sla-vencido/spec.md",
    "docs/entrega.md",
    ".cursor/hooks/comandos.py",
    ".github/workflows/gates.yml",
    ".claude/settings.json",
    ".claude/hooks/claude_code.py",
    "README.md",
    ".gitignore",
])
def test_el_harness_los_specs_y_los_docs_quedan_libres(ruta):
    assert spec_primero.es_libre(ruta)


@pytest.mark.parametrize("ruta", ["app/main.py", "tests/test_tickets.py", "docker-compose.yml"])
def test_el_codigo_no_queda_libre(ruta):
    assert not spec_primero.es_libre(ruta)
