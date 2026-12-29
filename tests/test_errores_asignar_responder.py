"""Pruebas de los errores de asignar y responder: ticket inexistente y motivo del rechazo (MDA-2 T6: R10, R11)."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

CREADO_EN = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)
IDENTIFICADORES_QUE_NO_EXISTEN = [str(uuid.uuid4()), "no-es-un-uuid", "123"]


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


def _campos_con_error(respuesta) -> set[str]:
    """Devuelve los nombres de campo que la API informa como faltantes o inválidos."""
    return {error["loc"][-1] for error in respuesta.json()["detail"]}


@pytest.mark.parametrize("ticket_id", IDENTIFICADORES_QUE_NO_EXISTEN)
def test_r10_asignar_a_un_ticket_que_no_existe_informa_que_no_existe(
    cliente: TestClient, ticket_id: str
) -> None:
    """R10: asignar un identificador sin ticket informa que el ticket no existe."""
    respuesta = cliente.put(f"/tickets/{ticket_id}/responsable", json={"nombre": "Laura Gómez"})

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Ticket no encontrado"}


@pytest.mark.parametrize("ticket_id", IDENTIFICADORES_QUE_NO_EXISTEN)
def test_r10_responder_a_un_ticket_que_no_existe_informa_que_no_existe(
    cliente: TestClient, ticket_id: str
) -> None:
    """R10: responder a un identificador sin ticket informa que el ticket no existe."""
    respuesta = cliente.post(
        f"/tickets/{ticket_id}/respuestas", json={"autor": "Laura Gómez", "texto": "Hola"}
    )

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Ticket no encontrado"}


def test_r10_asignar_o_responder_a_un_ticket_que_no_existe_no_registra_nada(
    cliente: TestClient, sesion: Session
) -> None:
    """R10: ni se crea un ticket ni queda una respuesta huérfana."""
    ticket_id = str(uuid.uuid4())

    cliente.put(f"/tickets/{ticket_id}/responsable", json={"nombre": "Laura Gómez"})
    cliente.post(f"/tickets/{ticket_id}/respuestas", json={"autor": "Laura Gómez", "texto": "Hola"})

    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    assert sesion.scalars(select(Ticket)).all() == []
    assert sesion.scalars(select(Respuesta)).all() == []


def test_r11_el_rechazo_de_una_asignacion_informa_que_el_nombre_es_invalido(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: una asignación rechazada por el nombre informa el campo y el motivo."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = cliente.put(f"/tickets/{ticket.id}/responsable", json={"nombre": "   "})

    assert respuesta.status_code == 422
    assert _campos_con_error(respuesta) == {"nombre"}
    assert all(error["msg"] for error in respuesta.json()["detail"])


def test_r11_el_rechazo_por_un_cuerpo_sin_nombre_informa_que_falta(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: una asignación sin nombre informa que el nombre falta."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = cliente.put(f"/tickets/{ticket.id}/responsable", json={})

    assert respuesta.status_code == 422
    assert _campos_con_error(respuesta) == {"nombre"}


def test_r11_el_rechazo_de_una_respuesta_informa_todos_los_datos_invalidos(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: una respuesta con autor y texto vacíos informa ambos campos."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = cliente.post(f"/tickets/{ticket.id}/respuestas", json={"autor": " ", "texto": ""})

    assert respuesta.status_code == 422
    assert _campos_con_error(respuesta) == {"autor", "texto"}


def test_r11_el_rechazo_por_ticket_sin_responsable_informa_el_motivo(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: responder a un ticket sin responsable informa que hay que asignarlo antes."""
    ticket = _crear_ticket_en_base(sesion, estado="abierto", responsable=None)

    respuesta = cliente.post(
        f"/tickets/{ticket.id}/respuestas", json={"autor": "Laura Gómez", "texto": "Hola"}
    )

    assert respuesta.status_code == 409
    motivo = respuesta.json()["detail"]
    assert "no tiene responsable" in motivo
    assert "asignarlo" in motivo


def test_r11_el_rechazo_por_autor_distinto_informa_que_solo_responde_el_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: responder quien no es el responsable informa que solo él puede hacerlo."""
    ticket = _crear_ticket_en_base(sesion, responsable="Laura Gómez")

    respuesta = cliente.post(
        f"/tickets/{ticket.id}/respuestas", json={"autor": "Pablo Ruiz", "texto": "Hola"}
    )

    assert respuesta.status_code == 409
    assert "Solo el responsable" in respuesta.json()["detail"]


def test_r11_cada_causa_de_rechazo_informa_un_motivo_distinto(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: el motivo permite distinguir un ticket sin responsable de un autor equivocado."""
    sin_responsable = _crear_ticket_en_base(sesion, estado="abierto", responsable=None)
    con_responsable = _crear_ticket_en_base(sesion, responsable="Laura Gómez")

    por_ticket = cliente.post(
        f"/tickets/{sin_responsable.id}/respuestas", json={"autor": "Laura Gómez", "texto": "Hola"}
    )
    por_autor = cliente.post(
        f"/tickets/{con_responsable.id}/respuestas", json={"autor": "Pablo Ruiz", "texto": "Hola"}
    )

    assert por_ticket.json()["detail"] != por_autor.json()["detail"]
