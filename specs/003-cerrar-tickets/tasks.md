# Tareas · 003 Cerrar tickets (MDA-3)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-3 T<n>: ...`).

- [x] **T1** Modelo y esquemas: columnas `nota_cierre` y `cerrado_en` en `Ticket`, esquema `CierreCrear` (autor y nota). Actualiza `test_modelo_ticket` (columnas esperadas) en un commit aparte y a la vista. **CRÍTICA.** `~1 h`
- [x] **T2** Cerrar (`POST /tickets/{id}/cierre`) como responsable de un ticket en curso: estado "cerrado", nota recortada, fecha UTC, responsable y respuestas sin cambios, ignora campos del sistema (R1, R2, R6). `~1.5 h` `← T1`
- [x] **T3** Rechazos al cerrar: nota faltante, vacía, solo espacios o de más de 1000 caracteres; ticket abierto o ya cerrado; quien cierra no es el responsable (y sí lo es con otras mayúsculas); sin persistir nada (R3, R4, R5). `~1.5 h` `← T2`
- [x] **T4** Ticket cerrado: rechaza respuestas y asignaciones con motivo; la consulta devuelve nota y fecha de cierre, o `null` si no está cerrado (R7, R8, R9). `~1.5 h` `← T2`
- [x] **T5** Errores: ticket inexistente o ID no UUID (`404`) y motivo informado en cada rechazo de cierre (R10, R11). `~0.5 h` `← T3`
- [x] **T6** Nota de migración en el `README.md` y prueba de humo (hecha con SQLite y uvicorn; con Docker Compose y PostgreSQL queda para una persona del grupo). `~0.5 h` `← T4, T5`
- [x] **T7** Tachar `[x] 3 · MDA-3` en `specs/backlog.md`, suite y lint completos y tabla de trazabilidad `R1..R11` → test (por archivo) para el PR. `~0.5 h` `← T6`
- [x] **T8** El listado devuelve la fecha de cierre, sin la nota (R12, D11). `~0.5 h` `← T4`

## Trazabilidad criterio → test

La tabla del PR #12, con el formato que lee `gates/trazabilidad.py` (`archivo::test`, desde `tests/`). La fila R12 se sumó el 31/12/2026; sus tests comparten archivo con el R12 de MDA-2, porque prueban el mismo listado.

| Criterio | Tests |
|---|---|
| R1 | `test_cerrar_ticket.py::test_r1_el_responsable_cierra_un_ticket_en_curso`<br>`test_cerrar_ticket.py::test_r1_cierra_sin_respuestas_previas` |
| R2 | `test_cerrar_ticket.py::test_r2_registra_la_nota_recortada_y_la_fecha_de_cierre_en_utc`<br>`test_cerrar_ticket.py::test_r2_ignora_estado_y_fecha_enviados_en_el_cuerpo` |
| R3 | `test_cierre_rechazo.py::test_r3_rechaza_nota_faltante_vacia_o_larga`<br>`test_cierre_rechazo.py::test_r3_acepta_nota_de_1000_caracteres_con_espacios_alrededor` |
| R4 | `test_cierre_rechazo.py::test_r4_rechaza_cerrar_un_ticket_abierto`<br>`test_cierre_rechazo.py::test_r4_rechaza_cerrar_un_ticket_ya_cerrado` |
| R5 | `test_cierre_rechazo.py::test_r5_rechaza_que_cierre_quien_no_es_el_responsable`<br>`test_cierre_rechazo.py::test_r5_rechaza_cierre_sin_autor`<br>`test_cierre_rechazo.py::test_r5_el_responsable_cierra_aunque_cambien_mayusculas_y_espacios` |
| R6 | `test_cerrar_ticket.py::test_r6_conserva_responsable_y_respuestas` |
| R7 | `test_ticket_cerrado.py::test_r7_un_ticket_cerrado_rechaza_respuestas_del_responsable` |
| R8 | `test_ticket_cerrado.py::test_r8_un_ticket_cerrado_rechaza_asignaciones`<br>`test_ticket_cerrado.py::test_r8_un_ticket_cerrado_rechaza_reasignarlo_al_mismo_responsable` |
| R9 | `test_ticket_cerrado.py::test_r9_la_consulta_de_un_ticket_cerrado_devuelve_nota_y_fecha`<br>`test_ticket_cerrado.py::test_r9_la_consulta_de_un_ticket_no_cerrado_devuelve_cierre_nulo` |
| R10 | `test_errores_cierre.py::test_r10_cerrar_un_ticket_inexistente_informa_que_no_existe` |
| R11 | `test_errores_cierre.py::test_r11_informa_el_motivo_si_el_ticket_no_esta_en_curso`<br>`test_errores_cierre.py::test_r11_informa_el_motivo_si_no_es_el_responsable`<br>`test_errores_cierre.py::test_r11_informa_el_campo_si_la_nota_es_invalida` |
| R12 | `test_listado_responsable_cierre.py::test_r12_el_listado_devuelve_la_fecha_de_cierre_en_utc`<br>`test_listado_responsable_cierre.py::test_r12_un_ticket_sin_cerrar_se_lista_sin_fecha_de_cierre`<br>`test_listado_responsable_cierre.py::test_r12_el_listado_no_devuelve_la_nota_de_cierre`<br>`test_listado_responsable_cierre.py::test_r12_un_ticket_recien_creado_no_tiene_responsable_ni_cierre` |
