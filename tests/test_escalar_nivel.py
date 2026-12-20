"""Pruebas de escalar de nivel (MDA-5: R1 a R9)."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.apoyo_cierre import RESPONSABLE, cerrar, crear_ticket, releer

CUERPO = {
    "nombre_cliente": "Ana Pérez",
    "contacto_cliente": "ana@ejemplo.com",
    "categoria": "incidente",
    "prioridad": "media",
    "descripcion": "La impresora no responde",
}


def _escalar(cliente: TestClient, ticket_id: str):
    return cliente.post(f"/tickets/{ticket_id}/escalamiento")


def test_r1_un_ticket_nuevo_nace_en_nivel_1(cliente: TestClient) -> None:
    """R1: al crear un ticket queda en nivel 1."""
    respuesta = cliente.post("/tickets", json=CUERPO)

    assert respuesta.json()["nivel"] == 1


def test_r1_ignora_el_nivel_enviado_al_crear(cliente: TestClient) -> None:
    """R1: el nivel lo fija el sistema; lo que llegue en el cuerpo se ignora."""
    respuesta = cliente.post("/tickets", json={**CUERPO, "nivel": 3})

    assert respuesta.json()["nivel"] == 1


def test_r2_la_consulta_y_el_listado_devuelven_el_nivel(cliente: TestClient) -> None:
    """R2: consultar (y listar) devuelve el nivel del ticket."""
    creado = cliente.post("/tickets", json=CUERPO).json()

    assert cliente.get(f"/tickets/{creado['id']}").json()["nivel"] == 1
    assert cliente.get("/tickets").json()[0]["nivel"] == 1
