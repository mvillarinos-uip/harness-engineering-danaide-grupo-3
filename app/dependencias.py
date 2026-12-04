"""Dependencias de FastAPI: motor y sesiones de base de datos."""

from collections.abc import Iterator

from sqlalchemy.orm import Session, sessionmaker

from app.database import crear_motor

motor = crear_motor()
SesionLocal = sessionmaker(bind=motor, expire_on_commit=False)


def obtener_sesion() -> Iterator[Session]:
    """Entrega una sesión de base de datos por petición."""
    with SesionLocal() as sesion:
        yield sesion
