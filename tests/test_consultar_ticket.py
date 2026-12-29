"""Pruebas de la consulta de un ticket por ID con GET /tickets/{ticket_id} (T5: R8, R9)."""

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modelos import Ticket


def _crear_ticket_en_base(sesion: Session) -> Ticket:
    """Guarda un ticket de prueba directamente en la base y lo devuelve."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="incidente",
        prioridad="media",
        descripcion="La impresora de planta 2 no responde",
        estado="abierto",
        creado_en=datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc),
    )
    sesion.add(ticket)
    sesion.commit()
    return ticket


def test_r8_consultar_ticket_existente_devuelve_todos_sus_datos(
    cliente: TestClient, sesion: Session
) -> None:
    """R8: consultar un ticket por su ID devuelve todos sus datos."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = cliente.get(f"/tickets/{ticket.id}")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": ticket.id,
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "incidente",
        "prioridad": "media",
        "descripcion": "La impresora de planta 2 no responde",
        "estado": "abierto",
        "creado_en": "2026-12-04T15:30:00Z",
        "responsable": None,
        "respuestas": [],
        "nota_cierre": None,
        "cerrado_en": None,
        "vence_primera_respuesta": None,
        "vence_resolucion": None,
        "nivel": 1,
        "marcas": [],
    }


def test_r9_id_inexistente_informa_que_el_ticket_no_existe(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: si el ID no corresponde a ningún ticket, la respuesta informa que no existe."""
    _crear_ticket_en_base(sesion)

    respuesta = cliente.get(f"/tickets/{uuid.uuid4()}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Ticket no encontrado"}


def test_r9_formato_no_uuid_informa_que_el_ticket_no_existe(cliente: TestClient) -> None:
    """R9: un ID con formato no UUID responde 404 y no un error de servidor."""
    respuesta = cliente.get("/tickets/no-es-un-uuid")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Ticket no encontrado"}
