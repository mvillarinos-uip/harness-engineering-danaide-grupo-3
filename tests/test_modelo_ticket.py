"""Pruebas del modelo SQLAlchemy de la tabla tickets (T2)."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modelos import Ticket


def _ticket(**cambios) -> Ticket:
    """Construye un ticket de prueba con datos válidos, salvo lo indicado en cambios."""
    datos = {
        "id": str(uuid4()),
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "acceso",
        "prioridad": "alta",
        "descripcion": "No puedo ingresar al sistema",
        "estado": "abierto",
        "creado_en": datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
    }
    datos.update(cambios)
    return Ticket(**datos)


def test_tabla_tickets_tiene_las_columnas_del_modelo(motor) -> None:
    """Verifica que la tabla tickets exponga todas las columnas del modelo."""
    columnas = {columna["name"] for columna in inspect(motor).get_columns("tickets")}
    assert columnas == {
        "orden_creacion",
        "id",
        "nombre_cliente",
        "contacto_cliente",
        "categoria",
        "prioridad",
        "descripcion",
        "estado",
        "creado_en",
        "responsable",
        "nota_cierre",
        "cerrado_en",
        "vence_primera_respuesta",
        "vence_resolucion",
        "nivel",
    }


def test_ticket_nuevo_no_tiene_responsable(sesion: Session) -> None:
    """MDA-2 T1: un ticket recién creado no tiene responsable (columna nula)."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado is not None
    assert recuperado.responsable is None


def test_persiste_y_recupera_el_responsable_del_ticket(sesion: Session) -> None:
    """MDA-2 T1: el nombre del responsable se guarda tal cual y se puede reemplazar."""
    ticket = _ticket(responsable="Laura Gómez", estado="en curso")
    sesion.add(ticket)
    sesion.commit()

    ticket.responsable = "Pablo Ruiz"
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert recuperado is not None
    assert recuperado.responsable == "Pablo Ruiz"
    assert recuperado.estado == "en curso"


def test_persiste_y_recupera_ticket_con_sus_datos(sesion: Session) -> None:
    """Verifica que un ticket guardado se recupere con los mismos datos."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado is not None
    assert recuperado.nombre_cliente == "Ana Pérez"
    assert recuperado.contacto_cliente == "ana@ejemplo.com"
    assert recuperado.categoria == "acceso"
    assert recuperado.prioridad == "alta"
    assert recuperado.descripcion == "No puedo ingresar al sistema"
    assert recuperado.estado == "abierto"
    assert recuperado.creado_en.replace(tzinfo=timezone.utc) == datetime(
        2026, 12, 4, 12, 0, tzinfo=timezone.utc
    )


def test_orden_creacion_crece_con_cada_ticket(sesion: Session) -> None:
    """Verifica que orden_creacion asigne un número mayor a cada ticket nuevo."""
    primero = _ticket()
    segundo = _ticket()
    sesion.add_all([primero, segundo])
    sesion.commit()

    assert primero.orden_creacion is not None
    assert segundo.orden_creacion is not None
    assert segundo.orden_creacion > primero.orden_creacion


def test_id_es_unico_en_la_base(sesion: Session) -> None:
    """Verifica que dos tickets no puedan compartir el mismo identificador."""
    identificador = str(uuid4())
    sesion.add(_ticket(id=identificador))
    sesion.commit()

    sesion.add(_ticket(id=identificador))
    with pytest.raises(IntegrityError):
        sesion.commit()


def test_ticket_nuevo_no_tiene_cierre(sesion: Session) -> None:
    """MDA-3 T1: un ticket recién creado no tiene nota ni fecha de cierre (columnas nulas)."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado is not None
    assert recuperado.nota_cierre is None
    assert recuperado.cerrado_en is None


def test_ticket_guardado_sin_vencimientos_los_deja_nulos(sesion: Session) -> None:
    """MDA-4 T1: un ticket guardado sin vencimientos (anterior a la fase) los tiene nulos."""
    ticket = _ticket()
    sesion.add(ticket)
    sesion.commit()
    sesion.expire_all()

    recuperado = sesion.scalar(select(Ticket).where(Ticket.id == ticket.id))

    assert recuperado.vence_primera_respuesta is None
    assert recuperado.vence_resolucion is None
