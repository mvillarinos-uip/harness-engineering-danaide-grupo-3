"""Pruebas de los archivos de infraestructura: Dockerfile, compose y .env.example (T7)."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _leer(nombre: str) -> str:
    """Devuelve el contenido de un archivo en la raíz del proyecto."""
    return (RAIZ / nombre).read_text(encoding="utf-8")


def test_dockerfile_usa_python_312_y_arranca_la_api() -> None:
    """El Dockerfile parte de Python 3.12 y arranca FastAPI con uvicorn."""
    dockerfile = _leer("Dockerfile")

    assert "FROM python:3.12" in dockerfile
    assert "requirements.txt" in dockerfile
    assert "uvicorn" in dockerfile
    assert "app.main:app" in dockerfile


def test_compose_define_api_y_postgresql() -> None:
    """docker-compose.yml levanta la API y una base PostgreSQL."""
    compose = _leer("docker-compose.yml")

    assert "api:" in compose
    assert "db:" in compose
    assert "image: postgres:" in compose
    assert "DATABASE_URL" in compose
    assert "postgresql+psycopg://" in compose


def test_compose_no_tiene_secretos_fijos() -> None:
    """La contraseña de PostgreSQL se toma del entorno, no queda escrita en el repo."""
    compose = _leer("docker-compose.yml")

    assert "${POSTGRES_PASSWORD" in compose


def test_env_example_documenta_las_variables_necesarias() -> None:
    """.env.example lista las variables que el compose necesita."""
    ejemplo = _leer(".env.example")

    assert "POSTGRES_PASSWORD=" in ejemplo
