# Plan · 002 Asignar y responder tickets (MDA-2)

## Enfoque

Dos endpoints nuevos sobre el router de tickets: `PUT /tickets/{ticket_id}/responsable` (asigna y reasigna) y `POST /tickets/{ticket_id}/respuestas` (registra una respuesta). El responsable es una columna nueva (`responsable`, nula) de `tickets`; las respuestas van en una tabla nueva `respuestas` con clave foránea al ticket. `GET /tickets/{ticket_id}` pasa a devolver también `responsable` y `respuestas`. Se mantiene el mismo stack de MDA-1: SQLAlchemy, Pydantic y `pytest` sobre SQLite en memoria.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | `PUT /tickets/{id}/responsable` con `{"nombre": ...}`, responde `200` con el ticket | Asignar y reasignar son la misma operación idempotente; descartado un `POST` por cada una | R1 R2 |
| D2 | `POST /tickets/{id}/respuestas` con `{"autor": ..., "texto": ...}`, responde `201` con la respuesta | Crea un recurso nuevo; el autor viaja en el body porque no hay autenticación (constitución) | R4 |
| D3 | Columna `tickets.responsable` (String 100, nula). `estado` pasa a `"en curso"` al asignar | El estado ya existe; "sin responsable" es `NULL`, sin tabla de asignaciones (el historial está fuera de alcance) | R1 R2 R8 |
| D4 | Tabla `respuestas` (`orden`, `ticket_id` → `tickets.id`, `autor`, `texto`, `creado_en` UTC) | `orden` autoincremental desempata respuestas con el mismo instante, igual que `orden_creacion` en MDA-1 | R4 R9 |
| D5 | Validación Pydantic (`422`) para nombre y texto: recortar espacios, 1 a 100 y 1 a 1000 caracteres | Misma técnica y mismos mensajes por campo que MDA-1 | R3 R5 R11 |
| D6 | Ticket inexistente: `404` "Ticket no encontrado", igual que `GET`; se comprueba antes de validar el estado del ticket | Un solo mensaje para el mismo caso en las tres rutas | R10 |
| D7 | Respuesta sin responsable o de quien no es el responsable: `409` con motivo en español | Conflicto con el estado del ticket; descartado `403`, porque sin autenticación no hay permisos que negar | R6 R7 R11 |
| D8 | "Es el responsable": autor recortado y comparado sin distinguir mayúsculas con `casefold()`; el responsable se guarda recortado, con las mayúsculas que se escribieron | Evita rechazar «ana» contra «Ana» sin normalizar lo que se muestra | R7 |
| D9 | `GET /tickets/{id}` devuelve `responsable` (o `null`) y `respuestas` (lista, `[]` si no hay), ordenadas por `creado_en` y `orden` ascendentes | Cumple R9 sin una ruta extra | R9 |

### Pendientes de confirmar (preguntas abiertas del spec)

Se implementa la propuesta del spec salvo que el equipo diga otra cosa; si cambia, cambia primero el spec.

| ID | Propuesta | Efecto |
|----|-----------|--------|
| D10 | Asignar a quien ya es responsable se acepta y el ticket queda igual | Un test más con prefijo `test_r2_` |
| D11 | No se distingue respuesta interna de respuesta al cliente | Ningún campo extra |
| D12 | `GET /tickets` incluye `responsable` pero no las respuestas | Cambia el esquema del listado; no tiene criterio `R<n>` propio. Si el equipo prefiere dejar el listado como está, se saca de `T5` |

## Lo que el spec no nombra

- `PUT .../responsable` y `POST .../respuestas` con campos que no corresponden en el body (`estado`, `creado_en`, `id`): se ignoran; el sistema fija estado, fecha y orden (test en `T2` y `T3`).
- Nombre o texto con solo espacios: se trata como vacío y se rechaza (test en `T2` y `T4`).
- `ticket_id` con formato no UUID: `404`, como en `GET` (test en `T6`).
- Un rechazo no deja rastro: ni respuesta registrada, ni cambio de responsable ni de estado (cada test de rechazo lo verifica).
- Asignar y responder desde dos pedidos simultáneos: el segundo espera al primero y decide con lo que quedó guardado (`SELECT … FOR UPDATE` sobre el ticket). MDA-2 salió sin bloqueos; se agregaron el 31/12/2026, con D11 del plan 006.

## Lo que necesita el OK del equipo antes de implementar

1. **Cambia el esquema de la base.** `tickets` gana una columna y `Base.metadata.create_all` no altera tablas que ya existen. El proyecto no tiene migraciones y la constitución no acuerda Alembic. Propuesta: sin migraciones; en PostgreSQL con datos hay que correr `ALTER TABLE tickets ADD COLUMN responsable VARCHAR(100);` o recrear el volumen (`docker compose down -v`), porque los datos son sintéticos. Queda documentado en `T7`.
2. **Hay que actualizar dos tests de MDA-1.** `test_r8_consultar_ticket_existente_devuelve_todos_sus_datos` compara el JSON completo del ticket y `test_modelo_ticket` compara el conjunto de columnas; con R9 y la columna nueva dejan de coincidir. No se toca ninguno para «hacerlo pasar»: el cambio de comportamiento lo pide el spec 002, se hace en un commit aparte (`T1` y `T5`), con el diff a la vista en el PR. Las aserciones siguen verificando lo mismo y se les suma lo nuevo.
3. **El gate de trazabilidad vincula por número, no por fase.** MDA-1 y MDA-2 tienen criterios `R1` a `R11`; un `test_r3_...` de MDA-1 ya satisface al `R3` de MDA-2 y el gate no distingue. Por eso los tests de MDA-2 van en archivos propios (`test_asignar_ticket.py`, `test_responder_ticket.py`, `test_respuestas_rechazo.py`) y el PR lleva la tabla criterio → test por archivo para que la persona que revisa verifique la cobertura a mano.

## Validación

Cada criterio `R1` a `R11` tiene al menos un test con prefijo `test_r<n>_...` en los archivos de MDA-2, ejecutado con `.venv\Scripts\python -m pytest` (en verde, junto con los 54 de MDA-1). Lint con las reglas del CI. Prueba de humo con `docker compose up` y PostgreSQL: asignar, reasignar, responder y consultar.
