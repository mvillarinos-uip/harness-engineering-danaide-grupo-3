# Plan · 003 Cerrar tickets (MDA-3)

## Enfoque

Un endpoint nuevo sobre el router de tickets: `POST /tickets/{ticket_id}/cierre`, que cierra el ticket con la nota y quien cierra. El cierre son dos columnas nuevas y nulas de `tickets` (`nota_cierre`, `cerrado_en`); el estado pasa a `"cerrado"`. Las rutas de MDA-2 (asignar y responder) suman el rechazo por ticket cerrado. `GET /tickets/{ticket_id}` devuelve también la nota y la fecha de cierre. Mismo stack que MDA-1 y MDA-2: SQLAlchemy, Pydantic y `pytest` sobre SQLite en memoria.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | `POST /tickets/{id}/cierre` con `{"autor": ..., "nota": ...}`, responde `200` con el ticket | El cierre es una acción con datos propios; descartado `PATCH` del estado, que abriría la puerta a cambiar el estado a mano | R1 R2 |
| D2 | Columnas `tickets.nota_cierre` (String 1000, nula) y `tickets.cerrado_en` (DateTime con zona, nula) | Un ticket se cierra una sola vez y no se reabre: no hace falta tabla de cierres | R2 R9 |
| D3 | Validación Pydantic (`422`) de la nota: recortar espacios, 1 a 1000 caracteres; autor con las mismas reglas que en MDA-2 (1 a 100) | Misma técnica y mismos mensajes por campo que MDA-1 y MDA-2 | R3 R11 |
| D4 | Ticket no en curso (abierto o ya cerrado): `409` con motivo | Conflicto con el estado, como en MDA-2 | R4 R11 |
| D5 | Quien cierra no es el responsable: `409`, comparando con `casefold()` sobre el nombre recortado | Igual que «es el responsable» en MDA-2 (D8 del plan 002) | R5 R11 |
| D6 | Orden de los chequeos: ticket existe (`404`) → body válido (`422`, lo resuelve FastAPI antes) → en curso → responsable | Un ticket inexistente siempre da `404`, igual que en las otras rutas | R4 R5 R10 |
| D7 | Responder o asignar un ticket cerrado: `409` con motivo, chequeado antes que las reglas de MDA-2 | Un cerrado rechaza todo, sin importar quién lo pida | R7 R8 |
| D8 | `GET /tickets/{id}` devuelve `nota_cierre` y `cerrado_en` (o `null`) | Cumple R9 sin ruta extra | R9 |

### Pendientes de confirmar (preguntas abiertas del spec)

La que lleva fecha ya se decidió.

| ID | Propuesta | Efecto |
|----|-----------|--------|
| D9 | No se reabre (propuesta del spec) | Ninguna ruta de reapertura |
| D10 | No hace falta una respuesta previa para cerrar | Un test con prefijo `test_r1_` cierra un ticket sin respuestas |
| D11 | `GET /tickets` incluye `cerrado_en`, sin `nota_cierre` | **Decidida el 31/12/2026** (R12, `T8`); la propuesta era dejar el listado sin datos de cierre. El campo pasa a `TicketLeer`, así que también lo devuelve la creación, siempre en `null` |

## Lo que el spec no nombra

- Campos que no corresponden en el body (`estado`, `cerrado_en`): se ignoran; el sistema fija estado y fecha.
- Nota con solo espacios: se trata como vacía y se rechaza (`T3`).
- `ticket_id` no UUID: `404`, como en las otras rutas (`T5`).
- Un rechazo no deja rastro: ni estado, ni nota, ni fecha cambian (cada test de rechazo lo verifica).

## Lo que necesita el OK del equipo antes de implementar

1. **Cambia el esquema de la base.** Dos columnas nuevas en `tickets`. Igual que en MDA-2, sin migraciones: en PostgreSQL con datos, `ALTER TABLE tickets ADD COLUMN nota_cierre VARCHAR(1000), ADD COLUMN cerrado_en TIMESTAMPTZ;` o recrear el volumen. Se documenta en el `README.md` (`T6`).
2. **Se actualizan tests de MDA-1 y MDA-2 que comparan el ticket completo** (`test_modelo_ticket` y la consulta del ticket): les suman las columnas nuevas, en commit aparte y a la vista.
3. **Trazabilidad por número.** Los tests de MDA-3 van en archivos propios (`test_cerrar_ticket.py`, `test_cierre_rechazo.py`, `test_ticket_cerrado.py`) y el PR lleva la tabla criterio → test por archivo.

## Validación

Cada criterio `R1` a `R12` con al menos un test `test_r<n>_...` en los archivos de MDA-3, suite completa en verde junto con MDA-1 y MDA-2, lint con las reglas del CI y prueba de humo con Docker Compose: asignar, responder, cerrar, intentar responder y consultar.
