"""Pruebas del bloqueo de fila al modificar un ticket (planes 002, 003, 005 y 006).

SQLite ignora `FOR UPDATE`: acá se verifica que la consulta lo pide cuando la base es PostgreSQL. El
choque real entre dos operaciones simultáneas solo se puede ver con PostgreSQL.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from app.vencidos import verificar_vencidos
from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket
from tests.apoyo_vencidos import VENCE_RESPUESTA


@pytest.fixture
def lecturas(sesion: Session) -> Iterator[list[str]]:
    """Junta las consultas de tickets que hace la sesión, como se le mandarían a PostgreSQL."""
    consultas: list[str] = []

    def anotar(estado) -> None:
        sql = str(estado.statement.compile(dialect=postgresql.dialect()))
        if estado.is_select and "FROM tickets" in sql:
            consultas.append(sql)

    event.listen(sesion, "do_orm_execute", anotar)
    yield consultas
    event.remove(sesion, "do_orm_execute", anotar)


def _la_primera_bloquea(lecturas: list[str]) -> bool:
    return "FOR UPDATE" in lecturas[0]


def test_r3_escalar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[str]
) -> None:
    """R3 (005): dos escalamientos a la vez suben dos niveles, porque el segundo espera al primero."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    assert cliente.post(f"/tickets/{ticket_id}/escalamiento").status_code == 200

    assert _la_primera_bloquea(lecturas)


def test_r4_cerrar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[str]
) -> None:
    """R4 (003): el estado que se mira para cerrar no puede cambiar antes de guardar el cierre."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    assert cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Resuelto"}).status_code == 200

    assert _la_primera_bloquea(lecturas)


def test_r7_responder_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[str]
) -> None:
    """R7 (003): una respuesta que llega durante el cierre espera, y se rechaza."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    respuesta = cliente.post(
        f"/tickets/{ticket_id}/respuestas", json={"autor": RESPONSABLE, "texto": "Lo reviso"}
    )

    assert respuesta.status_code == 201
    assert _la_primera_bloquea(lecturas)


def test_r8_asignar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[str]
) -> None:
    """R8 (003): una asignación que llega durante el cierre espera, y se rechaza."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    respuesta = cliente.put(f"/tickets/{ticket_id}/responsable", json={"nombre": "Pedro Ruiz"})

    assert respuesta.status_code == 200
    assert _la_primera_bloquea(lecturas)


def test_r6_verificar_vencidos_bloquea_los_tickets(sesion: Session, lecturas: list[str]) -> None:
    """R6 (006): la marca y el escalamiento parten del nivel y del estado que quedaron guardados."""
    verificar_vencidos(sesion, VENCE_RESPUESTA)

    assert _la_primera_bloquea(lecturas)


def test_consultar_y_listar_no_bloquean(
    cliente: TestClient, sesion: Session, lecturas: list[str]
) -> None:
    """Las lecturas no esperan a nadie: solo se bloquea para modificar."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    for ruta in (f"/tickets/{ticket_id}", "/tickets", "/tickets/vencidos"):
        assert cliente.get(ruta).status_code == 200

    assert lecturas
    assert not any("FOR UPDATE" in sql for sql in lecturas)
