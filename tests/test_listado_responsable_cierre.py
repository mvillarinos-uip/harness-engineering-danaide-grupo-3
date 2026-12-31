"""Pruebas del responsable (MDA-2) y de la fecha de cierre (MDA-3) en el listado de tickets (R12 de los dos specs)."""

from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket


def _del_listado(cliente: TestClient, ticket_id: str) -> dict:
    """Pide el listado y devuelve la entrada de ese ticket."""
    respuesta = cliente.get("/tickets")
    assert respuesta.status_code == 200
    return next(t for t in respuesta.json() if t["id"] == ticket_id)


def test_r12_el_listado_devuelve_el_responsable_de_cada_ticket(
    cliente: TestClient, sesion: Session
) -> None:
    """R12 (002): cada ticket trae su responsable, o null si nadie lo tomó."""
    asignado = crear_ticket(sesion).id
    sin_asignar = crear_ticket(sesion, estado="abierto", responsable=None).id

    assert _del_listado(cliente, asignado)["responsable"] == RESPONSABLE
    assert _del_listado(cliente, sin_asignar)["responsable"] is None


def test_r12_el_listado_no_devuelve_las_respuestas(cliente: TestClient, sesion: Session) -> None:
    """R12 (002): las respuestas se ven al consultar el ticket, no en el listado."""
    ticket_id = crear_ticket(sesion, respuestas=("Lo reviso",)).id

    assert "respuestas" not in _del_listado(cliente, ticket_id)


def test_r12_el_listado_devuelve_la_fecha_de_cierre_en_utc(
    cliente: TestClient, sesion: Session
) -> None:
    """R12 (003): un ticket cerrado trae su fecha de cierre, la misma que en la consulta."""
    ticket_id = crear_ticket(sesion).id
    cierre = cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Resuelto"}).json()

    cerrado_en = _del_listado(cliente, ticket_id)["cerrado_en"]

    assert cerrado_en == cierre["cerrado_en"]
    assert datetime.fromisoformat(cerrado_en).utcoffset() == timedelta(0)


def test_r12_un_ticket_sin_cerrar_se_lista_sin_fecha_de_cierre(
    cliente: TestClient, sesion: Session
) -> None:
    """R12 (003): si el ticket no está cerrado, la fecha de cierre es null."""
    ticket_id = crear_ticket(sesion).id

    entrada = _del_listado(cliente, ticket_id)

    assert "cerrado_en" in entrada
    assert entrada["cerrado_en"] is None


def test_r12_el_listado_no_devuelve_la_nota_de_cierre(cliente: TestClient, sesion: Session) -> None:
    """R12 (003): la nota se ve al consultar el ticket, no en el listado."""
    ticket_id = crear_ticket(sesion).id
    cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Resuelto"})

    assert "nota_cierre" not in _del_listado(cliente, ticket_id)
    assert cliente.get(f"/tickets/{ticket_id}").json()["nota_cierre"] == "Resuelto"


def test_r12_un_ticket_recien_creado_no_tiene_responsable_ni_cierre(cliente: TestClient) -> None:
    """R12 (002 y 003): la creación devuelve los dos datos en null, aunque se los envíen."""
    respuesta = cliente.post(
        "/tickets",
        json={
            "nombre_cliente": "Ana Pérez",
            "contacto_cliente": "ana@ejemplo.com",
            "categoria": "incidente",
            "prioridad": "media",
            "descripcion": "La impresora no responde",
            "responsable": RESPONSABLE,
            "cerrado_en": "2026-12-31T12:00:00Z",
        },
    )

    assert respuesta.status_code == 201
    creado = respuesta.json()
    assert (creado["responsable"], creado["cerrado_en"]) == (None, None)
    listado = _del_listado(cliente, creado["id"])
    assert (listado["responsable"], listado["cerrado_en"]) == (None, None)
