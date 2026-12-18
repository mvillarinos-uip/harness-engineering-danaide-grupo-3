# Tareas · 002 Asignar y responder tickets (MDA-2)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-2 T<n>: ...`).

- [x] **T1** Modelo y esquemas: columna `responsable` en `Ticket`, tabla `Respuesta` con relación al ticket y esquemas Pydantic de nombre, entrada y salida de respuesta. Actualiza `test_modelo_ticket` (columnas esperadas) en un commit aparte y a la vista. **CRÍTICA.** `~2 h`
- [x] **T2** Asignar y reasignar (`PUT /tickets/{id}/responsable`): pasa a "en curso", reemplaza al responsable, acepta al mismo responsable y rechaza nombre faltante, vacío, solo espacios o de más de 100 caracteres sin tocar el ticket (R1, R2, R3). `~2 h` `← T1`
- [x] **T3** Responder (`POST /tickets/{id}/respuestas`) como responsable: texto recortado, autor, fecha UTC, estado y responsable sin cambios, ignora campos del sistema (R4, R8). `~1.5 h` `← T2`
- [x] **T4** Rechazos al responder: texto faltante, vacío, solo espacios o de más de 1000 caracteres; ticket sin responsable; autor que no es el responsable (con y sin diferencia de mayúsculas), verificando que no persiste nada (R5, R6, R7). `~1.5 h` `← T3`
- [x] **T5** Consultar ticket con `responsable` y `respuestas` ordenadas (más antigua primero, empate por orden de registro). Actualiza `test_r8_consultar_ticket_existente_devuelve_todos_sus_datos` en un commit aparte y a la vista. Si D12 se confirma, el listado suma `responsable` (R9). `~2 h` `← T3`
- [x] **T6** Errores de las rutas nuevas: ticket inexistente o ID no UUID (`404`) y motivo informado en cada rechazo de asignación y de respuesta (R10, R11). `~1 h` `← T2, T4`
- [ ] **T7** Nota de migración en el `README.md` (`ALTER TABLE` o recrear el volumen) y prueba de humo con Docker Compose y PostgreSQL: asignar, reasignar, responder y consultar. `~1 h` `← T5, T6`
- [ ] **T8** Tachar `[x] 2 · MDA-2` en `specs/backlog.md`, correr suite y lint completos y preparar la tabla de trazabilidad `R1..R11` → test (por archivo) para el PR. `~0.5 h` `← T7`
