"""Pruebas del proceso que verifica los vencidos cada minuto (MDA-6 T9: R5)."""

from datetime import timedelta
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from app.verificador import INTERVALO_SEGUNDOS, correr
from tests.apoyo_vencidos import VENCE_RESPUESTA, slas_marcados, ticket_alta


def test_r5_el_intervalo_es_de_un_minuto() -> None:
    """R5: el proceso verifica cada 60 segundos, así marca dentro del minuto siguiente al vencimiento."""
    assert INTERVALO_SEGUNDOS == 60


def test_r5_el_proceso_marca_solo_sin_que_nadie_lo_pida(motor, sesion: Session) -> None:
    """R5: corriendo el proceso, el ticket vencido se marca sin llamar a la API."""
    ticket = ticket_alta(sesion)
    horas = iter([VENCE_RESPUESTA - timedelta(seconds=30), VENCE_RESPUESTA + timedelta(seconds=30)])
    esperas: list[int] = []

    correr(sessionmaker(bind=motor), pasadas=2, reloj=lambda: next(horas), dormir=esperas.append)

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]
    assert esperas == [60, 60]


def test_r5_una_pasada_que_falla_no_frena_el_proceso(motor, sesion: Session) -> None:
    """R5: si una verificación falla (por ejemplo, la base no responde), la siguiente se hace igual."""
    ticket = ticket_alta(sesion)
    fabrica = sessionmaker(bind=motor)
    llamadas = {"n": 0}

    def fabrica_que_falla_una_vez():
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise ConnectionError("base caída")
        return fabrica()

    correr(
        fabrica_que_falla_una_vez,
        pasadas=2,
        reloj=lambda: VENCE_RESPUESTA + timedelta(seconds=30),
        dormir=lambda _: None,
    )

    assert slas_marcados(sesion, ticket) == ["primera_respuesta"]


def test_r5_compose_levanta_el_verificador_sin_puertos() -> None:
    """R5: Docker Compose corre el verificador como servicio, con la misma base que la API."""
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")
    servicio = compose.split("verificador:")[1].split("\nvolumes:")[0]

    assert "python -m app.verificador" in servicio or '"app.verificador"' in servicio
    assert "DATABASE_URL" in servicio
    assert "ports:" not in servicio
