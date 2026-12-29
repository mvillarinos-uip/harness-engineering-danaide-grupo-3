"""Pruebas de los rechazos al responder un ticket (MDA-2 T4: R5, R6, R7)."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

CREADO_EN = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)


def _crear_ticket_en_base(
    sesion: Session, *, estado: str = "en curso", responsable: str | None = "Laura Gómez"
) -> Ticket:
    """Guarda un ticket de prueba en la base; por defecto, en curso con responsable."""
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
    sesion.commit()
    return ticket


def _responder(cliente: TestClient, ticket_id: str, cuerpo: dict):
    """Pide registrar una respuesta con el cuerpo indicado."""
    return cliente.post(f"/tickets/{ticket_id}/respuestas", json=cuerpo)


def _cantidad_de_respuestas(sesion: Session, ticket_id: str) -> int:
    """Cuenta las respuestas confirmadas del ticket, leyéndolas de la base."""
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    return len(list(sesion.scalars(select(Respuesta).where(Respuesta.ticket_id == ticket_id))))


def _campos_con_error(respuesta) -> set[str]:
    """Devuelve los nombres de campo que la API informa como faltantes o inválidos."""
    return {error["loc"][-1] for error in respuesta.json()["detail"]}


@pytest.mark.parametrize("texto", ["", "   ", "\t\n"])
def test_r5_rechaza_texto_vacio_o_de_solo_espacios(
    cliente: TestClient, sesion: Session, texto: str
) -> None:
    """R5: un texto vacío o de solo espacios rechaza la respuesta sin registrar nada."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": texto})

    assert respuesta.status_code == 422
    assert "texto" in _campos_con_error(respuesta)
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0


def test_r5_rechaza_cuerpo_sin_texto(cliente: TestClient, sesion: Session) -> None:
    """R5: un cuerpo sin texto rechaza la respuesta sin registrar nada."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _responder(cliente, ticket.id, {"autor": "Laura Gómez"})

    assert respuesta.status_code == 422
    assert "texto" in _campos_con_error(respuesta)
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0


def test_r5_rechaza_texto_de_mas_de_1000_caracteres(
    cliente: TestClient, sesion: Session
) -> None:
    """R5: un texto de 1001 caracteres rechaza la respuesta sin registrar nada."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": "t" * 1001})

    assert respuesta.status_code == 422
    assert "texto" in _campos_con_error(respuesta)
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0


def test_r5_acepta_texto_de_1000_caracteres_aunque_tenga_espacios_en_los_extremos(
    cliente: TestClient, sesion: Session
) -> None:
    """R5: el largo se mide tras recortar espacios, así que 1000 caracteres es válido."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _responder(
        cliente, ticket.id, {"autor": "Laura Gómez", "texto": "  " + "t" * 1000 + "  "}
    )

    assert respuesta.status_code == 201
    assert _cantidad_de_respuestas(sesion, ticket.id) == 1


def test_r6_rechaza_la_respuesta_si_el_ticket_no_tiene_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R6: un ticket abierto, sin responsable, no recibe respuestas."""
    ticket = _crear_ticket_en_base(sesion, estado="abierto", responsable=None)

    respuesta = _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": "Hola"})

    assert respuesta.status_code == 409
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    guardado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert guardado is not None
    assert guardado.estado == "abierto"
    assert guardado.responsable is None


def test_r7_rechaza_la_respuesta_si_el_autor_no_es_el_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R7: la respuesta de otra persona se rechaza sin registrar nada ni tocar el ticket."""
    ticket = _crear_ticket_en_base(sesion, responsable="Laura Gómez")

    respuesta = _responder(cliente, ticket.id, {"autor": "Pablo Ruiz", "texto": "Yo me ocupo"})

    assert respuesta.status_code == 409
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    guardado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert guardado is not None
    assert guardado.estado == "en curso"
    assert guardado.responsable == "Laura Gómez"


@pytest.mark.parametrize("autor", ["Laura", "Laura Gómez Pérez", "Laura Gomez", "Laura  Gómez"])
def test_r7_rechaza_nombres_parecidos_pero_distintos(
    cliente: TestClient, sesion: Session, autor: str
) -> None:
    """R7: solo cuentan las diferencias de mayúsculas y de espacios en los extremos."""
    ticket = _crear_ticket_en_base(sesion, responsable="Laura Gómez")

    respuesta = _responder(cliente, ticket.id, {"autor": autor, "texto": "Hola"})

    assert respuesta.status_code == 409
    assert _cantidad_de_respuestas(sesion, ticket.id) == 0


def test_r7_tras_reasignar_solo_responde_el_nuevo_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R7: al reasignar el ticket, quien lo tenía antes deja de poder responder."""
    ticket = _crear_ticket_en_base(sesion, responsable="Laura Gómez")
    assert cliente.put(f"/tickets/{ticket.id}/responsable", json={"nombre": "Pablo Ruiz"}).status_code == 200

    anterior = _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": "Sigo yo"})
    nuevo = _responder(cliente, ticket.id, {"autor": "Pablo Ruiz", "texto": "Lo tomo"})

    assert anterior.status_code == 409
    assert nuevo.status_code == 201
    assert _cantidad_de_respuestas(sesion, ticket.id) == 1
