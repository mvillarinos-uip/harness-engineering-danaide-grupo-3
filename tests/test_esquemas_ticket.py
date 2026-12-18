"""Pruebas de los esquemas Pydantic de ticket y su normalización base (T2)."""

from datetime import datetime, timezone

from app.esquemas import TicketCrear, TicketLeer
from app.modelos import Ticket


def _datos_crear(**cambios) -> dict[str, str]:
    """Devuelve datos de creación válidos, salvo lo indicado en cambios."""
    datos = {
        "nombre_cliente": "Ana Pérez",
        "contacto_cliente": "ana@ejemplo.com",
        "categoria": "acceso",
        "prioridad": "alta",
        "descripcion": "No puedo ingresar al sistema",
    }
    datos.update(cambios)
    return datos


def test_crear_recorta_espacios_en_textos() -> None:
    """Verifica que los textos se recorten de espacios en los extremos."""
    esquema = TicketCrear(
        **_datos_crear(
            nombre_cliente="  Ana Pérez  ",
            contacto_cliente=" ana@ejemplo.com ",
            descripcion="  No puedo ingresar  ",
        )
    )

    assert esquema.nombre_cliente == "Ana Pérez"
    assert esquema.contacto_cliente == "ana@ejemplo.com"
    assert esquema.descripcion == "No puedo ingresar"


def test_crear_pasa_categoria_y_prioridad_a_minusculas() -> None:
    """Verifica que categoría y prioridad se recorten y pasen a minúsculas."""
    esquema = TicketCrear(**_datos_crear(categoria="  Incidente ", prioridad=" ALTA "))

    assert esquema.categoria == "incidente"
    assert esquema.prioridad == "alta"


def test_ticket_leer_se_construye_desde_el_modelo_sin_campos_internos() -> None:
    """Verifica que la lectura exponga los datos del ticket y no orden_creacion."""
    ticket = Ticket(
        id="5f1c2a3e-8d4b-4c6e-9a7f-1b2c3d4e5f60",
        nombre_cliente="Ana Pérez",
        contacto_cliente="ana@ejemplo.com",
        categoria="acceso",
        prioridad="alta",
        descripcion="No puedo ingresar al sistema",
        estado="abierto",
        creado_en=datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
    )

    lectura = TicketLeer.model_validate(ticket)
    datos = lectura.model_dump()

    assert datos["id"] == "5f1c2a3e-8d4b-4c6e-9a7f-1b2c3d4e5f60"
    assert datos["estado"] == "abierto"
    assert datos["creado_en"] == datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    assert "orden_creacion" not in datos
