# Tareas · 006 SLA vencido: marcar y escalar (MDA-6)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-6 T<n>: ...`).

- [x] **T1** Tabla `marcas_sla` con restricción única por ticket y SLA, y esquema de la marca. **CRÍTICA.** `~1 h`
- [x] **T2** Primera respuesta vencida, y sin marca si se respondió a tiempo o el ticket no es verificable (R1, R3). `~1.5 h` `← T1`
- [x] **T3** Resolución vencida, y sin marca si se cerró a tiempo (R2, R4). `~1 h` `← T1`
- [x] **T4** Escalar 1→2 y 2→3 con `escalar()` de MDA-5 al marcar (R6). `~1 h` `← T2, T3`
- [x] **T5** Nivel 3 sin escalar (R7). `~0.5 h` `← T4`
- [x] **T6** Una sola marca por SLA, que queda aunque después se responda o se cierre (R8, R11). `~1 h` `← T4`
- [x] **T7** Marcas en la consulta del ticket (R9). `~1 h` `← T4`
- [x] **T8** Vista de Operaciones `GET /tickets/vencidos` (R10). `~1 h` `← T7`
- [x] **T9** Proceso cada minuto (`app.verificador`) y servicio en Compose (R5). `~1.5 h` `← T4`
- [x] **T10** README, prueba de humo, tachar `[x] 6 · MDA-6` y tabla de trazabilidad para el PR. `~0.5 h` `← T5 a T9`
- [x] **T11** Bloqueo de fila al modificar un ticket: `verificar_vencidos` y las rutas de asignar, responder, cerrar y escalar (D11 del plan). `~1 h` `← T4`

## Trazabilidad criterio → test

| Criterio | Tests |
|---|---|
| R1 | `test_sla_vencido.py::test_r1_marca_la_primera_respuesta_vencida`<br>`test_sla_vencido.py::test_r1_marca_justo_en_el_vencimiento`<br>`test_sla_vencido.py::test_r1_no_marca_antes_del_vencimiento`<br>`test_sla_vencido.py::test_r1_marca_un_ticket_abierto_sin_responsable`<br>`test_sla_vencido.py::test_r1_no_marca_tickets_sin_vencimientos` |
| R2 | `test_sla_vencido.py::test_r2_marca_la_resolucion_vencida`<br>`test_sla_vencido.py::test_r2_si_vencen_los_dos_se_marcan_los_dos` |
| R3 | `test_sla_vencido.py::test_r3_respondido_antes_del_vencimiento_no_se_marca`<br>`test_sla_vencido.py::test_r3_una_respuesta_tardia_no_evita_la_marca`<br>`test_bloqueo_de_fila.py::test_r3_la_fecha_de_la_respuesta_es_la_del_pedido` |
| R4 | `test_sla_vencido.py::test_r4_cerrado_antes_del_vencimiento_no_se_marca`<br>`test_bloqueo_de_fila.py::test_r4_la_fecha_de_cierre_es_la_del_pedido` |
| R5 | `test_verificador.py::test_r5_el_intervalo_es_de_un_minuto`<br>`test_verificador.py::test_r5_el_proceso_marca_solo_sin_que_nadie_lo_pida`<br>`test_verificador.py::test_r5_una_pasada_que_falla_no_frena_el_proceso`<br>`test_verificador.py::test_r5_compose_levanta_el_verificador_sin_puertos` |
| R6 | `test_sla_vencido.py::test_r6_la_marca_escala_de_1_a_2`<br>`test_sla_vencido.py::test_r6_la_marca_escala_de_2_a_3`<br>`test_sla_vencido.py::test_r6_cada_sla_vencido_escala_una_vez`<br>`test_sla_vencido.py::test_r6_el_responsable_y_el_estado_no_cambian_al_escalar`<br>`test_bloqueo_de_fila.py::test_r6_verificar_vencidos_bloquea_los_tickets`<br>`test_bloqueo_de_fila.py::test_r6_la_pasada_solo_bloquea_los_tickets_que_va_a_marcar` |
| R7 | `test_sla_vencido.py::test_r7_en_nivel_3_se_marca_y_queda_en_nivel_3` |
| R8 | `test_sla_vencido.py::test_r8_verificar_de_nuevo_no_vuelve_a_marcar_ni_a_escalar`<br>`test_sla_vencido.py::test_r8_la_segunda_verificacion_no_registra_marcas_nuevas` |
| R9 | `test_vista_vencidos.py::test_r9_la_consulta_devuelve_las_marcas_con_sla_fecha_y_niveles`<br>`test_vista_vencidos.py::test_r9_un_ticket_sin_vencer_devuelve_marcas_vacias` |
| R10 | `test_vista_vencidos.py::test_r10_operaciones_ve_solo_los_tickets_marcados`<br>`test_vista_vencidos.py::test_r10_la_vista_muestra_cual_sla_vencio_en_cada_ticket`<br>`test_vista_vencidos.py::test_r10_sin_vencidos_la_vista_esta_vacia` |
| R11 | `test_sla_vencido.py::test_r11_la_marca_queda_aunque_despues_se_responda_y_se_cierre` |
