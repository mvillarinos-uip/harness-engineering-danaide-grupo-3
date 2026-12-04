# Tareas · 001 Crear y consultar tickets (MDA-1)

Cada una: test, ver fallar, código, suite verde, commit (`MDA-1 T<n>: ...`).

- [x] **T1** Esqueleto del proyecto (`pyproject.toml` / `requirements.txt`, estructura `app/` y `tests/`, config `DATABASE_URL` por env, `.venv`) y `pytest` corriendo. `~1 h`
- [x] **T2** Modelo SQLAlchemy, tabla `tickets` (incluyendo `orden_creacion`) y esquemas Pydantic con normalización base. **CRÍTICA.** `~2 h` `← T1`
- [x] **T3** Crear ticket válido (`POST /tickets`) con normalización, `UUID4`, estado `"abierto"`, fecha UTC e ignorando campos del sistema (R1, R5, R6, R7). `~2 h` `← T2`
- [ ] **T4** Rechazos al crear: campos faltantes, vacíos, solo espacios, largos > 100/100/1000 y categoría/prioridad inválidas, verificando que no persiste (R2, R3, R4). `~1.5 h` `← T3`
- [ ] **T5** Consultar ticket por ID (`GET /tickets/{ticket_id}`), incluyendo ID inexistente y formato no-UUID (R8, R9). `~1 h` `← T3`
- [ ] **T6** Listar tickets (`GET /tickets`) del más reciente al más antiguo, desempate por orden de creación y listado vacío (R10, R11). `~1.5 h` `← T3`
- [ ] **T7** `Dockerfile` (Python 3.12), `docker-compose.yml` (API + PostgreSQL) y `.env.example` con prueba de humo documentada. `~1.5 h` `← T2`
- [ ] **T8** Tachar `[x] 1 · MDA-1` en `specs/backlog.md`, correr suite completa y preparar tabla de trazabilidad `R1..R11` para el PR. `~0.5 h` `← T4, T5, T6, T7`
