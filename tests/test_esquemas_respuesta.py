"""Pruebas de los esquemas Pydantic de responsable y respuesta (MDA-2 T1)."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.esquemas import RespuestaCrear, RespuestaLeer, ResponsableAsignar
from app.modelos import Respuesta


def test_responsable_recorta_espacios_del_nombre() -> None:
    """Verifica que el nombre del responsable se recorte de espacios en los extremos."""
    esquema = ResponsableAsignar(nombre="  Laura Gómez  ")

    assert esquema.nombre == "Laura Gómez"


def test_responsable_ignora_los_campos_que_no_son_del_esquema() -> None:
    """Verifica que un estado enviado por quien llama no forme parte de la asignación."""
    esquema = ResponsableAsignar(nombre="Laura Gómez", estado="cerrado")

    assert esquema.model_dump() == {"nombre": "Laura Gómez"}


@pytest.mark.parametrize("nombre", ["", "   ", "\t\n"])
def test_responsable_rechaza_nombre_vacio_o_solo_espacios(nombre: str) -> None:
    """Verifica que un nombre vacío o de solo espacios no sea válido."""
    with pytest.raises(ValidationError):
        ResponsableAsignar(nombre=nombre)


def test_responsable_rechaza_nombre_faltante() -> None:
    """Verifica que el nombre sea obligatorio."""
    with pytest.raises(ValidationError):
        ResponsableAsignar()


def test_responsable_acepta_100_caracteres_y_rechaza_101() -> None:
    """Verifica el largo máximo de 100 caracteres, sin contar los espacios de los extremos."""
    assert ResponsableAsignar(nombre="a" * 100).nombre == "a" * 100
    assert ResponsableAsignar(nombre="  " + "a" * 100 + "  ").nombre == "a" * 100
    with pytest.raises(ValidationError):
        ResponsableAsignar(nombre="a" * 101)


def test_respuesta_crear_recorta_espacios_de_autor_y_texto() -> None:
    """Verifica que autor y texto se recorten de espacios en los extremos."""
    esquema = RespuestaCrear(autor="  Laura Gómez ", texto="  Ya lo revisamos  ")

    assert esquema.autor == "Laura Gómez"
    assert esquema.texto == "Ya lo revisamos"


@pytest.mark.parametrize("campo", ["autor", "texto"])
@pytest.mark.parametrize("valor", ["", "   "])
def test_respuesta_crear_rechaza_campos_vacios(campo: str, valor: str) -> None:
    """Verifica que autor y texto vacíos o de solo espacios no sean válidos."""
    datos = {"autor": "Laura Gómez", "texto": "Ya lo revisamos"}
    datos[campo] = valor

    with pytest.raises(ValidationError):
        RespuestaCrear(**datos)


@pytest.mark.parametrize("campo", ["autor", "texto"])
def test_respuesta_crear_rechaza_campos_faltantes(campo: str) -> None:
    """Verifica que autor y texto sean obligatorios."""
    datos = {"autor": "Laura Gómez", "texto": "Ya lo revisamos"}
    del datos[campo]

    with pytest.raises(ValidationError):
        RespuestaCrear(**datos)


def test_respuesta_crear_acepta_el_largo_maximo_y_rechaza_uno_mas() -> None:
    """Verifica los máximos: 100 caracteres para el autor y 1000 para el texto."""
    assert RespuestaCrear(autor="a" * 100, texto="t" * 1000).texto == "t" * 1000
    with pytest.raises(ValidationError):
        RespuestaCrear(autor="a" * 101, texto="texto")
    with pytest.raises(ValidationError):
        RespuestaCrear(autor="Laura", texto="t" * 1001)


def test_respuesta_leer_se_construye_desde_el_modelo_sin_campos_internos() -> None:
    """Verifica que la lectura exponga autor, texto y fecha, y no orden ni ticket_id."""
    respuesta = Respuesta(
        orden=7,
        ticket_id="5f1c2a3e-8d4b-4c6e-9a7f-1b2c3d4e5f60",
        autor="Laura Gómez",
        texto="Ya lo revisamos",
        creado_en=datetime(2026, 12, 4, 12, 30, tzinfo=timezone.utc),
    )

    datos = RespuestaLeer.model_validate(respuesta).model_dump()

    assert datos == {
        "autor": "Laura Gómez",
        "texto": "Ya lo revisamos",
        "creado_en": datetime(2026, 12, 4, 12, 30, tzinfo=timezone.utc),
    }


def test_respuesta_leer_devuelve_la_fecha_en_utc_aunque_llegue_sin_zona() -> None:
    """Verifica que una fecha sin zona horaria (SQLite) se interprete como UTC."""
    respuesta = Respuesta(
        ticket_id="5f1c2a3e-8d4b-4c6e-9a7f-1b2c3d4e5f60",
        autor="Laura Gómez",
        texto="Ya lo revisamos",
        creado_en=datetime(2026, 12, 4, 12, 30),
    )

    lectura = RespuestaLeer.model_validate(respuesta)

    assert lectura.creado_en == datetime(2026, 12, 4, 12, 30, tzinfo=timezone.utc)
    assert lectura.creado_en.utcoffset().total_seconds() == 0
