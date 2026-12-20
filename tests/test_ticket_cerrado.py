"""Pruebas del ticket cerrado: rechaza respuestas y asignaciones, y la consulta muestra el cierre (MDA-3 T4: R7, R8, R9)."""

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket, releer


def _ticket_cerrado(cliente: TestClient, sesion: Session):
    ticket = crear_ticket(sesion, respuestas=("Cambié el tóner",))
    assert cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Resuelto"}).status_code == 200
    return ticket


def test_r7_un_ticket_cerrado_rechaza_respuestas_del_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R7: ni el responsable puede responder un ticket cerrado, y se informa el motivo."""
    ticket = _ticket_cerrado(cliente, sesion)

    respuesta = cliente.post(
        f"/tickets/{ticket.id}/respuestas", json={"autor": RESPONSABLE, "texto": "Una más"}
    )

    assert respuesta.status_code == 409
    assert "cerrado" in respuesta.json()["detail"]
    assert len(releer(sesion, ticket.id).respuestas) == 1


def test_r8_un_ticket_cerrado_rechaza_asignaciones(cliente: TestClient, sesion: Session) -> None:
    """R8: un ticket cerrado no cambia de responsable ni de estado, y se informa el motivo."""
    ticket = _ticket_cerrado(cliente, sesion)

    respuesta = cliente.put(f"/tickets/{ticket.id}/responsable", json={"nombre": "Pedro Ruiz"})

    assert respuesta.status_code == 409
    assert "cerrado" in respuesta.json()["detail"]
    guardado = releer(sesion, ticket.id)
    assert guardado.responsable == RESPONSABLE
    assert guardado.estado == "cerrado"


def test_r8_un_ticket_cerrado_rechaza_reasignarlo_al_mismo_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R8: tampoco se acepta asignarlo a quien ya es responsable (lo reabriría a «en curso»)."""
    ticket = _ticket_cerrado(cliente, sesion)

    respuesta = cliente.put(f"/tickets/{ticket.id}/responsable", json={"nombre": RESPONSABLE})

    assert respuesta.status_code == 409
    assert releer(sesion, ticket.id).estado == "cerrado"


def test_r9_la_consulta_de_un_ticket_cerrado_devuelve_nota_y_fecha(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: la consulta devuelve la nota y la fecha de cierre en UTC."""
    ticket = _ticket_cerrado(cliente, sesion)

    cuerpo = cliente.get(f"/tickets/{ticket.id}").json()

    assert cuerpo["estado"] == "cerrado"
    assert cuerpo["nota_cierre"] == "Resuelto"
    assert datetime.fromisoformat(cuerpo["cerrado_en"]).utcoffset().total_seconds() == 0


def test_r9_la_consulta_de_un_ticket_no_cerrado_devuelve_cierre_nulo(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: si el ticket no está cerrado, nota y fecha de cierre vienen en null."""
    ticket = crear_ticket(sesion)

    cuerpo = cliente.get(f"/tickets/{ticket.id}").json()

    assert cuerpo["nota_cierre"] is None
    assert cuerpo["cerrado_en"] is None
