"""Configuración de la aplicación mediante variables de entorno."""

import os


def obtener_database_url() -> str:
    """Devuelve la URL de conexión a base de datos desde DATABASE_URL."""
    return os.getenv("DATABASE_URL", "sqlite:///./mesa_ayuda.db")
