"""Pruebas de los errores al cerrar: ticket inexistente y motivo del rechazo (MDA-3 T5: R10, R11)."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket


@pytest.mark.parametrize("ticket_id", [str(uuid.uuid4()), "no-es-un-uuid"])
def test_r10_cerrar_un_ticket_inexistente_informa_que_no_existe(
    cliente: TestClient, ticket_id: str
) -> None:
    """R10: cerrar un identificador que no corresponde a ningún ticket responde 404."""
    respuesta = cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Listo"})

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Ticket no encontrado"


def test_r11_informa_el_motivo_si_el_ticket_no_esta_en_curso(
    cliente: TestClient, sesion: Session
) -> None:
    """R11: el rechazo por estado dice que solo se cierra un ticket en curso."""
    ticket = crear_ticket(sesion, estado="abierto", responsable=None)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Listo"})

    assert respuesta.status_code == 409
    assert "en curso" in respuesta.json()["detail"]


def test_r11_informa_el_motivo_si_no_es_el_responsable(cliente: TestClient, sesion: Session) -> None:
    """R11: el rechazo por autor dice que solo el responsable cierra."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": "Pedro Ruiz", "nota": "Listo"})

    assert respuesta.status_code == 409
    assert "responsable" in respuesta.json()["detail"]


def test_r11_informa_el_campo_si_la_nota_es_invalida(cliente: TestClient, sesion: Session) -> None:
    """R11: el rechazo por nota inválida señala el campo nota."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "   "})

    assert respuesta.status_code == 422
    assert any(error["loc"][-1] == "nota" for error in respuesta.json()["detail"])
