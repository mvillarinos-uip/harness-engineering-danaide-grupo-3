"""Pruebas de cerrar un ticket con POST /tickets/{ticket_id}/cierre (MDA-3 T2: R1, R2, R6)."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.esquemas import _a_utc
from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket, releer


def test_r1_el_responsable_cierra_un_ticket_en_curso(cliente: TestClient, sesion: Session) -> None:
    """R1: el responsable cierra un ticket en curso con nota válida y el ticket queda cerrado."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Se cambió el tóner"})

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "cerrado"
    assert releer(sesion, ticket.id).estado == "cerrado"


def test_r1_cierra_sin_respuestas_previas(cliente: TestClient, sesion: Session) -> None:
    """R1 (D10 del plan): no hace falta una respuesta registrada para cerrar."""
    ticket = crear_ticket(sesion, respuestas=())

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Resuelto por teléfono"})

    assert respuesta.status_code == 200
    assert releer(sesion, ticket.id).estado == "cerrado"


def test_r2_registra_la_nota_recortada_y_la_fecha_de_cierre_en_utc(
    cliente: TestClient, sesion: Session
) -> None:
    """R2: la nota se guarda sin espacios en los extremos y la fecha de cierre queda en UTC."""
    ticket = crear_ticket(sesion)
    antes = datetime.now(timezone.utc)

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "  Se cambió el tóner  "})

    despues = datetime.now(timezone.utc)
    cuerpo = respuesta.json()
    assert cuerpo["nota_cierre"] == "Se cambió el tóner"
    cerrado_en = datetime.fromisoformat(cuerpo["cerrado_en"])
    assert cerrado_en.utcoffset().total_seconds() == 0
    assert antes <= cerrado_en <= despues
    guardado = releer(sesion, ticket.id)
    assert guardado.nota_cierre == "Se cambió el tóner"
    assert antes <= _a_utc(guardado.cerrado_en) <= despues


def test_r2_ignora_estado_y_fecha_enviados_en_el_cuerpo(cliente: TestClient, sesion: Session) -> None:
    """R2: el sistema fija la fecha de cierre; lo que llegue en el cuerpo se ignora."""
    ticket = crear_ticket(sesion)

    respuesta = cerrar(
        cliente,
        ticket.id,
        {"autor": RESPONSABLE, "nota": "Listo", "estado": "abierto", "cerrado_en": "2000-01-01T00:00:00Z"},
    )

    assert respuesta.json()["estado"] == "cerrado"
    assert not respuesta.json()["cerrado_en"].startswith("2000")


def test_r6_conserva_responsable_y_respuestas(cliente: TestClient, sesion: Session) -> None:
    """R6: cerrar no cambia el responsable ni borra las respuestas."""
    ticket = crear_ticket(sesion, respuestas=("Reinicié el equipo", "Cambié el tóner"))

    respuesta = cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Resuelto"})

    cuerpo = respuesta.json()
    assert cuerpo["responsable"] == RESPONSABLE
    assert [r["texto"] for r in cuerpo["respuestas"]] == ["Reinicié el equipo", "Cambié el tóner"]
    guardado = releer(sesion, ticket.id)
    assert guardado.responsable == RESPONSABLE
    assert len(guardado.respuestas) == 2
