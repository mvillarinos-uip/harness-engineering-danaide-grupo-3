"""Pruebas base del esqueleto de la aplicación y configuración (T1)."""

from fastapi.testclient import TestClient

from app.config import obtener_database_url
from app.main import app


def test_salud_responde_ok() -> None:
    """Verifica que la API FastAPI responda en el endpoint de salud."""
    cliente = TestClient(app)
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_config_lee_database_url_desde_entorno(monkeypatch) -> None:
    """Verifica que la URL de base de datos se lea desde DATABASE_URL."""
    url_esperada = "sqlite:///./prueba.db"
    monkeypatch.setenv("DATABASE_URL", url_esperada)
    assert obtener_database_url() == url_esperada
