"""Pruebas del bloqueo de fila al modificar un ticket (D11 del plan 006).

SQLite ignora `FOR UPDATE`: acá se verifica que la consulta lo pide cuando la base es PostgreSQL. El
choque real entre dos operaciones simultáneas solo se puede ver con PostgreSQL. El rechazo de cada
criterio lo cubren los otros tests de su fila en la tabla de trazabilidad.
"""

import time
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from app.vencidos import verificar_vencidos
from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket
from tests.apoyo_vencidos import VENCE_RESOLUCION, VENCE_RESPUESTA, responder, ticket_alta

UN_MINUTO = timedelta(minutes=1)


class Lectura:
    """Una consulta de tickets: la sentencia, su SQL para PostgreSQL y cuándo se pidió."""

    def __init__(self, sentencia) -> None:
        self.sentencia = sentencia
        self.sql = str(sentencia.compile(dialect=postgresql.dialect()))
        self.pedida_en = datetime.now(timezone.utc)

    @property
    def bloquea(self) -> bool:
        return "FOR UPDATE" in self.sql


@pytest.fixture
def lecturas(sesion: Session) -> Iterator[list[Lectura]]:
    """Junta las consultas de tickets que hace la sesión. Cada una tarda un poco, como si esperara."""
    consultas: list[Lectura] = []

    def anotar(estado) -> None:
        lectura = Lectura(estado.statement)
        if estado.is_select and "FROM tickets" in lectura.sql:
            consultas.append(lectura)
            time.sleep(0.03)

    event.listen(sesion, "do_orm_execute", anotar)
    yield consultas
    event.remove(sesion, "do_orm_execute", anotar)


def test_r3_escalar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R3 (005): escalar lee el nivel con el ticket bloqueado, así ningún escalamiento pisa a otro."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    assert cliente.post(f"/tickets/{ticket_id}/escalamiento").status_code == 200

    assert lecturas[0].bloquea


def test_r4_cerrar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R4 (003): cerrar mira el estado con el ticket bloqueado."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    assert cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Resuelto"}).status_code == 200

    assert lecturas[0].bloquea


def test_r7_responder_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R7 (003): responder mira si está cerrado con el ticket bloqueado."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    respuesta = cliente.post(
        f"/tickets/{ticket_id}/respuestas", json={"autor": RESPONSABLE, "texto": "Lo reviso"}
    )

    assert respuesta.status_code == 201
    assert lecturas[0].bloquea


def test_r8_asignar_bloquea_el_ticket(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R8 (003): asignar mira si está cerrado con el ticket bloqueado."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    respuesta = cliente.put(f"/tickets/{ticket_id}/responsable", json={"nombre": "Pedro Ruiz"})

    assert respuesta.status_code == 200
    assert lecturas[0].bloquea


def test_r6_verificar_vencidos_bloquea_los_tickets(
    sesion: Session, lecturas: list[Lectura]
) -> None:
    """R6 (006): la pasada lee el nivel y el estado con los tickets bloqueados, siempre en el mismo orden."""
    verificar_vencidos(sesion, VENCE_RESPUESTA)

    assert lecturas[0].bloquea
    assert "ORDER BY tickets.orden_creacion" in lecturas[0].sql


def test_r6_la_pasada_solo_bloquea_los_tickets_que_va_a_marcar(
    sesion: Session, lecturas: list[Lectura]
) -> None:
    """R6 (006): los tickets sin nada para marcar quedan libres mientras corre la pasada."""
    ahora = VENCE_RESPUESTA + UN_MINUTO
    marcado = ticket_alta(sesion)
    verificar_vencidos(sesion, ahora)
    vencido = ticket_alta(sesion)
    respondido = ticket_alta(sesion)
    responder(sesion, respondido, VENCE_RESPUESTA - UN_MINUTO)
    respondido_tarde = ticket_alta(sesion)
    responder(sesion, respondido_tarde, ahora)

    def bloqueados(cuando: datetime) -> list[str]:
        lecturas.clear()
        verificar_vencidos(sesion, cuando)
        consulta = lecturas[0].sentencia
        sesion.expire_all()
        return [t.id for t in sesion.scalars(consulta)]

    # Antes de vencer no hay nada para bloquear.
    assert bloqueados(VENCE_RESPUESTA - UN_MINUTO) == []

    lecturas.clear()
    verificar_vencidos(sesion, ahora)
    assert {m.sla for t in (vencido, respondido_tarde) for m in t.marcas} == {"primera_respuesta"}
    assert respondido.marcas == []

    # Con las marcas ya puestas, la misma consulta no trae ninguno de los cuatro.
    assert bloqueados(ahora) == []
    # Al vencer la resolución vuelven a entrar, y salen cuando quedan marcados.
    assert verificar_vencidos(sesion, VENCE_RESOLUCION) == 4
    assert bloqueados(VENCE_RESOLUCION) == []
    assert {m.sla for m in marcado.marcas} == {"primera_respuesta", "resolucion"}


def test_r3_la_fecha_de_la_respuesta_es_la_del_pedido(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R3 (006): si el ticket está bloqueado, la espera no convierte en tardía una respuesta a tiempo."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    respuesta = cliente.post(
        f"/tickets/{ticket_id}/respuestas", json={"autor": RESPONSABLE, "texto": "Lo reviso"}
    )

    assert datetime.fromisoformat(respuesta.json()["creado_en"]) <= lecturas[0].pedida_en


def test_r4_la_fecha_de_cierre_es_la_del_pedido(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """R4 (006): tampoco convierte en tardío un cierre a tiempo."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    cierre = cerrar(cliente, ticket_id, {"autor": RESPONSABLE, "nota": "Resuelto"})

    assert datetime.fromisoformat(cierre.json()["cerrado_en"]) <= lecturas[0].pedida_en


def test_consultar_y_listar_no_bloquean(
    cliente: TestClient, sesion: Session, lecturas: list[Lectura]
) -> None:
    """Las lecturas no esperan a nadie: solo se bloquea para modificar."""
    ticket_id = crear_ticket(sesion).id
    lecturas.clear()

    for ruta in (f"/tickets/{ticket_id}", "/tickets", "/tickets/vencidos"):
        assert cliente.get(ruta).status_code == 200

    assert lecturas
    assert not any(lectura.bloquea for lectura in lecturas)
