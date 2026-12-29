# Tareas · 001 Crear y consultar tickets (MDA-1)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-1 T<n>: ...`).

- [x] **T1** Esqueleto del proyecto (`pyproject.toml` / `requirements.txt`, estructura `app/` y `tests/`, config `DATABASE_URL` por env, `.venv`) y `pytest` corriendo. `~1 h`
- [x] **T2** Modelo SQLAlchemy, tabla `tickets` (incluyendo `orden_creacion`) y esquemas Pydantic con normalización base. **CRÍTICA.** `~2 h` `← T1`
- [x] **T3** Crear ticket válido (`POST /tickets`) con normalización, `UUID4`, estado `"abierto"`, fecha UTC e ignorando campos del sistema (R1, R5, R6, R7). `~2 h` `← T2`
- [x] **T4** Rechazos al crear: campos faltantes, vacíos, solo espacios, largos > 100/100/1000 y categoría/prioridad inválidas, verificando que no persiste (R2, R3, R4). `~1.5 h` `← T3`
- [x] **T5** Consultar ticket por ID (`GET /tickets/{ticket_id}`), incluyendo ID inexistente y formato no-UUID (R8, R9). `~1 h` `← T3`
- [x] **T6** Listar tickets (`GET /tickets`) del más reciente al más antiguo, desempate por orden de creación y listado vacío (R10, R11). `~1.5 h` `← T3`
- [x] **T7** `Dockerfile` (Python 3.12), `docker-compose.yml` (API + PostgreSQL) y `.env.example` con prueba de humo documentada. `~1.5 h` `← T2`
- [x] **T8** Tachar `[x] 1 · MDA-1` en `specs/backlog.md`, correr suite completa y preparar tabla de trazabilidad `R1..R11` para el PR. `~0.5 h` `← T4, T5, T6, T7`

## Trazabilidad criterio → test

La tabla del PR #2, con el formato que lee `gates/trazabilidad.py` (`archivo::test`, desde `tests/`).

| Criterio | Tests |
|---|---|
| R1 | `test_crear_ticket.py::test_r1_crear_ticket_valido_devuelve_datos_normalizados` |
| R2 | `test_rechazo_ticket.py::test_r2_rechaza_creacion_si_falta_un_dato_obligatorio`<br>`test_rechazo_ticket.py::test_r2_rechaza_texto_vacio_o_solo_espacios`<br>`test_rechazo_ticket.py::test_r2_rechaza_texto_que_supera_el_largo_maximo`<br>`test_rechazo_ticket.py::test_r2_acepta_texto_justo_en_el_largo_maximo`<br>`test_rechazo_ticket.py::test_r2_no_cuenta_los_espacios_de_los_extremos_para_el_largo` |
| R3 | `test_rechazo_ticket.py::test_r3_rechaza_categoria_fuera_de_las_permitidas`<br>`test_rechazo_ticket.py::test_r3_rechaza_prioridad_fuera_de_las_permitidas` |
| R4 | `test_rechazo_ticket.py::test_r4_informa_todos_los_datos_faltantes_o_invalidos` |
| R5 | `test_crear_ticket.py::test_r5_cada_ticket_recibe_un_uuid4_distinto`<br>`test_crear_ticket.py::test_r5_r6_r7_ignora_campos_que_asigna_el_sistema` |
| R6 | `test_crear_ticket.py::test_r6_ticket_nuevo_queda_abierto` |
| R7 | `test_crear_ticket.py::test_r7_fecha_de_creacion_es_utc_y_actual` |
| R8 | `test_consultar_ticket.py::test_r8_consultar_ticket_existente_devuelve_todos_sus_datos` |
| R9 | `test_consultar_ticket.py::test_r9_id_inexistente_informa_que_el_ticket_no_existe`<br>`test_consultar_ticket.py::test_r9_formato_no_uuid_informa_que_el_ticket_no_existe` |
| R10 | `test_listar_tickets.py::test_r10_listado_va_del_mas_reciente_al_mas_antiguo`<br>`test_listar_tickets.py::test_r10_empate_de_fecha_se_ordena_del_ultimo_creado_al_primero` |
| R11 | `test_listar_tickets.py::test_r11_sin_tickets_devuelve_listado_vacio` |
