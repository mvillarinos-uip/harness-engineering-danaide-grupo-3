# Tareas · 005 Escalar de nivel (MDA-5)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-5 T<n>: ...`).

- [x] **T1** Columna `nivel` (1 por defecto) y el ticket la devuelve al crear, consultar y listar (R1, R2). Actualiza `test_modelo_ticket` y `test_r8` de MDA-1 en commit aparte. **CRÍTICA.** `~1 h`
- [x] **T2** `escalar(ticket)` y `POST /tickets/{id}/escalamiento`: sube de 1 a 2 y de 2 a 3 sin tocar otros datos (R3, R4). `~1.5 h` `← T1`
- [x] **T3** Rechazos: nivel 3, cerrado, inexistente, con motivo y sin cambios (R5, R6, R7, R8). `~1 h` `← T2`
- [x] **T4** El nivel no cambia al asignar, reasignar, responder ni cerrar (R9). `~0.5 h` `← T2`
- [x] **T5** Nota de migración en el `README.md`, tachar `[x] 5 · MDA-5` y tabla de trazabilidad para el PR. `~0.5 h` `← T3, T4`
