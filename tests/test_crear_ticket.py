"""Pruebas de la creación de tickets con POST /tickets (T3: R1, R5, R6, R7)."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Ticket


def _datos_validos(**cambios) -> dict[str, str]:
    """Devuelve un cuerpo de creación válido, con espacios y mayúsculas a propósito."""
    datos = {
        "nombre_cliente": "  Ana Pérez  ",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "  Acceso ",
        "prioridad": "ALTA",
        "descripcion": "  No puedo ingresar al sistema  ",
    }
    datos.update(cambios)
    return datos


def test_r1_crear_ticket_valido_devuelve_datos_normalizados(
    cliente: TestClient, sesion: Session
) -> None:
    """R1: al crear un ticket válido se devuelve el ticket con datos normalizados y se guarda."""
    respuesta = cliente.post("/tickets", json=_datos_validos())

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["nombre_cliente"] == "Ana Pérez"
    assert cuerpo["contacto_cliente"] == "ana@ejemplo.com"
    assert cuerpo["categoria"] == "acceso"
    assert cuerpo["prioridad"] == "alta"
    assert cuerpo["descripcion"] == "No puedo ingresar al sistema"

    guardados = sesion.scalars(select(Ticket)).all()
    assert [t.id for t in guardados] == [cuerpo["id"]]


def test_r5_cada_ticket_recibe_un_uuid4_distinto(cliente: TestClient) -> None:
    """R5: el identificador es un UUID4 y no se repite entre tickets."""
    primero = cliente.post("/tickets", json=_datos_validos()).json()["id"]
    segundo = cliente.post("/tickets", json=_datos_validos()).json()["id"]

    assert uuid.UUID(primero).version == 4
    assert uuid.UUID(segundo).version == 4
    assert primero != segundo


def test_r6_ticket_nuevo_queda_abierto(cliente: TestClient) -> None:
    """R6: un ticket recién creado tiene estado 'abierto'."""
    cuerpo = cliente.post("/tickets", json=_datos_validos()).json()

    assert cuerpo["estado"] == "abierto"


def test_r7_fecha_de_creacion_es_utc_y_actual(cliente: TestClient) -> None:
    """R7: la fecha de creación queda en UTC y corresponde al momento de la creación."""
    antes = datetime.now(timezone.utc)
    cuerpo = cliente.post("/tickets", json=_datos_validos()).json()
    despues = datetime.now(timezone.utc)

    creado_en = datetime.fromisoformat(cuerpo["creado_en"])
    assert creado_en.utcoffset() == timedelta(0)
    assert antes - timedelta(seconds=1) <= creado_en <= despues + timedelta(seconds=1)


def test_r5_r6_r7_ignora_campos_que_asigna_el_sistema(cliente: TestClient) -> None:
    """Los campos id, estado y creado_en enviados por el cliente se ignoran."""
    cuerpo = cliente.post(
        "/tickets",
        json=_datos_validos(
            id="mi-id-manual",
            estado="cerrado",
            creado_en="2020-01-01T00:00:00Z",
        ),
    ).json()

    assert cuerpo["id"] != "mi-id-manual"
    assert uuid.UUID(cuerpo["id"]).version == 4
    assert cuerpo["estado"] == "abierto"
    assert datetime.fromisoformat(cuerpo["creado_en"]).year >= datetime.now(timezone.utc).year
