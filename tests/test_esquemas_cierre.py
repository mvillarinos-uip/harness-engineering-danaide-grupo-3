"""Pruebas del esquema Pydantic del cierre de un ticket (MDA-3 T1)."""

import pytest
from pydantic import ValidationError

from app.esquemas import CierreCrear


def test_cierre_recorta_espacios_de_autor_y_nota() -> None:
    """El autor y la nota llegan recortados de espacios en los extremos."""
    cierre = CierreCrear(autor="  Laura Gómez ", nota="  Se cambió el tóner  ")

    assert cierre.autor == "Laura Gómez"
    assert cierre.nota == "Se cambió el tóner"


@pytest.mark.parametrize("nota", ["", "   ", "x" * 1001])
def test_cierre_rechaza_nota_vacia_o_larga(nota: str) -> None:
    """La nota tiene que tener de 1 a 1000 caracteres tras recortar."""
    with pytest.raises(ValidationError):
        CierreCrear(autor="Laura Gómez", nota=nota)


def test_cierre_acepta_nota_de_1000_caracteres() -> None:
    """1000 caracteres es el máximo permitido."""
    assert len(CierreCrear(autor="Laura Gómez", nota="x" * 1000).nota) == 1000
