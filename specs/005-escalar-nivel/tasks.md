# Tareas · 005 Escalar de nivel (MDA-5)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-5 T<n>: ...`).

- [x] **T1** Columna `nivel` (1 por defecto) y el ticket la devuelve al crear, consultar y listar (R1, R2). Actualiza `test_modelo_ticket` y `test_r8` de MDA-1 en commit aparte. **CRÍTICA.** `~1 h`
- [x] **T2** `escalar(ticket)` y `POST /tickets/{id}/escalamiento`: sube de 1 a 2 y de 2 a 3 sin tocar otros datos (R3, R4). `~1.5 h` `← T1`
- [x] **T3** Rechazos: nivel 3, cerrado, inexistente, con motivo y sin cambios (R5, R6, R7, R8). `~1 h` `← T2`
- [x] **T4** El nivel no cambia al asignar, reasignar, responder ni cerrar (R9). `~0.5 h` `← T2`
- [x] **T5** Nota de migración en el `README.md`, tachar `[x] 5 · MDA-5` y tabla de trazabilidad para el PR. `~0.5 h` `← T3, T4`

## Trazabilidad criterio → test

La tabla del PR #14, con el formato que lee `gates/trazabilidad.py` (`archivo::test`, desde `tests/`).

| Criterio | Tests |
|---|---|
| R1 | `test_escalar_nivel.py::test_r1_un_ticket_nuevo_nace_en_nivel_1`<br>`test_escalar_nivel.py::test_r1_ignora_el_nivel_enviado_al_crear` |
| R2 | `test_escalar_nivel.py::test_r2_la_consulta_y_el_listado_devuelven_el_nivel` |
| R3 | `test_escalar_nivel.py::test_r3_escalar_sube_un_nivel`<br>`test_bloqueo_de_fila.py::test_r3_escalar_bloquea_el_ticket` |
| R4 | `test_escalar_nivel.py::test_r4_escalar_no_cambia_otros_datos` |
| R5 | `test_escalar_nivel.py::test_r5_rechaza_escalar_un_ticket_en_nivel_3` |
| R6 | `test_escalar_nivel.py::test_r6_rechaza_escalar_un_ticket_cerrado` |
| R7 | `test_escalar_nivel.py::test_r7_escalar_un_ticket_inexistente_informa_que_no_existe` |
| R8 | `test_escalar_nivel.py::test_r8_cada_rechazo_informa_su_motivo` |
| R9 | `test_escalar_nivel.py::test_r9_asignar_reasignar_responder_y_cerrar_no_cambian_el_nivel` |
