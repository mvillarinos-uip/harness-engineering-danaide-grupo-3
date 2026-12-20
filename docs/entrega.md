# Entrega del trabajo final · Grupo 3

Borrador que se completa mientras trabajamos, no la noche anterior. Entrega: viernes 8/1/2027, en la
carpeta del grupo. Se aprueba con el caso (MDA-6 del spec al merge), este documento y el checklist.

## Fork, PR e integrantes

- **Fork:** https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3
- **PR de MDA-6:** _(completar cuando se abra)_
- **Tabla de trazabilidad:** en la descripción del PR de MDA-6 y en `specs/006-sla-vencido/tasks.md`.
- **Checklist:** [`docs/checklist-harness-seguro.md`](checklist-harness-seguro.md), con su columna «Dónde está».
- **Integrantes** _(completar nombre y apellido)_:

| Integrante | Usuario de GitHub |
|---|---|
| | `mvillarinos-uip` (dueño del fork) |
| | `epaolini-uip` |
| | `lsuarez` / `lsuarez-uip` |
| Hernán Escudero | |
| Ramiro Savoie | |
| | `emmelit` |

### PR del recorrido

| PR | Qué entró |
|---|---|
| #1 | MDA-1: constitución, backlog y spec 001 |
| #2 | MDA-1: plan, tareas e implementación (T1 a T8) |
| #3 | Harness del grupo (clase 3): `AGENTS.md`, skills, subagente revisor |
| #4 | Gates del grupo (clase 4): CI, hooks, eval del spec, checklist |
| #5, #6 | MDA-2: spec, plan y tareas |
| #7, #8, #9 | Specs de MDA-3, MDA-4 y MDA-5 |
| _(pendiente)_ | Replanning hacia MDA-6 |
| _(pendiente)_ | MDA-2 implementación |
| _(pendiente)_ | MDA-3, MDA-4, MDA-5 y MDA-6 |

## Qué decidió el agente y qué decidimos nosotros

El agente propone; el equipo firma. Cada fila es una decisión que el agente tomó o dejó como
propuesta, y qué hicimos con ella.

### Backlog y replanning

| Tema | Qué propuso el agente | Qué decidimos | Dónde quedó |
|---|---|---|---|
| Orden del backlog | Ordenar por dependencias, no por número de Jira | Aceptado: 1, 2, 3, 4, 5, 6, 7 | `specs/backlog.md` (Por qué este orden) |
| Dependencia de MDA-5 | MDA-5 dependía solo de MDA-2 | La sumamos a MDA-3: no se escala un ticket cerrado | `specs/backlog.md`, revisión del spec 005 |
| Replanning hacia MDA-6 | _(completar con la propuesta del agente)_ | Diferir solo MDA-7; MDA-3 no se difiere porque los specs 004 y 005 la necesitan | `specs/backlog.md` (Replanning) |

### Specs

| Spec | Qué propuso o decidió el agente | Qué decidimos nosotros |
|---|---|---|
| 001 | Listado, límites de texto y normalización | Cerramos todas las preguntas: categorías y prioridades fijas en minúsculas, 100/100/1000 caracteres, sin filtros ni paginación, duplicados permitidos |
| 002 | Candidata a partir en asignar y responder; asignar a persona o equipo | Una sola fase; un responsable persona, reasignable; asignar pasa a «en curso»; solo el responsable responde |
| 003 | Preguntó si se reabre y si hace falta nota | No se reabre; nota de cierre obligatoria; cerrado rechaza respuestas y asignaciones |
| 004 | Dejó abierto horas hábiles o corridas, y la duración de cada SLA | Horas corridas, en UTC, desde la creación; alta 1 h / 8 h, media 4 h / 24 h, baja 8 h / 72 h. En la revisión, R5 admite tickets previos sin vencimientos (el agente lo había dejado solo como propuesta) |
| 005 | Escalar de a un nivel, sin bajar | Aceptado. En la revisión sumamos R9 (el nivel no cambia solo), que el agente no había escrito |
| 006 | _(completar: ¿qué pasa en nivel 3?, ¿una sola escalación por vencimiento?, ¿con qué hora marca si el proceso se cae?)_ | _(completar)_ |

### Plan y código

| Fase | Decisión del agente | Qué hicimos |
|---|---|---|
| MDA-2 | _(completar desde `specs/002-asignar-responder/plan.md`)_ | Segunda escucha: reforzamos tests y la nota de migración |
| MDA-6 | _(completar desde el plan: proceso por minuto o cálculo al consultar, cómo no escalar dos veces)_ | |

### Harness y gates

| Tema | Qué hizo el agente | Qué decidimos |
|---|---|---|
| Revisor | Subagente revisor en inglés | En español, con ids por fase |
| Token del MCP | Dentro del repo | Fuera del repo, en `~/.cursor/mcp.json` |
| gitleaks | `curl \| tar` | Versión fija con checksum verificado |
| Tests saltados | Regla en `AGENTS.md` | Además, hook `tests_sin_skip` con sus tests |
| Checklist | Afirmaba controles que no corrían | Lo dejamos con los límites reales y los pendientes con dueño |
| Trazabilidad | Vincula tests por número de criterio, no por fase | _(decidir: aceptar el límite o vincular por fase antes de tachar MDA-6)_ |
