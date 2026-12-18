# AGENTS.md · Mesa de Ayuda

API de tickets de soporte con SLA por prioridad y escalamiento (FastAPI + PostgreSQL). Los acuerdos del proyecto (stack, calidad, datos, forma de trabajo) están en [`constitution.md`](constitution.md): leela antes de proponer cambios.

## Dónde está cada cosa

| Ruta | Qué es | Cuándo leerlo |
|------|--------|---------------|
| `specs/backlog.md` | Fases en orden, cada una con su historia `MDA-n` | Al empezar o cerrar una fase |
| `specs/NNN-<slug>/spec.md` | Spec de la fase: criterios `R<n>` | Antes de tocar código |
| `specs/NNN-<slug>/plan.md`, `tasks.md` | Decisiones y tareas de la fase | Al implementar una tarea |
| `app/`, `tests/` | API FastAPI y sus tests | Al implementar |
| `docker-compose.yml`, `.env.example` | API + PostgreSQL | Al probar con Docker |
| `.cursor/skills/`, `.cursor/agents/` | `/siguiente-fase`, `/cerrar-fase` y el `revisor` | Al abrir o cerrar una fase |
| `docs/mcp-github.md` | Leer historias por MCP (opcional) | Solo si se conecta el MCP |

## Cómo se corre

En Linux o macOS, el Python del entorno es `.venv/bin/python`.

- Entorno: `python -m venv .venv`, luego `.venv/Scripts/python -m pip install -r requirements.txt`.
- Tests (SQLite en memoria): `.venv/Scripts/python -m pytest -q`.
- App sin Docker: `.venv/Scripts/python -m uvicorn app.main:app --reload`; sin `DATABASE_URL` usa SQLite local.
- App con Docker: copiar `.env.example` a `.env`, definir `POSTGRES_PASSWORD` y correr `docker compose up --build -d`.
- Lint: todavía no hay; la constitución (Calidad) no acordó gates automáticos.

## Cómo trabajamos

- Una rama por fase: `MDA-n-<slug>`. Un commit por tarea: `MDA-n T<k>: <qué>`.
- Un test por criterio, con su id: `test_r<n>_<qué verifica>`. Se escribe primero y se ve fallar antes del código.
- PR al `main` del fork del grupo: `gh pr create --repo <usuario>/<fork> --base main`, con la tabla criterio → test, revisado por otra persona.
- Fase nueva: `/siguiente-fase`. Fase terminada: `/cerrar-fase`. Antes de abrir el PR: subagente `revisor`.
- Si el spec o el plan no alcanzan para decidir, preguntá: no inventes.

## Qué no se toca

- `main`: sin push directo ni forzado. Todo entra por PR.
- Los tests no se modifican para que pasen ni se saltean (`skip`).
- El spec y el plan no cambian sin el OK del equipo: proponé el diff y esperá.
- Nada que el spec no pida: ni paginación, ni borrado, ni autenticación.
