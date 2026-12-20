"""Pruebas de los vencimientos de SLA por prioridad (MDA-4: R1 a R5)."""

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket

PLAZOS = {"alta": (1, 8), "media": (4, 24), "baja": (8, 72)}


def _crear(cliente: TestClient, prioridad: str, **extra):
    cuerpo = {
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "incidente",
        "prioridad": prioridad,
        "descripcion": "La impresora no responde",
        **extra,
    }
    respuesta = cliente.post("/tickets", json=cuerpo)
    assert respuesta.status_code == 201
    return respuesta.json()


def _fecha(valor: str) -> datetime:
    return datetime.fromisoformat(valor)


@pytest.mark.parametrize("prioridad", list(PLAZOS))
def test_r1_fija_el_vencimiento_de_primera_respuesta_segun_la_prioridad(
    cliente: TestClient, prioridad: str
) -> None:
    """R1: vencimiento de primera respuesta = creación + plazo de su prioridad."""
    ticket = _crear(cliente, prioridad)

    plazo = _fecha(ticket["vence_primera_respuesta"]) - _fecha(ticket["creado_en"])

    assert plazo == timedelta(hours=PLAZOS[prioridad][0])


@pytest.mark.parametrize("prioridad", list(PLAZOS))
def test_r2_fija_el_vencimiento_de_resolucion_segun_la_prioridad(
    cliente: TestClient, prioridad: str
) -> None:
    """R2: vencimiento de resolución = creación + plazo de su prioridad."""
    ticket = _crear(cliente, prioridad)

    plazo = _fecha(ticket["vence_resolucion"]) - _fecha(ticket["creado_en"])

    assert plazo == timedelta(hours=PLAZOS[prioridad][1])


def test_r2_ignora_vencimientos_enviados_al_crear(cliente: TestClient) -> None:
    """R1 y R2: el sistema fija los vencimientos; lo que llegue en el cuerpo se ignora."""
    ticket = _crear(
        cliente, "alta", vence_primera_respuesta="2000-01-01T00:00:00Z", vence_resolucion="2000-01-01T00:00:00Z"
    )

    assert not ticket["vence_primera_respuesta"].startswith("2000")
    assert not ticket["vence_resolucion"].startswith("2000")


def test_r3_los_vencimientos_se_expresan_en_utc(cliente: TestClient) -> None:
    """R3: los dos vencimientos llegan con desplazamiento cero (UTC)."""
    ticket = _crear(cliente, "media")

    for campo in ("vence_primera_respuesta", "vence_resolucion"):
        assert _fecha(ticket[campo]).utcoffset() == timedelta(0)
        assert ticket[campo].endswith("Z") or ticket[campo].endswith("+00:00")


def test_r4_asignar_reasignar_responder_y_cerrar_no_cambian_los_vencimientos(
    cliente: TestClient,
) -> None:
    """R4: ninguna acción posterior a la creación cambia los vencimientos."""
    ticket = _crear(cliente, "alta")
    esperados = (ticket["vence_primera_respuesta"], ticket["vence_resolucion"])
    base = f"/tickets/{ticket['id']}"

    pasos = [
        cliente.put(f"{base}/responsable", json={"nombre": "Pedro Ruiz"}),
        cliente.put(f"{base}/responsable", json={"nombre": RESPONSABLE}),
        cliente.post(f"{base}/respuestas", json={"autor": RESPONSABLE, "texto": "Lo reviso"}),
        cerrar(cliente, ticket["id"], {"autor": RESPONSABLE, "nota": "Resuelto"}),
    ]

    for paso in pasos:
        assert paso.status_code in (200, 201)
        consultado = cliente.get(base).json()
        assert (consultado["vence_primera_respuesta"], consultado["vence_resolucion"]) == esperados


def test_r5_la_creacion_la_consulta_y_el_listado_devuelven_los_vencimientos(
    cliente: TestClient,
) -> None:
    """R5: el ticket se devuelve con sus dos vencimientos al crearlo, consultarlo y listarlo."""
    creado = _crear(cliente, "baja")

    consultado = cliente.get(f"/tickets/{creado['id']}").json()
    listado = cliente.get("/tickets").json()[0]

    for ticket in (consultado, listado):
        assert ticket["vence_primera_respuesta"] == creado["vence_primera_respuesta"]
        assert ticket["vence_resolucion"] == creado["vence_resolucion"]


def test_r5_un_ticket_previo_a_la_fase_se_devuelve_sin_vencimientos(
    cliente: TestClient, sesion: Session
) -> None:
    """R5: un ticket creado antes de MDA-4 se devuelve con los vencimientos en null."""
    previo = crear_ticket(sesion)

    consultado = cliente.get(f"/tickets/{previo.id}").json()

    assert consultado["vence_primera_respuesta"] is None
    assert consultado["vence_resolucion"] is None
