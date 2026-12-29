"""Pruebas del modelo SQLAlchemy de la tabla respuestas y su relación con tickets (MDA-2 T1)."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.modelos import Respuesta, Ticket


def _ticket(**cambios) -> Ticket:
    """Construye un ticket en curso de prueba, salvo lo indicado en cambios."""
    datos = {
        "id": str(uuid4()),
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "acceso",
        "prioridad": "alta",
        "descripcion": "No puedo ingresar al sistema",
        "estado": "en curso",
        "creado_en": datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
        "responsable": "Laura Gómez",
    }
    datos.update(cambios)
    return Ticket(**datos)


def _respuesta(ticket: Ticket, **cambios) -> Respuesta:
    """Construye una respuesta de prueba para el ticket, salvo lo indicado en cambios."""
    datos = {
        "ticket_id": ticket.id,
        "autor": "Laura Gómez",
        "texto": "Reinicié su usuario, pruebe de nuevo",
        "creado_en": datetime(2026, 12, 4, 12, 30, tzinfo=timezone.utc),
    }
    datos.update(cambios)
    return Respuesta(**datos)


def test_tabla_respuestas_tiene_las_columnas_del_modelo(motor) -> None:
    """Verifica que la tabla respuestas exponga todas las columnas del modelo."""
    columnas = {columna["name"] for columna in inspect(motor).get_columns("respuestas")}
    assert columnas == {"orden", "ticket_id", "autor", "texto", "creado_en"}


def test_respuestas_apunta_al_identificador_del_ticket(motor) -> None:
    """Verifica que ticket_id sea una clave foránea hacia tickets.id."""
    claves = inspect(motor).get_foreign_keys("respuestas")

    assert len(claves) == 1
    assert claves[0]["constrained_columns"] == ["ticket_id"]
    assert claves[0]["referred_table"] == "tickets"
    assert claves[0]["referred_columns"] == ["id"]


def test_persiste_y_recupera_respuesta_con_sus_datos(sesion: Session) -> None:
    """Verifica que una respuesta guardada se recupere con los mismos datos."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.add(_respuesta(ticket))
    sesion.commit()
    sesion.expire_all()

    recuperada = sesion.scalar(select(Respuesta).where(Respuesta.ticket_id == ticket.id))

    assert recuperada is not None
    assert recuperada.autor == "Laura Gómez"
    assert recuperada.texto == "Reinicié su usuario, pruebe de nuevo"
    assert recuperada.creado_en.replace(tzinfo=timezone.utc) == datetime(
        2026, 12, 4, 12, 30, tzinfo=timezone.utc
    )


def test_orden_de_la_respuesta_crece_con_cada_respuesta(sesion: Session) -> None:
    """Verifica que orden asigne un número mayor a cada respuesta nueva."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    primera = _respuesta(ticket)
    segunda = _respuesta(ticket)
    sesion.add_all([primera, segunda])
    sesion.commit()

    assert primera.orden is not None
    assert segunda.orden is not None
    assert segunda.orden > primera.orden


def test_ticket_sin_respuestas_tiene_lista_vacia(sesion: Session) -> None:
    """Verifica que un ticket sin respuestas devuelva una lista vacía."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado is not None
    assert recuperado.respuestas == []


def test_respuestas_del_ticket_van_de_la_mas_antigua_a_la_mas_reciente(
    sesion: Session,
) -> None:
    """Verifica el orden por fecha y, en empate, por orden de registro."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    mas_reciente = _respuesta(
        ticket, texto="tercera", creado_en=datetime(2026, 12, 4, 12, 5, tzinfo=timezone.utc)
    )
    empate_a = _respuesta(
        ticket, texto="primera", creado_en=datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    )
    empate_b = _respuesta(
        ticket, texto="segunda", creado_en=datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    )
    # Se guardan en un orden distinto del esperado: la más reciente primero.
    for respuesta in (mas_reciente, empate_a, empate_b):
        sesion.add(respuesta)
        sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado is not None
    assert [r.texto for r in recuperado.respuestas] == ["primera", "segunda", "tercera"]


def test_la_relacion_desempata_las_respuestas_por_orden_de_registro() -> None:
    """R9: las respuestas se ordenan por fecha y, en empate, por orden de registro.

    SQLite devuelve los empates por rowid aunque falte el desempate, y PostgreSQL no: por eso el
    orden de la relación se verifica de forma estructural y no solo con datos.
    """
    columnas = [columna.name for columna in Ticket.respuestas.property.order_by]

    assert columnas == ["creado_en", "orden"]
