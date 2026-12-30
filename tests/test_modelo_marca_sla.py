"""Pruebas del modelo de marcas de SLA vencido (MDA-6 T1)."""

from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modelos import MarcaSla
from tests.apoyo_cierre import crear_ticket

AHORA = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def test_tabla_marcas_sla_tiene_sus_columnas(motor) -> None:
    columnas = {c["name"] for c in inspect(motor).get_columns("marcas_sla")}
    assert columnas == {"orden", "ticket_id", "sla", "marcado_en", "nivel_antes", "nivel_despues"}


def test_un_ticket_no_puede_tener_dos_marcas_del_mismo_sla(sesion: Session) -> None:
    """La base impide marcar dos veces el mismo SLA de un ticket."""
    ticket = crear_ticket(sesion)
    for _ in range(2):
        sesion.add(MarcaSla(ticket_id=ticket.id, sla="primera_respuesta", marcado_en=AHORA, nivel_antes=1, nivel_despues=2))
    with pytest.raises(IntegrityError):
        sesion.commit()


def test_un_ticket_puede_tener_una_marca_por_cada_sla(sesion: Session) -> None:
    ticket = crear_ticket(sesion)
    sesion.add(MarcaSla(ticket_id=ticket.id, sla="primera_respuesta", marcado_en=AHORA, nivel_antes=1, nivel_despues=2))
    sesion.add(MarcaSla(ticket_id=ticket.id, sla="resolucion", marcado_en=AHORA, nivel_antes=2, nivel_despues=3))
    sesion.commit()
    sesion.expire_all()

    assert [m.sla for m in ticket.marcas] == ["primera_respuesta", "resolucion"]
