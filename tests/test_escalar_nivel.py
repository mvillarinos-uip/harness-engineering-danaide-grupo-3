"""Pruebas de escalar de nivel (MDA-5: R1 a R9)."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket, releer

CUERPO = {
    "nombre_cliente": "Ana Pérez",
    "contacto_cliente": "ana@ejemplo.com",
    "categoria": "incidente",
    "prioridad": "media",
    "descripcion": "La impresora no responde",
}


def _escalar(cliente: TestClient, ticket_id: str):
    return cliente.post(f"/tickets/{ticket_id}/escalamiento")


def test_r1_un_ticket_nuevo_nace_en_nivel_1(cliente: TestClient) -> None:
    """R1: al crear un ticket queda en nivel 1."""
    respuesta = cliente.post("/tickets", json=CUERPO)

    assert respuesta.json()["nivel"] == 1


def test_r1_ignora_el_nivel_enviado_al_crear(cliente: TestClient) -> None:
    """R1: el nivel lo fija el sistema; lo que llegue en el cuerpo se ignora."""
    respuesta = cliente.post("/tickets", json={**CUERPO, "nivel": 3})

    assert respuesta.json()["nivel"] == 1


def test_r2_la_consulta_y_el_listado_devuelven_el_nivel(cliente: TestClient) -> None:
    """R2: consultar (y listar) devuelve el nivel del ticket."""
    creado = cliente.post("/tickets", json=CUERPO).json()

    assert cliente.get(f"/tickets/{creado['id']}").json()["nivel"] == 1
    assert cliente.get("/tickets").json()[0]["nivel"] == 1


def _ticket_en_nivel(sesion: Session, nivel: int, **datos):
    ticket = crear_ticket(sesion, **datos)
    ticket.nivel = nivel
    sesion.commit()
    return ticket


@pytest.mark.parametrize(("desde", "hasta"), [(1, 2), (2, 3)])
@pytest.mark.parametrize("estado", ["abierto", "en curso"])
def test_r3_escalar_sube_un_nivel(
    cliente: TestClient, sesion: Session, desde: int, hasta: int, estado: str
) -> None:
    """R3: un ticket abierto o en curso en nivel 1 o 2 sube un nivel."""
    responsable = None if estado == "abierto" else RESPONSABLE
    ticket = _ticket_en_nivel(sesion, desde, estado=estado, responsable=responsable)

    respuesta = _escalar(cliente, ticket.id)

    assert respuesta.status_code == 200
    assert respuesta.json()["nivel"] == hasta
    assert releer(sesion, ticket.id).nivel == hasta


def test_r4_escalar_no_cambia_otros_datos(cliente: TestClient, sesion: Session) -> None:
    """R4: escalar solo cambia el nivel: estado, responsable, respuestas y fechas quedan igual."""
    ticket = crear_ticket(sesion, respuestas=("Lo reviso",))
    antes = cliente.get(f"/tickets/{ticket.id}").json()

    despues = _escalar(cliente, ticket.id).json()

    assert despues.pop("nivel") == 2
    antes.pop("nivel")
    assert despues == antes


def test_r5_rechaza_escalar_un_ticket_en_nivel_3(cliente: TestClient, sesion: Session) -> None:
    """R5: en nivel 3 no se escala y el ticket queda igual."""
    ticket = _ticket_en_nivel(sesion, 3)

    respuesta = _escalar(cliente, ticket.id)

    assert respuesta.status_code == 409
    assert releer(sesion, ticket.id).nivel == 3


def test_r6_rechaza_escalar_un_ticket_cerrado(cliente: TestClient, sesion: Session) -> None:
    """R6: un ticket cerrado no se escala."""
    ticket = crear_ticket(sesion)
    cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Resuelto"})

    respuesta = _escalar(cliente, ticket.id)

    assert respuesta.status_code == 409
    assert releer(sesion, ticket.id).nivel == 1


@pytest.mark.parametrize("ticket_id", [str(uuid.uuid4()), "no-es-un-uuid"])
def test_r7_escalar_un_ticket_inexistente_informa_que_no_existe(
    cliente: TestClient, ticket_id: str
) -> None:
    """R7: un identificador sin ticket responde 404."""
    respuesta = _escalar(cliente, ticket_id)

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Ticket no encontrado"


def test_r8_cada_rechazo_informa_su_motivo(cliente: TestClient, sesion: Session) -> None:
    """R8: el rechazo por nivel 3 y el rechazo por cerrado informan motivos distintos."""
    en_nivel_3 = _ticket_en_nivel(sesion, 3)
    cerrado = crear_ticket(sesion)
    cerrar(cliente, cerrado.id, {"autor": RESPONSABLE, "nota": "Resuelto"})

    motivo_nivel = _escalar(cliente, en_nivel_3.id).json()["detail"]
    motivo_cerrado = _escalar(cliente, cerrado.id).json()["detail"]

    assert "nivel 3" in motivo_nivel
    assert "cerrado" in motivo_cerrado


def test_r9_asignar_reasignar_responder_y_cerrar_no_cambian_el_nivel(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: el nivel no cambia solo."""
    ticket = _ticket_en_nivel(sesion, 2, estado="abierto", responsable=None)
    base = f"/tickets/{ticket.id}"

    pasos = [
        cliente.put(f"{base}/responsable", json={"nombre": "Pedro Ruiz"}),
        cliente.put(f"{base}/responsable", json={"nombre": RESPONSABLE}),
        cliente.post(f"{base}/respuestas", json={"autor": RESPONSABLE, "texto": "Lo reviso"}),
        cerrar(cliente, ticket.id, {"autor": RESPONSABLE, "nota": "Resuelto"}),
    ]

    for paso in pasos:
        assert paso.status_code in (200, 201)
        assert cliente.get(base).json()["nivel"] == 2
