# Entrega del trabajo final · Grupo 3

Borrador que se completa mientras trabajamos, no la noche anterior. Entrega: viernes 8/1/2027, en la
carpeta del grupo. Se aprueba con el caso (MDA-6 del spec al merge), este documento y el checklist.

## Fork, PR e integrantes

- **Fork:** https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3
- **PR de MDA-6:** [#15](https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3/pull/15)
- **Tabla de trazabilidad:** en la descripción del PR de MDA-6 y en `specs/006-sla-vencido/tasks.md`.
- **Checklist:** [`docs/checklist-harness-seguro.md`](checklist-harness-seguro.md), con su columna «Dónde está».
- **Integrantes:**

| Integrante |
|---|
| Lucas Suárez |
| Manuel Villarinos (dueño del fork) |
| Joan Manuel Defelippe |
| Melina Litvin |
| Ezequiel Paolini |

### PR del recorrido

| PR | Qué entró |
|---|---|
| #1 | MDA-1: constitución, backlog y spec 001 |
| #2 | MDA-1: plan, tareas e implementación (T1 a T8) |
| #3 | Harness del grupo (clase 3): `AGENTS.md`, skills, subagente revisor |
| #4 | Gates del grupo (clase 4): CI, hooks, eval del spec, checklist |
| #5, #6 | MDA-2: spec, plan y tareas |
| #7, #8, #9 | Specs de MDA-3, MDA-4 y MDA-5 |
| #10 | MDA-2: implementación |
| #11 | Replanning hacia MDA-6 y este documento |
| #12 | MDA-3: plan, tareas e implementación |
| #13, #14, #15 | MDA-4, MDA-5 y MDA-6, encadenados sobre #12 |

## Qué decidió el agente y qué decidimos nosotros

El agente propone; el equipo firma. Cada fila es una decisión que el agente tomó o dejó como
propuesta, y qué hicimos con ella.

### Backlog y replanning

| Tema | Qué propuso el agente | Qué decidimos | Dónde quedó |
|---|---|---|---|
| Orden del backlog | Ordenar por dependencias, no por número de Jira | Aceptado: 1, 2, 3, 4, 5, 6, 7 | `specs/backlog.md` (Por qué este orden) |
| Dependencia de MDA-5 | MDA-5 dependía solo de  | La sumamos a MDA-3: no se escala un ticket cerrado | `specs/backlog.md`, revisión del spec 005 |
| Replanning hacia MDA-6 | Dos caminos: orden actual difiriendo MDA-7, o diferir también MDA-3 recortando criterios de 004 y 005. Recomendó el primero | Orden actual, solo MDA-7 diferida | `specs/backlog.md` (Replanning) |

### Specs

| Spec | Qué propuso o decidió el agente | Qué decidimos nosotros |
|---|---|---|
| 001 | Listado, límites de texto y normalización | Cerramos todas las preguntas: categorías y prioridades fijas en minúsculas, 100/100/1000 caracteres, sin filtros ni paginación, duplicados permitidos |
| 002 | Candidata a partir en asignar y responder; asignar a persona o equipo | Una sola fase; un responsable persona, reasignable; asignar pasa a «en curso»; solo el responsable responde |
| 003 | Preguntó si se reabre y si hace falta nota | No se reabre; nota de cierre obligatoria; cerrado rechaza respuestas y asignaciones |
| 004 | Dejó abierto horas hábiles o corridas, y la duración de cada SLA | Horas corridas, en UTC, desde la creación; alta 1 h / 8 h, media 4 h / 24 h, baja 8 h / 72 h. En la revisión, R5 admite tickets previos sin vencimientos (el agente lo había dejado solo como propuesta) |
| 005 | Escalar de a un nivel, sin bajar | Aceptado. En la revisión sumamos R9 (el nivel no cambia solo), que el agente no había escrito |
| 006 | Borrador con R7 «en nivel 3 se queda en 3», que nadie había pedido; R6 sin decir cuántas veces escala un ticket con los dos SLA vencidos; hora de la marca = hora de la detección | Firmamos R7: en nivel 3 queda marcado, sin otro escalamiento, y Operaciones lo ve en la vista de vencidos. Decidimos que sube un nivel por cada SLA vencido (R6). Las horas corridas ya venían de MDA-4. _(Confirmar: hora de la marca)_ |

### Plan y código

| Fase | Decisión del agente | Qué hicimos |
|---|---|---|
| MDA-2 | Responsable como columna nueva en `tickets` y respuestas en una tabla aparte; cambio de esquema sin migraciones, con nota de `ALTER TABLE`; `409` (no `403`) si no hay responsable o si responde otra persona; tests en archivos propios, porque el gate vincula por número y no por fase; dos tests de MDA-1 actualizados en un commit aparte | Segunda escucha: reforzamos tests y la nota de migración |
| MDA-3 a MDA-5 | Cada cambio de esquema sin migraciones, con nota de `ALTER TABLE` en el README; tests de fases anteriores actualizados en commits aparte | _(confirmar en la revisión de los PR)_ |
| MDA-6 | Proceso aparte cada minuto (no calcular al consultar, no dentro de la API); tabla `marcas_sla` única por ticket y SLA para no escalar dos veces; reusar `escalar()` de MDA-5 | _(confirmar en la revisión del PR)_ |

### Harness y gates

| Tema | Qué hizo el agente | Qué decidimos |
|---|---|---|
| Revisor | Subagente revisor en inglés | En español, con ids por fase |
| Token del MCP | Dentro del repo | Fuera del repo, en `~/.cursor/mcp.json` |
| gitleaks | `curl \| tar` | Versión fija con checksum verificado |
| Tests saltados | Regla en `AGENTS.md` | Además, hook `tests_sin_skip` con sus tests |
| Checklist | Afirmaba controles que no corrían | Lo dejamos con los límites reales y los pendientes con dueño |
| Trazabilidad | Vincula tests por número de criterio, no por fase | _(decidir: aceptar el límite o vincular por fase antes de tachar MDA-6)_ |
