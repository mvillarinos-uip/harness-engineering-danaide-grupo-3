"""Motor y base declarativa de SQLAlchemy."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from app.config import obtener_database_url


class Base(DeclarativeBase):
    """Base de todos los modelos ORM de la aplicación."""


def crear_motor(url: str | None = None) -> Engine:
    """Crea el motor de base de datos; usa DATABASE_URL si no se indica otra URL."""
    url = url or obtener_database_url()
    if url in ("sqlite://", "sqlite:///:memory:"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)
