# Tareas · 003 Cerrar tickets (MDA-3)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-3 T<n>: ...`).

- [x] **T1** Modelo y esquemas: columnas `nota_cierre` y `cerrado_en` en `Ticket`, esquema `CierreCrear` (autor y nota). Actualiza `test_modelo_ticket` (columnas esperadas) en un commit aparte y a la vista. **CRÍTICA.** `~1 h`
- [x] **T2** Cerrar (`POST /tickets/{id}/cierre`) como responsable de un ticket en curso: estado "cerrado", nota recortada, fecha UTC, responsable y respuestas sin cambios, ignora campos del sistema (R1, R2, R6). `~1.5 h` `← T1`
- [x] **T3** Rechazos al cerrar: nota faltante, vacía, solo espacios o de más de 1000 caracteres; ticket abierto o ya cerrado; quien cierra no es el responsable (y sí lo es con otras mayúsculas); sin persistir nada (R3, R4, R5). `~1.5 h` `← T2`
- [x] **T4** Ticket cerrado: rechaza respuestas y asignaciones con motivo; la consulta devuelve nota y fecha de cierre, o `null` si no está cerrado (R7, R8, R9). `~1.5 h` `← T2`
- [x] **T5** Errores: ticket inexistente o ID no UUID (`404`) y motivo informado en cada rechazo de cierre (R10, R11). `~0.5 h` `← T3`
- [x] **T6** Nota de migración en el `README.md` y prueba de humo (hecha con SQLite y uvicorn; con Docker Compose y PostgreSQL queda para una persona del grupo). `~0.5 h` `← T4, T5`
- [ ] **T7** Tachar `[x] 3 · MDA-3` en `specs/backlog.md`, suite y lint completos y tabla de trazabilidad `R1..R11` → test (por archivo) para el PR. `~0.5 h` `← T6`
