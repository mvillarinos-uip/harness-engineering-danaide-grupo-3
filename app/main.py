"""Punto de entrada de la API FastAPI para Mesa de Ayuda."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base
from app.dependencias import motor
from app.rutas_tickets import router as router_tickets


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """Crea las tablas al arrancar la aplicación si todavía no existen."""
    Base.metadata.create_all(motor)
    yield


app = FastAPI(title="Mesa de Ayuda", lifespan=ciclo_de_vida)
app.include_router(router_tickets)


@app.get("/salud")
def verificar_salud() -> dict[str, str]:
    """Verifica que el servicio esté activo."""
    return {"estado": "ok"}
