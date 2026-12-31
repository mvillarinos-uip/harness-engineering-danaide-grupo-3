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
| `.cursor/hooks/`, `.cursorignore`, `.claude/` | Frenos del agente: comandos, lectura de secretos, spec primero, tests sin skip. Claude Code corre los mismos hooks desde `.claude/settings.json` | Si un hook frena una acción |
| `.github/workflows/gates.yml`, `gates/`, `evals/` | Gates del CI: trazabilidad, eval del spec, secretos, lint y tests, y prueba de humo con PostgreSQL | Si un check del PR da rojo |
| `evals/inspect_spec.py`, `docs/kit-clase-05.md` | Eval de specs con Inspect: un modelo escribe y un juez lo puntúa; `-T reglas=grupo` mide nuestra skill contra la del kit. A mano, no en el CI | Al cambiar la skill de specs o el modelo |
| `docs/checklist-harness-seguro.md` | Controles de seguridad del harness y dónde está cada uno | Al tocar permisos, hooks o el CI |
| `docs/mcp-github.md` | Leer historias por MCP (opcional) | Solo si se conecta el MCP |

## Cómo se corre

En Linux o macOS, el Python del entorno es `.venv/bin/python`.

- Entorno: `python -m venv .venv`, luego `.venv/Scripts/python -m pip install -r requirements.txt`.
- Tests (SQLite en memoria): `.venv/Scripts/python -m pytest -q`.
- App sin Docker: `.venv/Scripts/python -m uvicorn app.main:app --reload`; sin `DATABASE_URL` usa SQLite local.
- App con Docker: copiar `.env.example` a `.env`, definir `POSTGRES_PASSWORD` y correr `docker compose up --build -d`. Con los servicios levantados, `python gates/humo.py` corre la prueba de humo (crea tickets de prueba).
- Lint: `.venv/Scripts/python -m pip install ruff`, luego `.venv/Scripts/python -m ruff check --select E,F,W --ignore E501 .` (las mismas reglas que el CI).
- Tests del harness (hooks, gates y eval; el CI no los corre): `.venv/Scripts/python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests .claude/hooks/tests`.
- Claude Code se abre en la raíz del repo: lee `.claude/settings.json` (hooks y reglas deny) solo de la carpeta donde arranca la sesión. Abierto en una subcarpeta, no corre ninguno de los dos.

## Cómo trabajamos

- Una rama por fase: `MDA-n-<slug>`. Un commit por tarea: `MDA-n T<k>: <qué>`.
- Un test por criterio, con su id: `test_r<n>_<qué verifica>`. Se escribe primero y se ve fallar antes del código.
- PR al `main` del fork del grupo: `gh pr create --repo <usuario>/<fork> --base main`, con la tabla criterio → test, revisado por otra persona.
- Fase nueva: `/siguiente-fase`. Fase terminada: `/cerrar-fase`. Antes de abrir el PR: subagente `revisor`.
- Un check del CI en rojo es un hallazgo: se arregla. Si el que está mal es el gate, se anota en el PR y el gate se corrige en un PR propio, con acuerdo del equipo. No se desactiva el gate. Una fase con criterios sin test no se cierra (`/cerrar-fase`).
- Si el spec o el plan no alcanzan para decidir, preguntá: no inventes.

## Qué no se toca

- `main`: sin push directo ni forzado. Todo entra por PR.
- Los tests no se modifican para que pasen ni se saltean (`skip`, `xfail`). El hook `tests_sin_skip` frena los casos habituales en Cursor y en Claude Code; la regla rige igual donde no llega.
- El spec y el plan no cambian sin el OK del equipo: proponé el diff y esperá.
- Nada que el spec no pida: ni paginación, ni borrado, ni autenticación.
- `.env` y claves: no se leen ni se editan. Los hooks `comandos` y `contexto` frenan los casos habituales en Cursor y en Claude Code, no todas las variantes. El `.env` lo copia una persona.
