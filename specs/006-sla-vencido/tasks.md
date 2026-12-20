# Tareas · 006 SLA vencido: marcar y escalar (MDA-6)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-6 T<n>: ...`).

- [ ] **T1** Tabla `marcas_sla` con restricción única por ticket y SLA, y esquema de la marca. **CRÍTICA.** `~1 h`
- [ ] **T2** Primera respuesta vencida, y sin marca si se respondió a tiempo o el ticket no es verificable (R1, R3). `~1.5 h` `← T1`
- [ ] **T3** Resolución vencida, y sin marca si se cerró a tiempo (R2, R4). `~1 h` `← T1`
- [ ] **T4** Escalar 1→2 y 2→3 con `escalar()` de MDA-5 al marcar (R6). `~1 h` `← T2, T3`
- [ ] **T5** Nivel 3 sin escalar (R7). `~0.5 h` `← T4`
- [ ] **T6** Una sola marca por SLA, que queda aunque después se responda o se cierre (R8, R11). `~1 h` `← T4`
- [ ] **T7** Marcas en la consulta del ticket (R9). `~1 h` `← T4`
- [ ] **T8** Vista de Operaciones `GET /tickets/vencidos` (R10). `~1 h` `← T7`
- [ ] **T9** Proceso cada minuto (`app.verificador`) y servicio en Compose (R5). `~1.5 h` `← T4`
- [ ] **T10** README, prueba de humo, tachar `[x] 6 · MDA-6` y tabla de trazabilidad para el PR. `~0.5 h` `← T5 a T9`
