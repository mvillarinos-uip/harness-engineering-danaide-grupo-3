"""Esquemas Pydantic de entrada y salida para tickets."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

CategoriaTicket = Literal["acceso", "incidente", "consulta", "solicitud"]
PrioridadTicket = Literal["baja", "media", "alta"]


def _normalizar_opcion(valor: object) -> object:
    """Recorta espacios y pasa a minúsculas un valor de categoría o prioridad."""
    if isinstance(valor, str):
        return valor.strip().lower()
    return valor


class TicketCrear(BaseModel):
    """Datos que el agente envía para crear un ticket."""

    model_config = ConfigDict(str_strip_whitespace=True)

    nombre_cliente: str = Field(min_length=1, max_length=100)
    contacto_cliente: str = Field(min_length=1, max_length=100)
    categoria: Annotated[CategoriaTicket, BeforeValidator(_normalizar_opcion)]
    prioridad: Annotated[PrioridadTicket, BeforeValidator(_normalizar_opcion)]
    descripcion: str = Field(min_length=1, max_length=1000)


class TicketLeer(BaseModel):
    """Ticket tal como se devuelve por la API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre_cliente: str
    contacto_cliente: str
    categoria: str
    prioridad: str
    descripcion: str
    estado: str
    creado_en: datetime

    @field_validator("creado_en")
    @classmethod
    def _en_utc(cls, valor: datetime) -> datetime:
        """Devuelve la fecha en UTC; SQLite puede devolverla sin zona horaria."""
        if valor.tzinfo is None:
            return valor.replace(tzinfo=timezone.utc)
        return valor.astimezone(timezone.utc)
