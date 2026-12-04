"""Fixtures compartidas: base de datos SQLite en memoria para las pruebas."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.database import Base, crear_motor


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
