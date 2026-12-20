"""Pruebas de marcar y escalar el SLA vencido (MDA-6: R1 a R8, R11)."""

from datetime import timedelta

from sqlalchemy.orm import Session

from app.vencidos import verificar_vencidos
from tests.apoyo_vencidos import (
    VENCE_RESOLUCION,
    VENCE_RESPUESTA,
    cerrar_en,
    responder,
    slas_marcados,
    ticket_alta,
)

UN_MINUTO = timedelta(minutes=1)


# T2 · Primera respuesta

def test_r1_marca_la_primera_respuesta_vencida(sesion: Session) -> None:
    """R1: pasado el vencimiento sin respuestas, el ticket queda marcado."""
    ticket = ticket_alta(sesion)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]


def test_r1_no_marca_antes_del_vencimiento(sesion: Session) -> None:
    """R1: antes del vencimiento no hay marca."""
    ticket = ticket_alta(sesion)

    verificar_vencidos(sesion, VENCE_RESPUESTA - UN_MINUTO)

    assert slas_marcados(sesion, ticket) == []


def test_r1_marca_un_ticket_abierto_sin_responsable(sesion: Session) -> None:
    """R1: un ticket que nadie tomó también vence."""
    ticket = ticket_alta(sesion, estado="abierto", responsable=None)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]


def test_r1_no_marca_tickets_sin_vencimientos(sesion: Session) -> None:
    """R1: los tickets anteriores a MDA-4 no son verificables."""
    ticket = ticket_alta(sesion, con_vencimientos=False)

    verificar_vencidos(sesion, VENCE_RESOLUCION + timedelta(days=30))

    assert slas_marcados(sesion, ticket) == []


def test_r3_respondido_antes_del_vencimiento_no_se_marca(sesion: Session) -> None:
    """R3: con una respuesta a tiempo no hay marca de primera respuesta."""
    ticket = ticket_alta(sesion)
    responder(sesion, ticket, VENCE_RESPUESTA - UN_MINUTO)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == []


def test_r3_una_respuesta_tardia_no_evita_la_marca(sesion: Session) -> None:
    """R3: si la primera respuesta llegó después del vencimiento, la marca va igual."""
    ticket = ticket_alta(sesion)
    responder(sesion, ticket, VENCE_RESPUESTA + UN_MINUTO)

    verificar_vencidos(sesion, VENCE_RESPUESTA + 5 * UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]
