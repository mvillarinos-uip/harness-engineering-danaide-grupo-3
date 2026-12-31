"""Detección del SLA vencido (spec 006): marca cada SLA vencido una sola vez y escala el ticket."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.esquemas import _a_utc
from app.modelos import MarcaSla, Ticket
from app.niveles import NIVEL_MAXIMO, escalar

PRIMERA_RESPUESTA = "primera_respuesta"
RESOLUCION = "resolucion"


def _primera_respuesta_vencida(ticket: Ticket, ahora: datetime) -> bool:
    """Llegó el vencimiento y no había ninguna respuesta registrada a esa hora."""
    vence = _a_utc(ticket.vence_primera_respuesta)
    if ahora < vence:
        return False
    return not any(_a_utc(r.creado_en) <= vence for r in ticket.respuestas)


def _resolucion_vencida(ticket: Ticket, ahora: datetime) -> bool:
    """Llegó el vencimiento de resolución con el ticket sin cerrar."""
    return ahora >= _a_utc(ticket.vence_resolucion)


def verificar_vencidos(sesion: Session, ahora: datetime) -> int:
    """Marca los SLA vencidos de los tickets verificables. Devuelve cuántas marcas nuevas registró.

    Bloquea esos tickets hasta el commit, siempre en el mismo orden: así dos pasadas no se traban.
    """
    tickets = sesion.scalars(
        select(Ticket)
        .where(
            Ticket.estado != "cerrado",
            Ticket.vence_primera_respuesta.is_not(None),
            Ticket.vence_resolucion.is_not(None),
        )
        .order_by(Ticket.orden_creacion)
        .with_for_update()
    ).all()
    nuevas = 0
    for ticket in tickets:
        marcados = {marca.sla for marca in ticket.marcas}
        for sla, vencido in (
            (PRIMERA_RESPUESTA, _primera_respuesta_vencida),
            (RESOLUCION, _resolucion_vencida),
        ):
            if sla in marcados or not vencido(ticket, ahora):
                continue
            nivel_antes = ticket.nivel
            if ticket.nivel < NIVEL_MAXIMO:  # en nivel 3 se marca sin escalar (R7)
                escalar(ticket)
            sesion.add(
                MarcaSla(
                    ticket_id=ticket.id,
                    sla=sla,
                    marcado_en=ahora,
                    nivel_antes=nivel_antes,
                    nivel_despues=ticket.nivel,
                )
            )
            nuevas += 1
    sesion.commit()
    return nuevas
