"""Pruebas de responder un ticket con POST /tickets/{ticket_id}/respuestas (MDA-2 T3: R4, R8)."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket

CREADO_EN = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)


def _crear_ticket_en_curso(sesion: Session, *, responsable: str = "Laura Gómez") -> Ticket:
    """Guarda en la base un ticket en curso con ese responsable y lo devuelve."""
    ticket = Ticket(
        id=str(uuid.uuid4()),
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="incidente",
        prioridad="media",
        descripcion="La impresora de planta 2 no responde",
        estado="en curso",
        creado_en=CREADO_EN,
        responsable=responsable,
    )
    sesion.add(ticket)
    sesion.commit()
    return ticket


def _responder(cliente: TestClient, ticket_id: str, cuerpo: dict):
    """Pide registrar una respuesta con el cuerpo indicado."""
    return cliente.post(f"/tickets/{ticket_id}/respuestas", json=cuerpo)


def _respuestas_guardadas(sesion: Session, ticket_id: str) -> list[Respuesta]:
    """Lee de la base las respuestas confirmadas del ticket, de la primera a la última registrada."""
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    return list(
        sesion.scalars(
            select(Respuesta).where(Respuesta.ticket_id == ticket_id).order_by(Respuesta.orden)
        )
    )


def test_r4_el_responsable_registra_una_respuesta_con_texto_autor_y_fecha_en_utc(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: la respuesta del responsable se registra y se devuelve con su fecha en UTC."""
    ticket = _crear_ticket_en_curso(sesion)
    antes = datetime.now(timezone.utc)

    respuesta = _responder(
        cliente, ticket.id, {"autor": "Laura Gómez", "texto": "Reinicié su usuario"}
    )

    despues = datetime.now(timezone.utc)
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"autor", "texto", "creado_en"}
    assert cuerpo["autor"] == "Laura Gómez"
    assert cuerpo["texto"] == "Reinicié su usuario"
    creado_en = datetime.fromisoformat(cuerpo["creado_en"])
    assert creado_en.utcoffset() == timedelta(0)
    assert antes <= creado_en <= despues
    guardadas = _respuestas_guardadas(sesion, ticket.id)
    assert len(guardadas) == 1
    assert guardadas[0].autor == "Laura Gómez"
    assert guardadas[0].texto == "Reinicié su usuario"
    assert guardadas[0].creado_en.replace(tzinfo=timezone.utc) == creado_en


def test_r4_recorta_los_espacios_del_texto_y_del_autor(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: el texto y el autor se registran sin los espacios de los extremos."""
    ticket = _crear_ticket_en_curso(sesion)

    respuesta = _responder(
        cliente, ticket.id, {"autor": "  Laura Gómez ", "texto": "   Ya lo revisamos  "}
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["autor"] == "Laura Gómez"
    assert respuesta.json()["texto"] == "Ya lo revisamos"
    guardada = _respuestas_guardadas(sesion, ticket.id)[0]
    assert guardada.autor == "Laura Gómez"
    assert guardada.texto == "Ya lo revisamos"


def test_r4_reconoce_al_responsable_sin_distinguir_mayusculas_ni_espacios(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: el autor se compara con el responsable sin distinguir mayúsculas y minúsculas."""
    ticket = _crear_ticket_en_curso(sesion, responsable="Laura Gómez")

    respuesta = _responder(cliente, ticket.id, {"autor": "  LAURA gómez ", "texto": "Listo"})

    assert respuesta.status_code == 201
    # El autor se guarda como lo escribió (recortado); no se reemplaza por el nombre del responsable.
    assert respuesta.json()["autor"] == "LAURA gómez"
    assert [r.autor for r in _respuestas_guardadas(sesion, ticket.id)] == ["LAURA gómez"]


def test_r4_un_ticket_puede_tener_varias_respuestas(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: cada respuesta se suma a las anteriores y conserva su texto."""
    ticket = _crear_ticket_en_curso(sesion)

    for texto in ("primera", "segunda", "tercera"):
        assert _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": texto}).status_code == 201

    assert [r.texto for r in _respuestas_guardadas(sesion, ticket.id)] == [
        "primera",
        "segunda",
        "tercera",
    ]


def test_r4_la_respuesta_queda_en_el_ticket_indicado(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: la respuesta se guarda en el ticket de la ruta y no en otro."""
    uno = _crear_ticket_en_curso(sesion, responsable="Laura Gómez")
    otro = _crear_ticket_en_curso(sesion, responsable="Pablo Ruiz")

    assert _responder(cliente, uno.id, {"autor": "Laura Gómez", "texto": "Para el uno"}).status_code == 201

    assert [r.texto for r in _respuestas_guardadas(sesion, uno.id)] == ["Para el uno"]
    assert _respuestas_guardadas(sesion, otro.id) == []


def test_r4_ignora_los_campos_que_asigna_el_sistema(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: una fecha, un orden o un ticket enviados en el cuerpo no cambian lo registrado."""
    ticket = _crear_ticket_en_curso(sesion)
    otro = _crear_ticket_en_curso(sesion, responsable="Pablo Ruiz")
    antes = datetime.now(timezone.utc)

    respuesta = _responder(
        cliente,
        ticket.id,
        {
            "autor": "Laura Gómez",
            "texto": "Listo",
            "creado_en": "2020-01-01T00:00:00Z",
            "orden": 999,
            "ticket_id": otro.id,
        },
    )

    assert respuesta.status_code == 201
    assert datetime.fromisoformat(respuesta.json()["creado_en"]) >= antes
    guardadas = _respuestas_guardadas(sesion, ticket.id)
    assert len(guardadas) == 1
    assert guardadas[0].orden != 999
    assert _respuestas_guardadas(sesion, otro.id) == []


def test_r8_responder_deja_sin_cambios_el_estado_y_el_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R8: registrar respuestas no cambia el estado ni el responsable del ticket."""
    ticket = _crear_ticket_en_curso(sesion, responsable="Laura Gómez")

    for texto in ("primera", "segunda"):
        assert _responder(cliente, ticket.id, {"autor": "Laura Gómez", "texto": texto}).status_code == 201

    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    guardado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert guardado is not None
    assert guardado.estado == "en curso"
    assert guardado.responsable == "Laura Gómez"


def test_r8_responder_con_otras_mayusculas_no_pisa_el_nombre_del_responsable(
    cliente: TestClient, sesion: Session
) -> None:
    """R8: el autor escrito con otras mayúsculas no cambia al responsable guardado."""
    ticket = _crear_ticket_en_curso(sesion, responsable="Laura Gómez")

    respuesta = _responder(cliente, ticket.id, {"autor": "  LAURA gómez ", "texto": "Listo"})

    assert respuesta.status_code == 201
    sesion.rollback()  # descarta lo que la ruta no confirmó con commit
    guardado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert guardado is not None
    assert guardado.responsable == "Laura Gómez"
    assert guardado.estado == "en curso"
