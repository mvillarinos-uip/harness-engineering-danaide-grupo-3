# Plan · 001 Crear y consultar tickets (MDA-1)

## Enfoque

Tres endpoints REST en FastAPI (`POST /tickets`, `GET /tickets/{ticket_id}` y `GET /tickets`) sobre una tabla `tickets` gestionada con SQLAlchemy, validando y normalizando las entradas en español con Pydantic, configurando la base de datos por variable de entorno (`DATABASE_URL`) y verificando cada criterio con `pytest` sobre SQLite en los tests (y PostgreSQL vía Docker Compose en ejecución).

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | Identificador `UUID4` (string) | Opaco y único sin secuencia expuesta; descartado entero autoincremental público | R5 |
| D2 | Validación Pydantic (`422`) con mensajes por campo | Estándar FastAPI que informa qué campos faltan o son inválidos; descartado `400` manual | R1 R2 R3 R4 |
| D3 | Secuencia interna (`orden_creacion`) además de `creado_en` UTC | Desempata `GET /tickets` cuando dos tickets comparten el mismo instante UTC; descartado ordenar por UUID | R7 R10 |
| D4 | SQLAlchemy ORM con SQLite en `pytest` y PostgreSQL en Docker | Cumple el stack de `constitution.md` sin depender de Postgres levantado en cada test unitario | todos |
| D5 | Error `404` con mensaje en español ante ID inexistente | Semántica REST clara para recurso faltante; descartado devolver `200` con `null` | R9 |
| D6 | `DATABASE_URL` por variable de entorno | Cumple la regla de cero secretos/configuración fija en el código | todos |

## Lo que el spec no nombra

- `POST /tickets` con campos gestionados por el sistema en el body (`id`, `estado`, `creado_en`): se ignoran y el sistema asigna `UUID4`, `"abierto"` y UTC actual (test en `T3`).
- `POST /tickets` con categoría o prioridad con espacios y mayúsculas (ej. `"  Alta  "`): se recorta y normaliza a `"alta"` (test en `T3`).
- `POST /tickets` con texto de solo espacios (`"   "`): se trata como vacío y se rechaza sin persistir (test en `T4`).
- `GET /tickets/{ticket_id}` con un string que no tiene formato UUID: responde `404` ("Ticket no encontrado") en lugar de error `500` (test en `T5`).

## Validación

Cada criterio `R1` a `R11` tiene al menos un test con prefijo `test_r<n>_...` ejecutado con `.venv\Scripts\python -m pytest` (en verde). Prueba de humo con `docker compose up` y PostgreSQL en un entorno con Docker disponible.
