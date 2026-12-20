"""Ayudas compartidas por los tests de MDA-3: tickets guardados en un estado dado y el pedido de cierre."""

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

CREADO_EN = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)
RESPONSABLE = "Laura Gómez"


def crear_ticket(
    sesion: Session,
    *,
    estado: str = "en curso",
    responsable: str | None = RESPONSABLE,
    respuestas: tuple[str, ...] = (),
) -> Ticket:
    """Guarda en la base un ticket con ese estado, responsable y respuestas, y lo devuelve."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="incidente",
        prioridad="media",
        descripcion="La impresora de planta 2 no responde",
        estado=estado,
        creado_en=CREADO_EN,
        responsable=responsable,
    )
    sesion.add(ticket)
    for texto in respuestas:
        sesion.add(Respuesta(ticket_id=ticket.id, autor=responsable or "", texto=texto, creado_en=CREADO_EN))
    sesion.commit()
    return ticket


def cerrar(cliente: TestClient, ticket_id: str, cuerpo: dict):
    """Pide cerrar el ticket con el cuerpo indicado."""
    return cliente.post(f"/tickets/{ticket_id}/cierre", json=cuerpo)


def releer(sesion: Session, ticket_id: str) -> Ticket:
    """Lee de la base el ticket tal como quedó confirmado."""
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    sesion.expire_all()
    return sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
