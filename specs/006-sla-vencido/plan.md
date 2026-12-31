# Plan · 006 SLA vencido: marcar y escalar (MDA-6)

## Enfoque

Una función de dominio, `verificar_vencidos(sesion, ahora)` en `app/vencidos.py`, recorre los tickets verificables, registra una marca por cada SLA vencido que todavía no tiene marca y escala con `escalar()` de MDA-5. Un proceso aparte, `python -m app.verificador`, la llama cada minuto: en Docker Compose es un servicio más (`verificador`), con la misma imagen que la API. Las marcas van en una tabla nueva, `marcas_sla`, con una restricción única por ticket y SLA. El ticket devuelve sus marcas al consultarlo y `GET /tickets/vencidos` lista los tickets marcados para Operaciones.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Elegimos | Descartamos | Por qué | Cubre |
|----|----------|-------------|---------|-------|
| D1 | Un proceso que verifica cada minuto | Calcular el vencimiento al consultar el ticket | Si nadie consulta, no se marca ni se escala (R5 pide que sea solo) | R5 |
| D2 | Proceso aparte (`app.verificador`, servicio `verificador` en Compose) | Una tarea dentro de la API | Con varios workers de uvicorn habría varias verificaciones en paralelo; la API queda igual | R5 |
| D3 | Tabla `marcas_sla` (`ticket_id`, `sla`, `marcado_en`, `nivel_antes`, `nivel_despues`), única por (`ticket_id`, `sla`) | Un estado «vencido» o columnas booleanas | Un ticket está abierto y vencido a la vez; la restricción única impide marcar o escalar dos veces aunque dos verificaciones se crucen | R8 R9 |
| D4 | Escalar con `escalar()` de MDA-5 | Que MDA-6 suba el nivel con código propio | Una sola regla: si cambia, cambia en un lugar | R6 R7 |
| D5 | `verificar_vencidos` recibe `ahora` | Leer el reloj adentro | Los tests fijan la hora sin esperar ni dormir | R1 a R5 |
| D6 | «Respondido a tiempo»: la primera respuesta tiene `creado_en` ≤ vencimiento. «Cerrado a tiempo»: `cerrado_en` ≤ vencimiento | Mirar solo el estado actual | Si la verificación se atrasa, una respuesta posterior al vencimiento no borra el incumplimiento | R3 R4 |
| D7 | `marcado_en` = hora de la detección (`ahora`) | La hora del vencimiento | Propuesta del spec: el vencimiento ya está en el ticket | R9 |
| D8 | `GET /tickets/vencidos`: tickets con al menos una marca, de la marca más vieja a la más nueva, con marcas y nivel | Filtro en `GET /tickets` | Una ruta con un solo propósito; `GET /tickets` queda igual. Se declara antes de `/{ticket_id}` | R10 |
| D9 | Nivel 3: la marca se registra con `nivel_antes` = `nivel_despues` = 3 | Rechazar o lanzar error | R7, decidido por el grupo | R7 |
| D10 | Una escalación por marca: dos SLA vencidos suben dos niveles | Una sola por ticket | Decidido por el grupo | R6 |
| D11 | Quien modifica un ticket lo bloquea al leerlo (`SELECT … FOR UPDATE`): `verificar_vencidos` y las rutas de asignar, responder, cerrar y escalar | Aceptar el choque como riesgo; una columna de versión, que cambia el esquema y obliga a reintentar | Sin bloqueo, dos escalamientos a la vez se pisaban y un ticket que se estaba cerrando podía quedar marcado, escalado o reasignado. La pasada bloquea solo los tickets que tiene que marcar; un cambio sobre uno de esos espera a que termine, sin límite de tiempo. La fecha de una respuesta o de un cierre es la del pedido, no la de después de la espera; si el pedido llega justo antes del vencimiento y la pasada toma el ticket primero, puede quedar la marca junto con una respuesta o un cierre a tiempo (MDA-7 decide cuál cuenta). SQLite ignora el bloqueo: los tests miran que la consulta lo pida, y el choque real se probó aparte con PostgreSQL | R3, R4 y R6; R7 del 002; R4, R5, R7 y R8 del 003; R3 y R6 del 005 |

## Lo que el spec no nombra

- Cerrado entre el vencimiento y la verificación: no se marca (ticket no verificable). MDA-7 medirá el cumplimiento.
- Falla de una verificación (base caída): el proceso registra el error y vuelve a intentar al minuto siguiente; no se cae.

## Lo que necesita el OK del equipo antes de implementar

1. **Tabla nueva** `marcas_sla`: `create_all` la crea al arrancar; no hace falta `ALTER TABLE`.
2. **Servicio nuevo en Compose** (`verificador`), sin puertos publicados.
3. **Trazabilidad por número**: los tests de MDA-6 van en archivos propios y el PR lleva la tabla.

## Validación

`R1` a `R11` con tests `test_r<n>_...` en los archivos de MDA-6, suite completa en verde, lint y prueba de humo con Compose (el servicio `verificador` marca un ticket de prioridad alta creado con vencimientos en el pasado).
