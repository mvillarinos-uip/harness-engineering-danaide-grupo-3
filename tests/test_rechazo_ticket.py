"""Pruebas de los rechazos al crear tickets (T4: R2, R3, R4)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modelos import Ticket

CAMPOS_TEXTO = ("nombre_cliente", "contacto_cliente", "descripcion")
CAMPOS_OBLIGATORIOS = ("nombre_cliente", "contacto_cliente", "categoria", "prioridad", "descripcion")
LARGO_MAXIMO = {"nombre_cliente": 100, "contacto_cliente": 100, "descripcion": 1000}


def _cuerpo_valido() -> dict[str, str]:
    """Devuelve un cuerpo de creación válido."""
    return {
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "acceso",
        "prioridad": "alta",
        "descripcion": "No puedo ingresar al sistema",
    }


def _cuerpo_con(campo: str, valor: str) -> dict[str, str]:
    """Devuelve un cuerpo válido con un campo reemplazado."""
    cuerpo = _cuerpo_valido()
    cuerpo[campo] = valor
    return cuerpo


def _campos_con_error(respuesta) -> set[str]:
    """Devuelve los nombres de campo que la API informa como faltantes o inválidos."""
    return {error["loc"][-1] for error in respuesta.json()["detail"]}


def _sin_tickets_guardados(sesion: Session) -> bool:
    """Indica si la base no tiene ningún ticket registrado."""
    return sesion.scalars(select(Ticket)).all() == []


@pytest.mark.parametrize("campo", CAMPOS_OBLIGATORIOS)
def test_r2_rechaza_creacion_si_falta_un_dato_obligatorio(
    cliente: TestClient, sesion: Session, campo: str
) -> None:
    """R2: sin un dato obligatorio la creación se rechaza y no se registra ningún ticket."""
    cuerpo = _cuerpo_valido()
    del cuerpo[campo]

    respuesta = cliente.post("/tickets", json=cuerpo)

    assert respuesta.status_code == 422
    assert campo in _campos_con_error(respuesta)
    assert _sin_tickets_guardados(sesion)


@pytest.mark.parametrize("campo", CAMPOS_TEXTO)
@pytest.mark.parametrize("valor", ["", "   ", " \t  "])
def test_r2_rechaza_texto_vacio_o_solo_espacios(
    cliente: TestClient, sesion: Session, campo: str, valor: str
) -> None:
    """R2: un texto vacío o solo con espacios se trata como vacío y se rechaza."""
    respuesta = cliente.post("/tickets", json=_cuerpo_con(campo, valor))

    assert respuesta.status_code == 422
    assert campo in _campos_con_error(respuesta)
    assert _sin_tickets_guardados(sesion)


@pytest.mark.parametrize(
    ("campo", "largo"),
    [("nombre_cliente", 101), ("contacto_cliente", 101), ("descripcion", 1001)],
)
def test_r2_rechaza_texto_que_supera_el_largo_maximo(
    cliente: TestClient, sesion: Session, campo: str, largo: int
) -> None:
    """R2: un texto por encima del largo máximo se rechaza sin registrar ningún ticket."""
    respuesta = cliente.post("/tickets", json=_cuerpo_con(campo, "x" * largo))

    assert respuesta.status_code == 422
    assert campo in _campos_con_error(respuesta)
    assert _sin_tickets_guardados(sesion)


@pytest.mark.parametrize("campo", CAMPOS_TEXTO)
def test_r2_acepta_texto_justo_en_el_largo_maximo(
    cliente: TestClient, campo: str
) -> None:
    """R2: un texto exactamente en el largo máximo se acepta."""
    respuesta = cliente.post("/tickets", json=_cuerpo_con(campo, "x" * LARGO_MAXIMO[campo]))

    assert respuesta.status_code == 201


def test_r2_no_cuenta_los_espacios_de_los_extremos_para_el_largo(
    cliente: TestClient,
) -> None:
    """R2: el largo se mide después de recortar espacios en los extremos."""
    respuesta = cliente.post(
        "/tickets", json=_cuerpo_con("nombre_cliente", "   " + "x" * 100 + "   ")
    )

    assert respuesta.status_code == 201


@pytest.mark.parametrize("valor", ["urgente", "", "   ", "acceso total"])
def test_r3_rechaza_categoria_fuera_de_las_permitidas(
    cliente: TestClient, sesion: Session, valor: str
) -> None:
    """R3: una categoría no permitida se rechaza sin registrar ningún ticket."""
    respuesta = cliente.post("/tickets", json=_cuerpo_con("categoria", valor))

    assert respuesta.status_code == 422
    assert "categoria" in _campos_con_error(respuesta)
    assert _sin_tickets_guardados(sesion)


@pytest.mark.parametrize("valor", ["critica", "", "   ", "urgente"])
def test_r3_rechaza_prioridad_fuera_de_las_permitidas(
    cliente: TestClient, sesion: Session, valor: str
) -> None:
    """R3: una prioridad no permitida se rechaza sin registrar ningún ticket."""
    respuesta = cliente.post("/tickets", json=_cuerpo_con("prioridad", valor))

    assert respuesta.status_code == 422
    assert "prioridad" in _campos_con_error(respuesta)
    assert _sin_tickets_guardados(sesion)


def test_r4_informa_todos_los_datos_faltantes_o_invalidos(
    cliente: TestClient, sesion: Session
) -> None:
    """R4: el rechazo informa cada campo faltante o inválido, y no registra nada."""
    cuerpo = _cuerpo_con("nombre_cliente", "   ")
    cuerpo["prioridad"] = "critica"
    del cuerpo["descripcion"]

    respuesta = cliente.post("/tickets", json=cuerpo)

    assert respuesta.status_code == 422
    assert _campos_con_error(respuesta) == {"nombre_cliente", "prioridad", "descripcion"}
    assert _sin_tickets_guardados(sesion)
