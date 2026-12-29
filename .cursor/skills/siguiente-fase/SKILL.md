---
name: siguiente-fase
description: Arranca la próxima fase del backlog. Toma la primera casilla sin marcar de specs/backlog.md, crea la rama de la fase, entrevista al equipo y escribe specs/NNN-<slug>/spec.md con criterios EARS. Usar cuando el equipo pide "¿qué sigue?", "arrancá la próxima fase" o "spec de la fase siguiente".
disable-model-invocation: true
---

# Siguiente fase

Arranca una fase nueva, del backlog al spec. **No planifica ni escribe código**: termina cuando el
spec está escrito y el equipo lo revisó.

> Ajustada al repo del grupo: specs en `specs/NNN-<slug>/spec.md`, ramas `MDA-n-<slug>` y criterios
> en español (CUANDO / MIENTRAS / DONDE / SI... ENTONCES... el sistema DEBE), con el mismo formato
> que `specs/001-tickets/spec.md`. Si algo cambia, se cambia este archivo, no el pedido al agente.
> Las reglas de escritura (pasos 5 a 7 y «Tamaño») tienen una copia en `evals/inspect_spec.py`
> (`REGLAS_GRUPO`) para medirlas con Inspect: si cambian, se actualiza también.

## Pasos

1. **Fase.** Leer `specs/backlog.md`. La fase es la primera casilla sin marcar (`- [ ]`). Anotar su
   historia `MDA-n` y su título. Si la fase anterior tiene una rama abierta sin mergear, avisar y
   frenar.
2. **Historia.** Leer la historia `MDA-n`:
   - si está conectado el MCP de GitHub, leer el issue cuyo título empieza con `MDA-n`;
   - si no, leer la sección «Historias cargadas en Jira» del `README.md`. Es lo habitual: el fork del
     grupo no tiene Issues habilitados.
3. **Rama.** Desde la rama base del grupo (normalmente `main`, actualizada con `git pull`):
   `git switch -c MDA-n-<slug>` (slug corto en minúsculas, con guiones). Si no está claro cuál es la
   rama base, preguntar.
4. **Contexto.** Leer `constitution.md` y los specs de las fases ya cerradas, para no repetir lo que
   ya está acordado ni contradecirlo.
5. **Entrevista.** Hacer **una pregunta por vez**, como máximo cinco, solo sobre lo que la historia
   no resuelve. Partir de las notas «Para el spec» de la fase en `specs/backlog.md` y de las
   «Preguntas abiertas» de los specs anteriores. Las preguntas de stack van a la constitución y las
   de diseño técnico van al plan: no se preguntan acá.
6. **Spec.** Escribir `specs/NNN-<slug>/spec.md` (NNN = siguiente número libre en `specs/`) con
   esta estructura:

   ```markdown
   # Spec NNN · <título>

   - **Historia de Jira:** MDA-n · <título>
   - **Fase:** <n> de [`specs/backlog.md`](../backlog.md)
   - **Constitución:** [`constitution.md`](../../constitution.md)

   ## Contexto y problema
   ## Historias
   ## Criterios de aceptación
   - **R1.** CUANDO <evento>, el sistema DEBE <respuesta>.
   ## Fuera de alcance
   ## Preguntas abiertas
   ```

   Las primeras cinco líneas del archivo tienen que nombrar la historia `MDA-n`: el hook
   `spec_primero` y `/cerrar-fase` identifican así el spec de la fase. Un solo «DEBE» por criterio.
   Ids `R1`, `R2`, ... correlativos y estables. Si un criterio no se puede testear, reescribirlo o
   pasarlo a «Preguntas abiertas». Sin decisiones de stack: eso va en el plan.
7. **Backlog.** Debajo de la línea de la fase en `specs/backlog.md`, sumar
   ``- Spec: [`NNN-<slug>`](NNN-<slug>/spec.md).`` y pasar a «Preguntas abiertas» del spec lo que siga
   sin respuesta de las notas «Para el spec». No marcar la casilla: eso lo hace `cerrar-fase`.
8. **Cierre.** Mostrar el spec y la lista de preguntas abiertas. Commit
   `MDA-n: spec de <título>` y **frenar**. El plan arranca cuando una persona del equipo aprueba el
   spec.

## Tamaño

Si el spec pasa de unos 12 criterios, proponer partir la fase en dos y anotar la segunda en el
backlog, debajo de la actual.
