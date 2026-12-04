"""Esquemas Pydantic de entrada y salida para tickets."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class TicketCrear(BaseModel):
    """Datos que el agente envía para crear un ticket."""

    model_config = ConfigDict(str_strip_whitespace=True)

    nombre_cliente: str
    contacto_cliente: str
    categoria: str
    prioridad: str
    descripcion: str

    @field_validator("categoria", "prioridad")
    @classmethod
    def _a_minusculas(cls, valor: str) -> str:
        """Normaliza categoría y prioridad a minúsculas."""
        return valor.lower()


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
