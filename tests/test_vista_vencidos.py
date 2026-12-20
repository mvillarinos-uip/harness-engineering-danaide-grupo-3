"""Pruebas de ver las marcas: en el ticket y en la vista de Operaciones (MDA-6 T7 y T8: R9, R10)."""

from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.vencidos import verificar_vencidos
from tests.apoyo_vencidos import VENCE_RESOLUCION, VENCE_RESPUESTA, responder, ticket_alta

UN_MINUTO = timedelta(minutes=1)


def test_r9_la_consulta_devuelve_las_marcas_con_sla_fecha_y_niveles(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: cada marca trae su SLA, su fecha en UTC y los niveles antes y después."""
    ticket = ticket_alta(sesion, nivel=1)
    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    cuerpo = cliente.get(f"/tickets/{ticket.id}").json()

    assert cuerpo["nivel"] == 2
    [marca] = cuerpo["marcas"]
    assert marca["sla"] == "primera_respuesta"
    assert datetime.fromisoformat(marca["marcado_en"]) == VENCE_RESPUESTA + UN_MINUTO
    assert (marca["nivel_antes"], marca["nivel_despues"]) == (1, 2)


def test_r9_un_ticket_sin_vencer_devuelve_marcas_vacias(cliente: TestClient, sesion: Session) -> None:
    """R9: sin marcas, la lista viene vacía."""
    ticket = ticket_alta(sesion)

    assert cliente.get(f"/tickets/{ticket.id}").json()["marcas"] == []


def test_r10_operaciones_ve_solo_los_tickets_marcados(cliente: TestClient, sesion: Session) -> None:
    """R10: la vista de vencidos trae los tickets con alguna marca, con sus marcas y su nivel."""
    vencido = ticket_alta(sesion)
    a_tiempo = ticket_alta(sesion)
    responder(sesion, a_tiempo, VENCE_RESPUESTA - UN_MINUTO)
    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)

    respuesta = cliente.get("/tickets/vencidos")

    assert respuesta.status_code == 200
    [ticket] = respuesta.json()
    assert ticket["id"] == vencido.id
    assert ticket["nivel"] == 2
    assert [m["sla"] for m in ticket["marcas"]] == ["primera_respuesta"]


def test_r10_la_vista_muestra_cual_sla_vencio_en_cada_ticket(
    cliente: TestClient, sesion: Session
) -> None:
    """R10: un ticket con los dos SLA vencidos aparece una vez, con sus dos marcas."""
    ticket_alta(sesion)
    verificar_vencidos(sesion, VENCE_RESPUESTA + UN_MINUTO)
    verificar_vencidos(sesion, VENCE_RESOLUCION + UN_MINUTO)

    [ticket] = cliente.get("/tickets/vencidos").json()

    assert [m["sla"] for m in ticket["marcas"]] == ["primera_respuesta", "resolucion"]


def test_r10_sin_vencidos_la_vista_esta_vacia(cliente: TestClient, sesion: Session) -> None:
    ticket_alta(sesion)

    assert cliente.get("/tickets/vencidos").json() == []
