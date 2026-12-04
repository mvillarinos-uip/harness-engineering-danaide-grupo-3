"""Fixtures compartidas: base de datos SQLite en memoria para las pruebas."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.database import Base, crear_motor
from app.dependencias import obtener_sesion
from app.main import app


@pytest.fixture
def motor() -> Iterator[Engine]:
    """Crea un motor SQLite en memoria con el esquema cargado."""
    motor = crear_motor("sqlite://")
    Base.metadata.create_all(motor)
    yield motor
    motor.dispose()


@pytest.fixture
def sesion(motor: Engine) -> Iterator[Session]:
    """Abre una sesión sobre el motor de prueba."""
    with Session(motor) as sesion:
        yield sesion


@pytest.fixture
def cliente(sesion: Session) -> Iterator[TestClient]:
    """Cliente HTTP de la API que usa la sesión de prueba en lugar de la base real."""

    def _sesion_de_prueba() -> Iterator[Session]:
        yield sesion

    app.dependency_overrides[obtener_sesion] = _sesion_de_prueba
    yield TestClient(app)
    app.dependency_overrides.clear()
