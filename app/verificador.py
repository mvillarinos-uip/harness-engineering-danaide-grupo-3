"""Proceso que verifica los SLA vencidos cada minuto (spec 006, R5).

Uso: python -m app.verificador. En Docker Compose corre como el servicio `verificador`.
"""

import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.vencidos import verificar_vencidos

INTERVALO_SEGUNDOS = 60
registro = logging.getLogger("verificador")


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def correr(
    fabrica_sesion: Callable[[], Session],
    *,
    pasadas: int | None = None,
    reloj: Callable[[], datetime] = _ahora,
    dormir: Callable[[float], None] = time.sleep,
) -> None:
    """Verifica, espera un minuto y repite. Sin `pasadas`, no termina nunca.

    Una pasada que falla se registra y no frena el proceso: la siguiente vuelve a intentar.
    """
    hechas = 0
    while pasadas is None or hechas < pasadas:
        try:
            with fabrica_sesion() as sesion:
                nuevas = verificar_vencidos(sesion, reloj())
            if nuevas:
                registro.info("SLA vencidos marcados: %s", nuevas)
        except Exception:  # noqa: BLE001 - el proceso sigue aunque falle una pasada
            registro.exception("Falló la verificación de vencidos; se reintenta en un minuto")
        hechas += 1
        dormir(INTERVALO_SEGUNDOS)


def main() -> None:
    from app.database import Base
    from app.dependencias import SesionLocal, motor

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    Base.metadata.create_all(motor)
    correr(SesionLocal)


if __name__ == "__main__":
    main()
