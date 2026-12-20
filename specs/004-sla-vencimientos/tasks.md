# Tareas · 004 SLA por prioridad (vencimientos) (MDA-4)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-4 T<n>: ...`).

- [x] **T1** Modelo y tabla de plazos: columnas `vence_primera_respuesta` y `vence_resolucion`, `PLAZOS_SLA` en `app/sla.py`. Actualiza `test_modelo_ticket` en commit aparte. **CRÍTICA.** `~1 h`
- [x] **T2** Fijar los vencimientos al crear, para las tres prioridades, en UTC, ignorando lo que llegue en el cuerpo (R1, R2, R3). `~1.5 h` `← T1`
- [x] **T3** Devolverlos al crear, consultar y listar, o `null` en tickets previos; asignar, reasignar, responder y cerrar no los cambian (R4, R5). Actualiza `test_r8` de MDA-1 en commit aparte. `~1.5 h` `← T2`
- [x] **T4** Nota de migración en el `README.md` y prueba de humo. `~0.5 h` `← T3`
- [x] **T5** Tachar `[x] 4 · MDA-4` en `specs/backlog.md`, suite y lint completos y tabla de trazabilidad para el PR. `~0.5 h` `← T4`
