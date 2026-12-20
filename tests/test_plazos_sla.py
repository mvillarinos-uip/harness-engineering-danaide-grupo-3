"""Pruebas de la tabla de plazos de SLA por prioridad (MDA-4 T1)."""

from datetime import timedelta

from app.sla import PLAZOS_SLA


def test_plazos_por_prioridad_en_horas_corridas() -> None:
    """Los plazos son los del spec 004: alta 1/8, media 4/24, baja 8/72 horas."""
    assert PLAZOS_SLA == {
        "alta": (timedelta(hours=1), timedelta(hours=8)),
        "media": (timedelta(hours=4), timedelta(hours=24)),
        "baja": (timedelta(hours=8), timedelta(hours=72)),
    }
