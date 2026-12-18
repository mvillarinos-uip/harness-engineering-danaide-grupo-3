"""Rutas HTTP de tickets."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencias import obtener_sesion
from app.esquemas import TicketCrear, TicketLeer
from app.modelos import Ticket

router = APIRouter(prefix="/tickets", tags=["tickets"])

SesionDep = Annotated[Session, Depends(obtener_sesion)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TicketLeer)
def crear_ticket(datos: TicketCrear, sesion: SesionDep) -> TicketLeer:
    """Crea un ticket abierto con identificador UUID4 y fecha de creación en UTC."""
    ticket = Ticket(
        **datos.model_dump(),
        id=str(uuid4()),
        estado="abierto",
        creado_en=datetime.now(timezone.utc),
    )
    sesion.add(ticket)
    sesion.commit()
    return TicketLeer.model_validate(ticket)


@router.get("", response_model=list[TicketLeer])
def listar_tickets(sesion: SesionDep) -> list[TicketLeer]:
    """Devuelve todos los tickets, del más reciente al más antiguo."""
    tickets = sesion.scalars(
        select(Ticket).order_by(Ticket.creado_en.desc(), Ticket.orden_creacion.desc())
    ).all()
    return [TicketLeer.model_validate(ticket) for ticket in tickets]


@router.get("/{ticket_id}", response_model=TicketLeer)
def consultar_ticket(ticket_id: str, sesion: SesionDep) -> TicketLeer:
    """Devuelve un ticket por su identificador; 404 si no existe."""
    ticket = sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado")
    return TicketLeer.model_validate(ticket)
