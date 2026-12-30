# Tareas · 004 SLA por prioridad (vencimientos) (MDA-4)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-4 T<n>: ...`).

- [x] **T1** Modelo y tabla de plazos: columnas `vence_primera_respuesta` y `vence_resolucion`, `PLAZOS_SLA` en `app/sla.py`. Actualiza `test_modelo_ticket` en commit aparte. **CRÍTICA.** `~1 h`
- [x] **T2** Fijar los vencimientos al crear, para las tres prioridades, en UTC, ignorando lo que llegue en el cuerpo (R1, R2, R3). `~1.5 h` `← T1`
- [x] **T3** Devolverlos al crear, consultar y listar, o `null` en tickets previos; asignar, reasignar, responder y cerrar no los cambian (R4, R5). Actualiza `test_r8` de MDA-1 en commit aparte. `~1.5 h` `← T2`
- [x] **T4** Nota de migración en el `README.md` y prueba de humo. `~0.5 h` `← T3`
- [x] **T5** Tachar `[x] 4 · MDA-4` en `specs/backlog.md`, suite y lint completos y tabla de trazabilidad para el PR. `~0.5 h` `← T4`

## Trazabilidad criterio → test

La tabla del PR #13, con el formato que lee `gates/trazabilidad.py` (`archivo::test`, desde `tests/`).

| Criterio | Tests |
|---|---|
| R1 | `test_vencimientos.py::test_r1_fija_el_vencimiento_de_primera_respuesta_segun_la_prioridad` |
| R2 | `test_vencimientos.py::test_r2_fija_el_vencimiento_de_resolucion_segun_la_prioridad`<br>`test_vencimientos.py::test_r2_ignora_vencimientos_enviados_al_crear` |
| R3 | `test_vencimientos.py::test_r3_los_vencimientos_se_expresan_en_utc` |
| R4 | `test_vencimientos.py::test_r4_asignar_reasignar_responder_y_cerrar_no_cambian_los_vencimientos` |
| R5 | `test_vencimientos.py::test_r5_la_creacion_la_consulta_y_el_listado_devuelven_los_vencimientos`<br>`test_vencimientos.py::test_r5_un_ticket_previo_a_la_fase_se_devuelve_sin_vencimientos` |
