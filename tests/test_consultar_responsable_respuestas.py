"""Pruebas de la consulta de un ticket con su responsable y sus respuestas (MDA-2 T5: R9)."""

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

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


def _guardar_respuesta(sesion: Session, ticket: Ticket, texto: str, hora: int, minuto: int) -> None:
    """Guarda una respuesta del responsable con una fecha fija el 4/12/2026 (UTC)."""
    sesion.add(
        Respuesta(
            ticket_id=ticket.id,
            autor=ticket.responsable or "Laura Gómez",
            texto=texto,
            creado_en=datetime(2026, 12, 4, hora, minuto, tzinfo=timezone.utc),
        )
    )
    sesion.commit()


def test_r9_ticket_sin_responsable_ni_respuestas_los_devuelve_vacios(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: la ausencia de responsable es null y la de respuestas, una lista vacía."""
    ticket = _crear_ticket_en_base(sesion)

    cuerpo = cliente.get(f"/tickets/{ticket.id}").json()

    assert cuerpo["responsable"] is None
    assert cuerpo["respuestas"] == []


def test_r9_ticket_asignado_devuelve_a_su_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: la consulta de un ticket asignado muestra a su responsable."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")

    cuerpo = cliente.get(f"/tickets/{ticket.id}").json()

    assert cuerpo["responsable"] == "Laura Gómez"
    assert cuerpo["estado"] == "en curso"


def test_r9_devuelve_las_respuestas_de_la_mas_antigua_a_la_mas_reciente(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: las respuestas salen por fecha y hora ascendente, sin importar cuándo se guardaron."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")
    _guardar_respuesta(sesion, ticket, "tercera", 12, 5)
    _guardar_respuesta(sesion, ticket, "primera", 12, 0)
    _guardar_respuesta(sesion, ticket, "segunda", 12, 1)

    respuestas = cliente.get(f"/tickets/{ticket.id}").json()["respuestas"]

    assert [r["texto"] for r in respuestas] == ["primera", "segunda", "tercera"]


def test_r9_respuestas_con_la_misma_fecha_salen_en_el_orden_en_que_se_registraron(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: en caso de empate en fecha y hora, gana el orden de registro."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")
    for texto in ("registrada primero", "registrada segundo", "registrada tercero"):
        _guardar_respuesta(sesion, ticket, texto, 12, 0)

    respuestas = cliente.get(f"/tickets/{ticket.id}").json()["respuestas"]

    assert [r["texto"] for r in respuestas] == [
        "registrada primero",
        "registrada segundo",
        "registrada tercero",
    ]


def test_r9_cada_respuesta_trae_autor_texto_y_fecha_en_utc_sin_datos_internos(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: cada respuesta expone autor, texto y fecha, y no su orden ni su ticket."""
    ticket = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")
    _guardar_respuesta(sesion, ticket, "Ya lo revisamos", 12, 30)

    respuestas = cliente.get(f"/tickets/{ticket.id}").json()["respuestas"]

    assert respuestas == [
        {"autor": "Laura Gómez", "texto": "Ya lo revisamos", "creado_en": "2026-12-04T12:30:00Z"}
    ]


def test_r9_las_respuestas_de_un_ticket_no_aparecen_en_otro(
    cliente: TestClient, sesion: Session
) -> None:
    """R9: cada ticket muestra solo sus propias respuestas."""
    uno = _crear_ticket_en_base(sesion, estado="en curso", responsable="Laura Gómez")
    otro = _crear_ticket_en_base(sesion, estado="en curso", responsable="Pablo Ruiz")
    _guardar_respuesta(sesion, uno, "del uno", 12, 0)

    assert [r["texto"] for r in cliente.get(f"/tickets/{uno.id}").json()["respuestas"]] == ["del uno"]
    assert cliente.get(f"/tickets/{otro.id}").json()["respuestas"] == []


def test_r9_el_circuito_completo_se_ve_al_consultar_el_ticket(cliente: TestClient) -> None:
    """R9: crear, asignar y responder por la API se refleja en la consulta del ticket."""
    creado = cliente.post(
        "/tickets",
        json={
            "nombre_cliente": "Ana Pérez",
            "contacto_cliente": "ana@ejemplo.com",
            "categoria": "acceso",
            "prioridad": "alta",
            "descripcion": "No puedo ingresar al sistema",
        },
    )
    ticket_id = creado.json()["id"]

    asignado = cliente.put(f"/tickets/{ticket_id}/responsable", json={"nombre": "Laura Gómez"})
    respondido = cliente.post(
        f"/tickets/{ticket_id}/respuestas", json={"autor": "Laura Gómez", "texto": "Listo"}
    )
    consultado = cliente.get(f"/tickets/{ticket_id}").json()

    assert asignado.status_code == 200
    assert asignado.json()["responsable"] == "Laura Gómez"
    assert asignado.json()["respuestas"] == []
    assert respondido.status_code == 201
    assert consultado["responsable"] == "Laura Gómez"
    assert consultado["estado"] == "en curso"
    assert [r["texto"] for r in consultado["respuestas"]] == ["Listo"]
