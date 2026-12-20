"""Regla de escalar de nivel (spec 005). La usan el escalamiento manual (MDA-5) y el automático (MDA-6)."""

from app.modelos import Ticket

NIVEL_MAXIMO = 3


class EscalamientoRechazado(Exception):
    """El ticket no se puede escalar; el mensaje dice por qué."""


def escalar(ticket: Ticket) -> None:
    """Sube el ticket un nivel. No confirma la sesión: eso lo hace quien llama.

    Lanza EscalamientoRechazado si el ticket está cerrado o ya está en el nivel máximo.
    """
    if ticket.estado == "cerrado":
        raise EscalamientoRechazado("El ticket está cerrado: no se puede escalar")
    if ticket.nivel >= NIVEL_MAXIMO:
        raise EscalamientoRechazado(f"El ticket ya está en nivel {NIVEL_MAXIMO}, el más alto")
    ticket.nivel += 1
