# Plan · 005 Escalar de nivel (MDA-5)

## Enfoque

Columna nueva `tickets.nivel` (entero, 1 por defecto) y un endpoint `POST /tickets/{ticket_id}/escalamiento` que sube el nivel de a uno. La regla de escalar vive en una función de dominio, `escalar(ticket)` en `app/niveles.py`, que la ruta usa y que MDA-6 va a reutilizar para el escalamiento automático, sin copiar la regla. El ticket devuelve su nivel al crearlo, consultarlo y listarlo.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | `POST /tickets/{id}/escalamiento` sin cuerpo, responde `200` con el ticket | Escalar es una acción, no una edición del nivel; descartado `PUT .../nivel`, que permitiría bajar o saltear | R3 |
| D2 | Columna `tickets.nivel` (Integer, no nula, `default=1` y `server_default="1"`) | El `server_default` deja en nivel 1 a los tickets previos al agregar la columna (propuesta del spec) | R1 |
| D3 | `escalar(ticket)` en `app/niveles.py` sube un nivel o lanza `EscalamientoRechazado` con el motivo; no hace commit | Una sola regla para el escalamiento manual (MDA-5) y el automático (MDA-6) | R3 R5 R6 |
| D4 | Rechazos: `409` con motivo; ticket inexistente o ID no UUID: `404` | Igual que las rutas de MDA-2 y MDA-3 | R5 R6 R7 R8 |
| D5 | Orden: ticket existe → cerrado → nivel 3 | Un cerrado se rechaza por cerrado aunque esté en nivel 3 | R5 R6 |
| D6 | `TicketLeer` (crear, listar) y `TicketDetalle` (consultar) devuelven `nivel` | Responde la pregunta abierta «¿el listado muestra el nivel?»: sí | R2 |
| D7 | Asignar, responder y cerrar no tocan `nivel`; escalar solo toca `nivel` | Se verifica con tests | R4 R9 |

### Pendientes de confirmar (preguntas abiertas del spec)

| ID | Propuesta | Efecto |
|----|-----------|--------|
| D8 | Tickets previos quedan en nivel 1 | `server_default` (D2) |
| D9 | Escalar no libera al responsable | Ningún cambio en MDA-2 |
| D10 | Sin historial de escalamientos | MDA-6 decide si lo necesita |

## Lo que necesita el OK del equipo antes de implementar

1. **Cambia el esquema**: columna `nivel`. Nota de migración en el `README.md`.
2. **Se actualizan tests que comparan el ticket completo** (`test_modelo_ticket`, `test_r8` de MDA-1), en commit aparte.
3. **Trazabilidad por número**: los tests de MDA-5 van en `test_escalar_nivel.py` y el PR lleva la tabla.

## Validación

`R1` a `R9` con tests `test_r<n>_...` en `tests/test_escalar_nivel.py`, suite completa en verde y lint.
