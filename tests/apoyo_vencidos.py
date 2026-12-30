"""Ayudas de los tests de MDA-6: tickets con vencimientos fijos y una hora de verificación dada."""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

CREADO = datetime(2026, 12, 20, 8, 0, tzinfo=timezone.utc)
VENCE_RESPUESTA = CREADO + timedelta(hours=1)  # prioridad alta
VENCE_RESOLUCION = CREADO + timedelta(hours=8)
RESPONSABLE = "Laura Gómez"


def ticket_alta(
    sesion: Session,
    *,
    nivel: int = 1,
    estado: str = "en curso",
    responsable: str | None = RESPONSABLE,
    con_vencimientos: bool = True,
) -> Ticket:
    """Guarda un ticket de prioridad alta creado a las 8:00 UTC (vence a las 9:00 y a las 16:00)."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="incidente",
        prioridad="alta",
        descripcion="Sin acceso al sistema",
        estado=estado,
        creado_en=CREADO,
        responsable=responsable,
        nivel=nivel,
        vence_primera_respuesta=VENCE_RESPUESTA if con_vencimientos else None,
        vence_resolucion=VENCE_RESOLUCION if con_vencimientos else None,
    )
    sesion.add(ticket)
    sesion.commit()
    return ticket


def responder(sesion: Session, ticket: Ticket, cuando: datetime) -> None:
    """Registra una respuesta del responsable con esa fecha."""
    sesion.add(Respuesta(ticket_id=ticket.id, autor=RESPONSABLE, texto="Lo reviso", creado_en=cuando))
    sesion.commit()


def cerrar_en(sesion: Session, ticket: Ticket, cuando: datetime) -> None:
    """Cierra el ticket con esa fecha."""
    ticket.estado = "cerrado"
    ticket.nota_cierre = "Resuelto"
    ticket.cerrado_en = cuando
    sesion.commit()


def slas_marcados(sesion: Session, ticket: Ticket) -> list[str]:
    sesion.expire_all()
    return [m.sla for m in ticket.marcas]
