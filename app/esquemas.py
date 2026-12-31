"""Esquemas Pydantic de entrada y salida para tickets."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

CategoriaTicket = Literal["acceso", "incidente", "consulta", "solicitud"]
PrioridadTicket = Literal["baja", "media", "alta"]


def _a_utc(valor: datetime) -> datetime:
    """Pasa una fecha a UTC; si llega sin zona horaria, la toma como UTC."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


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
    vence_primera_respuesta: datetime | None
    vence_resolucion: datetime | None
    nivel: int
    responsable: str | None
    cerrado_en: datetime | None

    @field_validator("creado_en")
    @classmethod
    def _en_utc(cls, valor: datetime) -> datetime:
        """Devuelve la fecha en UTC; SQLite puede devolverla sin zona horaria."""
        return _a_utc(valor)

    @field_validator("vence_primera_respuesta", "vence_resolucion")
    @classmethod
    def _vencimiento_en_utc(cls, valor: datetime | None) -> datetime | None:
        """Devuelve el vencimiento en UTC, o None si el ticket es anterior a MDA-4."""
        return None if valor is None else _a_utc(valor)

    @field_validator("cerrado_en")
    @classmethod
    def _cierre_en_utc(cls, valor: datetime | None) -> datetime | None:
        """Devuelve la fecha de cierre en UTC, o None si el ticket no está cerrado."""
        return None if valor is None else _a_utc(valor)


class ResponsableAsignar(BaseModel):
    """Datos para asignar o reasignar un ticket: el nombre de la persona responsable."""

    model_config = ConfigDict(str_strip_whitespace=True)

    nombre: str = Field(min_length=1, max_length=100)


class RespuestaCrear(BaseModel):
    """Datos que el responsable envía para registrar una respuesta."""

    model_config = ConfigDict(str_strip_whitespace=True)

    autor: str = Field(min_length=1, max_length=100)
    texto: str = Field(min_length=1, max_length=1000)


class CierreCrear(BaseModel):
    """Datos para cerrar un ticket: quién lo cierra y la nota de cierre."""

    model_config = ConfigDict(str_strip_whitespace=True)

    autor: str = Field(min_length=1, max_length=100)
    nota: str = Field(min_length=1, max_length=1000)


class RespuestaLeer(BaseModel):
    """Respuesta tal como se devuelve por la API."""

    model_config = ConfigDict(from_attributes=True)

    autor: str
    texto: str
    creado_en: datetime

    @field_validator("creado_en")
    @classmethod
    def _en_utc(cls, valor: datetime) -> datetime:
        """Devuelve la fecha en UTC; SQLite puede devolverla sin zona horaria."""
        return _a_utc(valor)


class MarcaSlaLeer(BaseModel):
    """Marca de SLA vencido tal como se devuelve por la API."""

    model_config = ConfigDict(from_attributes=True)

    sla: str
    marcado_en: datetime
    nivel_antes: int
    nivel_despues: int

    @field_validator("marcado_en")
    @classmethod
    def _en_utc(cls, valor: datetime) -> datetime:
        """Devuelve la fecha en UTC; SQLite puede devolverla sin zona horaria."""
        return _a_utc(valor)


class TicketDetalle(TicketLeer):
    """Ticket con su nota de cierre, sus marcas y sus respuestas, de la más antigua a la más reciente."""

    respuestas: list[RespuestaLeer]
    nota_cierre: str | None
    marcas: list[MarcaSlaLeer]
