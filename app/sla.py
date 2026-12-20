"""Plazos de SLA por prioridad (spec 004): primera respuesta y resolución, en horas corridas."""

from datetime import datetime, timedelta

PLAZOS_SLA: dict[str, tuple[timedelta, timedelta]] = {
    "alta": (timedelta(hours=1), timedelta(hours=8)),
    "media": (timedelta(hours=4), timedelta(hours=24)),
    "baja": (timedelta(hours=8), timedelta(hours=72)),
}


def vencimientos(prioridad: str, creado_en: datetime) -> tuple[datetime, datetime]:
    """Devuelve los vencimientos de primera respuesta y de resolución de un ticket."""
    primera_respuesta, resolucion = PLAZOS_SLA[prioridad]
    return creado_en + primera_respuesta, creado_en + resolucion
