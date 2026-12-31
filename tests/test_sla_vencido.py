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


def test_r1_marca_justo_en_el_vencimiento(sesion: Session) -> None:
    """R1: a la hora exacta del vencimiento ya está vencido."""
    ticket = ticket_alta(sesion)

    verificar_vencidos(sesion, VENCE_RESPUESTA)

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


# T3 · Resolución

def test_r2_marca_la_resolucion_vencida(sesion: Session) -> None:
    """R2: pasado el vencimiento de resolución sin cerrar, el ticket queda marcado."""
    ticket = ticket_alta(sesion)
    responder(sesion, ticket, VENCE_RESPUESTA - UN_MINUTO)

    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["resolucion"]


def test_r2_si_vencen_los_dos_se_marcan_los_dos(sesion: Session) -> None:
    """R2: un ticket puede tener las dos marcas."""
    ticket = ticket_alta(sesion)

    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    assert sorted(slas_marcados(sesion, ticket)) == ["primera_respuesta", "resolucion"]


def test_r4_cerrado_antes_del_vencimiento_no_se_marca(sesion: Session) -> None:
    """R4: un ticket cerrado a tiempo no recibe marca de resolución."""
    ticket = ticket_alta(sesion)
    responder(sesion, ticket, VENCE_RESPUESTA - UN_MINUTO)
    cerrar_en(sesion, ticket, VENCE_RESOLUCION - UN_MINUTO)

    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == []


# T4 · Escalar

def _marca(sesion: Session, ticket, sla: str):
    sesion.expire_all()
    return next(m for m in ticket.marcas if m.sla == sla)


def test_r6_la_marca_escala_de_1_a_2(sesion: Session) -> None:
    """R6: un ticket en nivel 1 sube a 2 al marcarse, y la marca guarda los dos niveles."""
    ticket = ticket_alta(sesion, nivel=1)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    marca = _marca(sesion, ticket, "primera_respuesta")
    assert ticket.nivel == 2
    assert (marca.nivel_antes, marca.nivel_despues) == (1, 2)


def test_r6_la_marca_escala_de_2_a_3(sesion: Session) -> None:
    """R6: un ticket en nivel 2 sube a 3."""
    ticket = ticket_alta(sesion, nivel=2)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    assert ticket.nivel == 3


def test_r6_cada_sla_vencido_escala_una_vez(sesion: Session) -> None:
    """R6 (D10 del plan): primera respuesta vencida 1→2 y, después, resolución vencida 2→3."""
    ticket = ticket_alta(sesion, nivel=1)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)
    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    assert ticket.nivel == 3
    assert (_marca(sesion, ticket, "resolucion").nivel_antes, ticket.nivel) == (2, 3)


def test_r6_el_responsable_y_el_estado_no_cambian_al_escalar(sesion: Session) -> None:
    """R6: se escala con la regla de MDA-5, que solo cambia el nivel."""
    ticket = ticket_alta(sesion)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    sesion.expire_all()
    assert (ticket.estado, ticket.responsable) == ("en curso", "Laura Gómez")


# T5 · Nivel 3

def test_r7_en_nivel_3_se_marca_y_queda_en_nivel_3(sesion: Session) -> None:
    """R7: un ticket en nivel 3 recibe la marca y no sube."""
    ticket = ticket_alta(sesion, nivel=3)

    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    marca = _marca(sesion, ticket, "primera_respuesta")
    assert ticket.nivel == 3
    assert (marca.nivel_antes, marca.nivel_despues) == (3, 3)


# T6 · Una sola marca, que queda

def test_r8_verificar_de_nuevo_no_vuelve_a_marcar_ni_a_escalar(sesion: Session) -> None:
    """R8: verificar varias veces deja una marca por SLA y un solo escalamiento."""
    ticket = ticket_alta(sesion, nivel=1)

    for minuto in range(1, 6):
        verificar_vencidos(sesion, VENCE_RESPUESTA + minuto * UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]
    assert ticket.nivel == 2


def test_r8_la_segunda_verificacion_no_registra_marcas_nuevas(sesion: Session) -> None:
    """R8: la segunda pasada informa cero marcas nuevas."""
    ticket_alta(sesion)

    assert verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO) == 1
    assert verificar_vencidos(sesion, VENCE_RESPUESTA + 2 * UN_MINUTO) == 0


def test_r11_la_marca_queda_aunque_despues_se_responda_y_se_cierre(sesion: Session) -> None:
    """R11: responder o cerrar después no borra la marca."""
    ticket = ticket_alta(sesion)
    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    responder(sesion, ticket, VENCE_RESPUESTA + 2 * UN_MINUTO)
    cerrar_en(sesion, ticket, VENCE_RESPUESTA + 3 * UN_MINUTO)
    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]
