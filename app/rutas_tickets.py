"""Rutas HTTP de tickets."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencias import obtener_sesion
from app.esquemas import (
    CierreCrear,
    RespuestaCrear,
    RespuestaLeer,
    ResponsableAsignar,
    TicketCrear,
    TicketDetalle,
    TicketLeer,
)
from app.modelos import MarcaSla, Respuesta, Ticket
from app.niveles import EscalamientoRechazado, escalar
from app.sla import vencimientos

router = APIRouter(prefix="/tickets", tags=["tickets"])

SesionDep = Annotated[Session, Depends(obtener_sesion)]


def _buscar_ticket(sesion: Session, ticket_id: str, *, bloquear: bool = False) -> Ticket:
    """Devuelve el ticket con ese identificador; 404 si no existe.

    Con `bloquear`, otra operación que quiera modificar el mismo ticket espera al commit de esta.
    """
    consulta = select(Ticket).where(Ticket.id == ticket_id)
    if bloquear:
        consulta = consulta.with_for_update()
    ticket = sesion.scalar(consulta)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado")
    return ticket


def _rechazar_si_esta_cerrado(ticket: Ticket, accion: str) -> None:
    """Un ticket cerrado no admite cambios: 409 con el motivo."""
    if ticket.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El ticket está cerrado: no se puede {accion}",
        )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TicketLeer)
def crear_ticket(datos: TicketCrear, sesion: SesionDep) -> TicketLeer:
    """Crea un ticket abierto con identificador UUID4 y fecha de creación en UTC."""
    creado_en = datetime.now(timezone.utc)
    vence_primera_respuesta, vence_resolucion = vencimientos(datos.prioridad, creado_en)
    ticket = Ticket(
        **datos.model_dump(),
        id=str(uuid4()),
        estado="abierto",
        creado_en=creado_en,
        vence_primera_respuesta=vence_primera_respuesta,
        vence_resolucion=vence_resolucion,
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


@router.get("/vencidos", response_model=list[TicketDetalle])
def listar_vencidos(sesion: SesionDep) -> list[TicketDetalle]:
    """Vista de Operaciones: tickets con algún SLA vencido, del que se marcó primero al último."""
    primera_marca = (
        select(MarcaSla.ticket_id, func.min(MarcaSla.marcado_en).label("primera"))
        .group_by(MarcaSla.ticket_id)
        .subquery()
    )
    tickets = sesion.scalars(
        select(Ticket)
        .join(primera_marca, primera_marca.c.ticket_id == Ticket.id)
        .order_by(primera_marca.c.primera, Ticket.orden_creacion)
    ).all()
    return [TicketDetalle.model_validate(ticket) for ticket in tickets]


@router.get("/{ticket_id}", response_model=TicketDetalle)
def consultar_ticket(ticket_id: str, sesion: SesionDep) -> TicketDetalle:
    """Devuelve un ticket con su responsable y sus respuestas; 404 si no existe."""
    return TicketDetalle.model_validate(_buscar_ticket(sesion, ticket_id))


@router.put("/{ticket_id}/responsable", response_model=TicketDetalle)
def asignar_responsable(
    ticket_id: str, datos: ResponsableAsignar, sesion: SesionDep
) -> TicketDetalle:
    """Asigna o reasigna el ticket a una persona y lo deja en curso."""
    ticket = _buscar_ticket(sesion, ticket_id, bloquear=True)
    _rechazar_si_esta_cerrado(ticket, "asignar")
    ticket.responsable = datos.nombre
    ticket.estado = "en curso"
    sesion.commit()
    return TicketDetalle.model_validate(ticket)


@router.post(
    "/{ticket_id}/respuestas", status_code=status.HTTP_201_CREATED, response_model=RespuestaLeer
)
def responder_ticket(
    ticket_id: str, datos: RespuestaCrear, sesion: SesionDep
) -> RespuestaLeer:
    """Registra una respuesta del responsable, con su autor y su fecha en UTC.

    Se rechaza con 409 si el ticket no tiene responsable o si el autor no es el responsable.
    """
    pedida_en = datetime.now(timezone.utc)  # antes de esperar el bloqueo: es la que cuenta para el SLA
    ticket = _buscar_ticket(sesion, ticket_id, bloquear=True)
    _rechazar_si_esta_cerrado(ticket, "responder")
    if ticket.responsable is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El ticket no tiene responsable: hay que asignarlo antes de responder",
        )
    if datos.autor.casefold() != ticket.responsable.casefold():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo el responsable del ticket puede responderlo",
        )
    respuesta = Respuesta(
        ticket_id=ticket.id,
        autor=datos.autor,
        texto=datos.texto,
        creado_en=pedida_en,
    )
    sesion.add(respuesta)
    sesion.commit()
    return RespuestaLeer.model_validate(respuesta)


@router.post("/{ticket_id}/cierre", response_model=TicketDetalle)
def cerrar_ticket(ticket_id: str, datos: CierreCrear, sesion: SesionDep) -> TicketDetalle:
    """Cierra un ticket en curso con la nota de su responsable y la fecha de cierre en UTC.

    Se rechaza con 409 si el ticket no está en curso o si quien cierra no es el responsable.
    """
    pedido_en = datetime.now(timezone.utc)  # antes de esperar el bloqueo: es la que cuenta para el SLA
    ticket = _buscar_ticket(sesion, ticket_id, bloquear=True)
    if ticket.estado != "en curso":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Solo se cierra un ticket en curso; este está {ticket.estado}",
        )
    if datos.autor.casefold() != (ticket.responsable or "").casefold():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo el responsable del ticket puede cerrarlo",
        )
    ticket.estado = "cerrado"
    ticket.nota_cierre = datos.nota
    ticket.cerrado_en = pedido_en
    sesion.commit()
    return TicketDetalle.model_validate(ticket)


@router.post("/{ticket_id}/escalamiento", response_model=TicketDetalle)
def escalar_ticket(ticket_id: str, sesion: SesionDep) -> TicketDetalle:
    """Sube el ticket un nivel; 409 con el motivo si está cerrado o ya en nivel 3."""
    ticket = _buscar_ticket(sesion, ticket_id, bloquear=True)
    try:
        escalar(ticket)
    except EscalamientoRechazado as rechazo:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(rechazo)) from rechazo
    sesion.commit()
    return TicketDetalle.model_validate(ticket)
