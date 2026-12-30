# Entrega del trabajo final · Grupo 3

Borrador que se completa mientras trabajamos, no la noche anterior. Entrega: viernes 8/1/2027, en la
carpeta del grupo. Se aprueba con el 75% de asistencia, el caso (MDA-6 del spec al merge), este
documento y el checklist.

## Fork, PR e integrantes

- **Fork:** https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3
- **PR de MDA-6:** [#15](https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3/pull/15), con la tabla. Se aprobó sin comentarios y se mergeó el 29/12, pero en su rama base, no en `main`: llega a `main` con [#21](https://github.com/mvillarinos-uip/harness-engineering-danaide-grupo-3/pull/21).
- **Tabla de trazabilidad:** en la descripción de #15 y de #21, y en `specs/006-sla-vencido/tasks.md`.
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
| #13, #14, #15 | MDA-4, MDA-5 y MDA-6, encadenados sobre #12. De #12 a #15, cada PR apuntaba a la rama de la fase anterior (#12, a la de #10): el 29/12 se aprobaron y se mergearon, pero en esas ramas, no en `main` |
| #16 | Prueba de que un gate en rojo frena el merge (sigue abierto; se cierra sin mergear) |
| #17 | Trazabilidad por fase: el gate lee la tabla criterio → test de `tasks.md` |
| #18 | Eval de specs con Inspect (clase 5): el kit y `-T reglas=grupo` para medir nuestra skill |
| #19 | Constitución: los gates del CI son obligatorios para mergear |
| #20 | Permisos en Claude Code: los mismos hooks de Cursor desde `.claude/` |
| #21 | MDA-3 a MDA-6 llegan a `main`: trae lo que #12 a #15 dejaron en sus ramas base |

## Qué decidió el agente y qué decidimos nosotros

El agente propone; el equipo firma. Cada fila es una decisión que el agente tomó o dejó como
propuesta, y qué hicimos con ella.

### Backlog y replanning

| Tema | Qué propuso el agente | Qué decidimos | Dónde quedó |
|---|---|---|---|
| Orden del backlog | Ordenar por dependencias, no por número de Jira | Aceptado: 1, 2, 3, 4, 5, 6, 7 | `specs/backlog.md` (Por qué este orden) |
| Dependencia de MDA-5 | MDA-5 dependía solo de MDA-2 | La sumamos a MDA-3: no se escala un ticket cerrado | `specs/backlog.md`, revisión del spec 005 |
| Replanning hacia MDA-6 | Dos caminos: orden actual difiriendo MDA-7, o diferir también MDA-3 recortando criterios de 004 y 005. Recomendó el primero | Orden actual, solo MDA-7 diferida | `specs/backlog.md` (Replanning) |

### Specs

| Spec | Qué propuso o decidió el agente | Qué decidimos nosotros |
|---|---|---|
| 001 | Listado, límites de texto y normalización | Cerramos todas las preguntas: categorías y prioridades fijas en minúsculas, 100/100/1000 caracteres, sin filtros ni paginación, duplicados permitidos |
| 002 | Candidata a partir en asignar y responder; asignar a persona o equipo | Una sola fase; un responsable persona, reasignable; asignar pasa a «en curso»; solo el responsable responde |
| 003 | Preguntó si se reabre y si hace falta nota | No se reabre; nota de cierre obligatoria; cerrado rechaza respuestas y asignaciones |
| 004 | Dejó abierto horas hábiles o corridas, y la duración de cada SLA | Horas corridas, en UTC, desde la creación; alta 1 h / 8 h, media 4 h / 24 h, baja 8 h / 72 h. En la revisión, R5 admite tickets previos sin vencimientos (el agente lo había dejado solo como propuesta) |
| 005 | Escalar de a un nivel, sin bajar | Aceptado. En la revisión sumamos R9 (el nivel no cambia solo), que el agente no había escrito |
| 006 | Borrador con R7 «en nivel 3 se queda en 3», que nadie había pedido; R6 sin decir cuántas veces escala un ticket con los dos SLA vencidos; hora de la marca = hora de la detección | Firmamos R7: en nivel 3 queda marcado, sin otro escalamiento, y Operaciones lo ve en la vista de vencidos. Decidimos que sube un nivel por cada SLA vencido (R6). Las horas corridas ya venían de MDA-4. Hora de la marca: el código y un test usan la hora de la detección, pero el spec la sigue dejando en Preguntas abiertas, y #15 se aprobó así _(firmarla en el spec con un PR)_ |

### Plan y código

| Fase | Decisión del agente | Qué hicimos |
|---|---|---|
| MDA-2 | Responsable como columna nueva en `tickets` y respuestas en una tabla aparte; cambio de esquema sin migraciones, con nota de `ALTER TABLE`; `409` (no `403`) si no hay responsable o si responde otra persona; tests en archivos propios, porque el gate vincula por número y no por fase; dos tests de MDA-1 actualizados en un commit aparte | Segunda escucha: reforzamos tests y la nota de migración. #10 se aprobó y se mergeó el 29/12, sin comentarios en la revisión _(confirmar si esa aprobación firma D10 a D12 y los tres puntos que el plan pedía antes de implementar)_ |
| MDA-3 a MDA-5 | Cada cambio de esquema sin migraciones, con nota de `ALTER TABLE` en el README; tests de fases anteriores actualizados en commits aparte | #12, #13 y #14 se aprobaron el 29/12, sin comentarios en la revisión, y llegan a `main` con #21 _(confirmar si esas aprobaciones firman D10 y D11 de MDA-3, D4 de MDA-4 y D6 y D8 a D10 de MDA-5. D9 de MDA-3 y D6 de MDA-4 también figuran como pendientes en los planes, pero ya las decidió la revisión de los specs. No quedó registrada la prueba de humo con PostgreSQL de MDA-3 a MDA-5)_ |
| MDA-6 | Proceso aparte cada minuto (no calcular al consultar, no dentro de la API); tabla `marcas_sla` única por ticket y SLA para no escalar dos veces; reusar `escalar()` de MDA-5 | #15 se aprobó el 29/12, sin comentarios en la revisión, y llega a `main` con #21 _(siguen sin confirmar la hora de la marca, la prueba de humo con PostgreSQL y los escalamientos en paralelo sin bloqueo de fila)_ |

### Harness y gates

| Tema | Qué hizo el agente | Qué decidimos |
|---|---|---|
| Revisor | Subagente revisor en inglés | En español, con ids por fase |
| Token del MCP | Dentro del repo | Fuera del repo, en `~/.cursor/mcp.json` |
| gitleaks | `curl \| tar` | Versión fija con checksum verificado |
| Tests saltados | Regla en `AGENTS.md` | Además, hook `tests_sin_skip` con sus tests |
| Checklist | Afirmaba controles que no corrían | Lo dejamos con los límites reales y los pendientes con dueño |
| Trazabilidad | Vincula tests por número de criterio, no por fase | Vincular por fase: #17, aprobado y mergeado el 29/12. El gate lee la tabla de `tasks.md` (las seis fases la tienen) y, sin tabla, vincula por número y avisa |
| Gates en la constitución | Agregó los gates sin cambiar la línea que decía que no había gates acordados | #19 cambia esa línea; se aprobó y se mergeó el 29/12 |
| Claude Code | Los hooks frenaban solo a Cursor | #20, aprobado y mergeado el 29/12: `.claude/settings.json` corre los mismos hooks (también en los worktrees de Claude Code) y suma reglas deny en Bash y PowerShell. Se probó con eventos sintéticos, no dentro de Claude Code _(las tres pruebas a mano que pide #20 no quedaron registradas: hacerlas antes de la entrega)_ |
| Eval con Inspect (clase 5) | Trajo el kit sin cambios y sumó `-T reglas=grupo` con las reglas de nuestra skill `siguiente-fase` | #18. Corrida del 30/12/2026 sobre MDA-6, dos veces con cada skill: escribe Gemini 3.8 Flash y juzga Gemini 3.6 Flash. **No escribe peor en ningún rubro, pero tampoco se puede decir que escriba mejor.** La nuestra sacó la nota máxima las dos veces: juez 5/5 y forma 100. La del kit sacó juez 5 y forma 80 la primera vez, y juez 4,5 y forma 100 la segunda. El 80 es de formato: ese spec tenía las cinco secciones, pero con `#`, y la eval de forma pide `##` (nuestras reglas traen el esqueleto con `##`). El 4,5 es en «preguntas»: no preguntó si el SLA cuenta horas hábiles, y ese rubro favorece a nuestra adaptación (#18 lo avisa). El juez le puso 5/5 a tres de los cuatro specs: distingue poco. _(Subir los dos `.eval` de `logs/` a la carpeta del grupo)_ |
