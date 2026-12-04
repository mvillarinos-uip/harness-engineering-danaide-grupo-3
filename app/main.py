"""Punto de entrada de la API FastAPI para Mesa de Ayuda."""

from fastapi import FastAPI

app = FastAPI(title="Mesa de Ayuda")


@app.get("/salud")
def verificar_salud() -> dict[str, str]:
    """Verifica que el servicio esté activo."""
    return {"estado": "ok"}
