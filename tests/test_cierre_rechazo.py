"""Pruebas de los rechazos al cerrar un ticket (MDA-3 T3: R3, R4, R5)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket, releer


def _sin_cambios(sesion: Session, ticket_id: str, estado: str) -> None:
    """Un rechazo no deja rastro: ni estado, ni nota, ni fecha de cierre cambian."""
    guardado = releer(sesion, ticket_id)
    assert guardado.estado == estado
    assert guardado.nota_cierre is None
    assert guardado.cerrado_en is None


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"autor": RESPONSABLE},
        {"autor": RESPONSABLE, "nota": ""},
        {"autor": RESPONSABLE, "nota": "    "},
        {"autor": RESPONSABLE, "nota": "x" * 1001},
        {"autor": RESPONSABLE, "nota": "  " + "x" * 1001 + "  "},
    ],
    ids=["falta", "vacia", "solo_espacios", "1001_caracteres", "1001_tras_recortar"],
)
def test_r3_rechaza_nota_faltante_vacia_o_larga(
    cliente: TestClient, sesion: Session, cuerpo: dict
) -> None:
    """R3: una nota faltante, vacía o de más de 1000 caracteres tras recortar rechaza el cierre."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, cuerpo)

    assert respuesta.status_code == 422
    _sin_cambios(sesion, ticket.id, "en curso")


def test_r3_acepta_nota_de_1000_caracteres_con_espacios_alrededor(
    cliente: TestClient, sesion: Session
) -> None:
    """R3: el límite se mide tras recortar; 1000 caracteres justos se aceptan."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "  " + "x" * 1000 + "  "})

    assert respuesta.status_code == 200


def test_r4_rechaza_cerrar_un_ticket_abierto(cliente: TestClient, sesion: Session) -> None:
    """R4: un ticket abierto (sin responsable) no se cierra."""
    ticket = crear_ticket(sesion, estado="abierto", responsable=None)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Listo"})

    assert respuesta.status_code == 409
    _sin_cambios(sesion, ticket.id, "abierto")


def test_r4_rechaza_cerrar_un_ticket_ya_cerrado(cliente: TestClient, sesion: Session) -> None:
    """R4: un ticket cerrado no se vuelve a cerrar y conserva su primer cierre."""
    ticket = crear_ticket(sesion)
    primero = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Primer cierre"}).json()

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Segundo cierre"})

    assert respuesta.status_code == 409
    guardado = releer(sesion, ticket.id)
    assert guardado.nota_cierre == "Primer cierre"
    assert primero["cerrado_en"] is not None


@pytest.mark.parametrize("autor", ["Pedro Ruiz", "Laura"])
def test_r5_rechaza_que_cierre_quien_no_es_el_responsable(
    cliente: TestClient, sesion: Session, autor: str
) -> None:
    """R5: solo el responsable cierra."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": autor, "nota": "Listo"})

    assert respuesta.status_code == 409
    _sin_cambios(sesion, ticket.id, "en curso")


def test_r5_rechaza_cierre_sin_autor(cliente: TestClient, sesion: Session) -> None:
    """R5: si el nombre de quien cierra falta, no es el responsable."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"nota": "Listo"})

    assert respuesta.status_code == 422
    _sin_cambios(sesion, ticket.id, "en curso")


def test_r5_el_responsable_cierra_aunque_cambien_mayusculas_y_espacios(
    cliente: TestClient, sesion: Session
) -> None:
    """R5: «es el responsable» compara el nombre recortado sin distinguir mayúsculas."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": "  laura GÓMEZ ", "nota": "Listo"})

    assert respuesta.status_code == 200
