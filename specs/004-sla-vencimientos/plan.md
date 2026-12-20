# Plan · 004 SLA por prioridad (vencimientos) (MDA-4)

## Enfoque

Al crear un ticket, la ruta calcula sus dos vencimientos a partir de `creado_en` y de una tabla fija de plazos por prioridad, y los guarda en dos columnas nuevas y nulas de `tickets`. El ticket se devuelve con los dos vencimientos al crearlo, consultarlo y listarlo. Ninguna otra ruta los toca. Mismo stack que las fases anteriores.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | Plazos en un diccionario constante `PLAZOS_SLA` en `app/sla.py` (prioridad → dos `timedelta`) | El spec deja fuera los plazos configurables; descartada una tabla en la base o variables de entorno | R1 R2 |
| D2 | Columnas `tickets.vence_primera_respuesta` y `tickets.vence_resolucion` (DateTime con zona, nulas) | Se fijan una sola vez y no se recalculan; nulas para los tickets previos a la fase | R1 R2 R5 |
| D3 | Se calculan con la misma `creado_en` que se guarda, en UTC | Una sola lectura del reloj: vencimiento − creación da el plazo exacto | R1 R2 R3 |
| D4 | `TicketLeer` (crear y listar) y `TicketDetalle` (consultar) devuelven los dos campos, `null` si faltan | Responde la pregunta abierta del spec («¿el listado los muestra?»: sí) | R5 |
| D5 | Las rutas de asignar, responder y cerrar no tocan las columnas | R4 se verifica con un test por cada acción | R4 |

### Pendientes de confirmar (preguntas abiertas del spec)

| ID | Propuesta | Efecto |
|----|-----------|--------|
| D6 | Tickets previos a la fase quedan sin vencimientos (propuesta del spec, ya en R5) | MDA-6 ignora los tickets sin vencimientos |

## Lo que el spec no nombra

- Vencimientos enviados en el cuerpo al crear: se ignoran (test en `T2`).
- Prioridad que no está en la tabla: no puede pasar, la valida el esquema de MDA-1.

## Lo que necesita el OK del equipo antes de implementar

1. **Cambia el esquema de la base**: dos columnas nuevas. Nota de migración en el `README.md` (`T4`), como en MDA-2 y MDA-3.
2. **Se actualizan tests que comparan el ticket completo** (`test_modelo_ticket`, `test_r8` de MDA-1), en commit aparte.
3. **Trazabilidad por número**: los tests de MDA-4 van en `test_vencimientos.py` y el PR lleva la tabla criterio → test.

## Validación

`R1` a `R5` con tests `test_r<n>_...` en `tests/test_vencimientos.py`, suite completa en verde, lint y prueba de humo.
