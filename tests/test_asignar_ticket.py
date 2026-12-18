"""Pruebas de asignar y reasignar un ticket con PUT /tickets/{ticket_id}/responsable (MDA-2 T2: R1, R2, R3)."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Ticket

CREADO_EN = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)


def _crear_ticket_en_base(
    sesion: Session, *, estado: str = "abierto", responsable: str | None = None
) -> Ticket:
    """Guarda un ticket de prueba directamente en la base y lo devuelve."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="incidente",
        prioridad="media",
        descripcion="La impresora de planta 2 no responde",
        estado=estado,
        creado_en=CREADO_EN,
        responsable=responsable,
    )
    sesion.add(ticket)
    sesion.commit()
    return ticket


def _ticket_guardado(sesion: Session, ticket_id: str) -> Ticket:
    """Vuelve a leer el ticket desde la base, viendo solo lo que la ruta confirmó."""
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    ticket = sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
    assert ticket is not None
    return ticket


def _asignar(cliente: TestClient, ticket_id: str, cuerpo: dict):
    """Pide asignar el ticket con el cuerpo indicado."""
    return cliente.put(f"/tickets/{ticket_id}/responsable", json=cuerpo)


def test_r1_asignar_ticket_abierto_registra_al_responsable_y_lo_pasa_a_en_curso(
    cliente: TestClient, sesion: Session
) -> None:
    """R1: asignar un ticket abierto a una persona con nombre válido lo deja en curso."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {"nombre": "Laura Gómez"})

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == ticket.id
    assert respuesta.json()["estado"] == "en curso"
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable == "Laura Gómez"
    assert guardado.estado == "en curso"


def test_r1_recorta_los_espacios_del_nombre_del_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R1: el responsable se guarda sin los espacios de los extremos."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {"nombre": "   Laura Gómez  "})

    assert respuesta.status_code == 200
    assert _ticket_guardado(sesion, ticket.id).responsable == "Laura Gómez"


def test_r1_ignora_los_campos_que_asigna_el_sistema(
    cliente: TestClient, sesion: Session
) -> None:
    """R1: un estado, un id o una fecha enviados en el cuerpo no cambian el ticket."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(
        cliente,
        ticket.id,
        {
            "nombre": "Laura Gómez",
            "estado": "cerrado",
            "id": "otro-id",
            "creado_en": "2020-01-01T00:00:00Z",
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "en curso"
    assert respuesta.json()["id"] == ticket.id
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.id == ticket.id
    assert guardado.estado == "en curso"
    assert guardado.creado_en.replace(tzinfo=timezone.utc) == CREADO_EN


def test_r2_reasignar_ticket_en_curso_reemplaza_al_responsable_y_sigue_en_curso(
    cliente: TestClient, sesion: Session
) -> None:
    """R2: asignar un ticket en curso a otra persona reemplaza al responsable."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")

    respuesta = _asignar(cliente, ticket.id, {"nombre": "Pablo Ruiz"})

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "en curso"
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable == "Pablo Ruiz"
    assert guardado.estado == "en curso"


def test_r2_asignar_a_quien_ya_es_responsable_deja_el_ticket_igual(
    cliente: TestClient, sesion: Session
) -> None:
    """R2 (D10 del plan, pendiente de confirmar): asignar a quien ya es responsable se acepta."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")

    respuesta = _asignar(cliente, ticket.id, {"nombre": "Laura Gómez"})

    assert respuesta.status_code == 200
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable == "Laura Gómez"
    assert guardado.estado == "en curso"


@pytest.mark.parametrize("nombre", ["", "   ", "\t\n"])
def test_r3_rechaza_nombre_vacio_o_de_solo_espacios_sin_tocar_el_ticket(
    cliente: TestClient, sesion: Session, nombre: str
) -> None:
    """R3: un nombre vacío o de solo espacios rechaza la asignación."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {"nombre": nombre})

    assert respuesta.status_code == 422
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable is None
    assert guardado.estado == "abierto"


def test_r3_rechaza_cuerpo_sin_nombre_sin_tocar_el_ticket(
    cliente: TestClient, sesion: Session
) -> None:
    """R3: un cuerpo sin nombre rechaza la asignación."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {})

    assert respuesta.status_code == 422
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable is None
    assert guardado.estado == "abierto"


def test_r3_rechaza_nombre_de_mas_de_100_caracteres_sin_tocar_el_ticket(
    cliente: TestClient, sesion: Session
) -> None:
    """R3: un nombre de 101 caracteres rechaza la asignación."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {"nombre": "a" * 101})

    assert respuesta.status_code == 422
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable is None
    assert guardado.estado == "abierto"


def test_r3_acepta_nombre_de_100_caracteres_aunque_tenga_espacios_en_los_extremos(
    cliente: TestClient, sesion: Session
) -> None:
    """R3: el largo se mide tras recortar espacios, así que 100 caracteres es válido."""
    ticket = _crear_ticket_en_base(sesion)

    respuesta = _asignar(cliente, ticket.id, {"nombre": "  " + "a" * 100 + "  "})

    assert respuesta.status_code == 200
    assert _ticket_guardado(sesion, ticket.id).responsable == "a" * 100


def test_r3_el_rechazo_deja_al_responsable_actual_y_el_estado_como_estaban(
    cliente: TestClient, sesion: Session
) -> None:
    """R3: reasignar con un nombre inválido no cambia al responsable ni el estado."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")

    respuesta = _asignar(cliente, ticket.id, {"nombre": "   "})

    assert respuesta.status_code == 422
    guardado = _ticket_guardado(sesion, ticket.id)
    assert guardado.responsable == "Laura Gómez"
    assert guardado.estado == "en curso"
