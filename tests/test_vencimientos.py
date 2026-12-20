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
