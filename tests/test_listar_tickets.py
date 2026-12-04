"""Pruebas del listado de tickets con GET /tickets (T6: R10, R11)."""

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modelos import Ticket


def _guardar_ticket(sesion: Session, nombre: str, creado_en: datetime) -> Ticket:
    """Guarda un ticket de prueba con la fecha indicada y lo devuelve."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente=nombre,
        contacto_cliente="contacto@ejemplo.com",
        categoria="consulta",
        prioridad="baja",
        descripcion="Consulta de prueba",
        estado="abierto",
        creado_en=creado_en,
    )
    sesion.add(ticket)
    sesion.commit()
    return ticket


def test_r10_listado_va_del_mas_reciente_al_mas_antiguo(
    cliente: TestClient, sesion: Session
) -> None:
    """R10: el listado trae todos los tickets, del más reciente al más antiguo."""
    _guardar_ticket(sesion, "medio", datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc))
    _guardar_ticket(sesion, "antiguo", datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))
    _guardar_ticket(sesion, "reciente", datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc))

    respuesta = cliente.get("/tickets")

    assert respuesta.status_code == 200
    assert [t["nombre_cliente"] for t in respuesta.json()] == [
        "reciente",
        "medio",
        "antiguo",
    ]


def test_r10_empate_de_fecha_se_ordena_del_ultimo_creado_al_primero(
    cliente: TestClient, sesion: Session
) -> None:
    """R10: si dos tickets tienen la misma fecha, va primero el creado último."""
    misma_fecha = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    _guardar_ticket(sesion, "primero", misma_fecha)
    _guardar_ticket(sesion, "segundo", misma_fecha)
    _guardar_ticket(sesion, "tercero", misma_fecha)

    respuesta = cliente.get("/tickets")

    assert [t["nombre_cliente"] for t in respuesta.json()] == [
        "tercero",
        "segundo",
        "primero",
    ]


def test_r11_sin_tickets_devuelve_listado_vacio(cliente: TestClient) -> None:
    """R11: si no hay tickets, el listado vacío se devuelve con 200."""
    respuesta = cliente.get("/tickets")

    assert respuesta.status_code == 200
    assert respuesta.json() == []
