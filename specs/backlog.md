# Backlog · Mesa de Ayuda

El setlist: el orden de los temas. Fases chicas, en orden de implementación. Cada una: una historia de Jira, un spec, un merge.

- [x] 1 · MDA-1 Crear y consultar tickets
  - Spec: [`001-tickets`](001-tickets/spec.md). El ticket nace con identificador, estado "abierto" y fecha de creación; sin nivel ni vencimientos.
- [x] 2 · MDA-2 Asignar y responder tickets
  - Spec: [`002-asignar-responder`](002-asignar-responder/spec.md). Un responsable por ticket (persona, nombre libre), reasignable; asignar pasa a "en curso"; solo el responsable responde.
  - Para el spec: ¿se asigna a una persona o a un equipo? ¿La categoría define el equipo? ¿Se puede reasignar? Candidata a partir en asignar y responder.
- [x] 3 · MDA-3 Cerrar tickets
  - Spec: [`003-cerrar-tickets`](003-cerrar-tickets/spec.md). Solo el responsable cierra un ticket en curso, con nota de cierre obligatoria; un ticket cerrado rechaza respuestas y asignaciones; no se reabre.
  - Para el spec: regla candidata, un ticket cerrado rechaza nuevas respuestas. ¿Se puede reabrir? ¿Hace falta una nota de cierre?
- [x] 4 · MDA-4 SLA por prioridad (vencimientos)
  - Spec: [`004-sla-vencimientos`](004-sla-vencimientos/spec.md). Horas corridas desde la creación: alta 1 h / 8 h, media 4 h / 24 h, baja 8 h / 72 h (primera respuesta / resolución). Solo fija y muestra los vencimientos; marcar lo vencido es MDA-6.
  - Para el spec: ¿SLA en horas hábiles o corridas? ¿Cuánto dura cada SLA por prioridad (baja, media, alta)? Candidata a partir en primera respuesta y resolución.
- [x] 5 · MDA-5 Escalar de nivel (1, 2 y 3)
  - Spec: [`005-escalar-nivel`](005-escalar-nivel/spec.md). Todo ticket nace en nivel 1 y sube de a uno hasta el 3, sin bajar; se escala un ticket abierto o en curso; el responsable queda igual.
  - Para el spec: ¿todo ticket nace en nivel 1? ¿Se escala de a un nivel? ¿Se puede bajar de nivel? ¿Quién escala?
- [x] 6 · MDA-6 SLA vencido: marcar y escalar ← la entrega del curso (8/1/2027)
  - Spec: [`006-sla-vencido`](006-sla-vencido/spec.md). El sistema marca solo el SLA vencido (primera respuesta o resolución), escala con la regla de MDA-5 y Operaciones ve los vencidos.
  - Para el spec: ¿cada vencimiento escala una sola vez aunque el chequeo se repita? ¿Qué pasa si el ticket ya está en nivel 3? Horas corridas, como fijó MDA-4.
- [ ] 7 · MDA-7 Reportes para operaciones
  - Diferida: MDA-6 no la necesita; lee niveles y SLA que dejan MDA-4, MDA-5 y MDA-6. Se retoma después de la entrega.
  - Para el spec: ¿"abiertos por nivel" es la foto de hoy o también historial? ¿El cumplimiento de SLA se mide sobre qué período? Candidata a partir en dos reportes.

## Por qué este orden

El número de la historia en Jira no es el orden de trabajo. Este orden sale de las dependencias:

- **1** va primero: todo lo demás opera sobre tickets que ya existen.
- **2** va antes que **3**: cerrar suma la regla de rechazar respuestas en tickets cerrados.
- **4** va después de **2** y **3**: los vencimientos se miden contra la primera respuesta y el cierre.
- **5** va después de **2** y **3**: escalar cambia quién atiende un ticket ya asignado y no aplica a uno cerrado. **4** y **5** no dependen entre sí.
- **6** necesita **4** y **5**: marca lo vencido y lo escala.
- **7** va último: lee niveles y SLA.

## Replanning hacia MDA-6 (2026-12-20)

La entrega es MDA-6 de punta a punta. Necesita tickets (MDA-1), vencimientos (MDA-4) y niveles (MDA-5); MDA-4 y MDA-5 a su vez miden contra la respuesta (MDA-2) y el cierre (MDA-3).

- **Tachada:** MDA-1 (merge y un test por criterio).
- **Siguiente:** MDA-2, ya implementada en su rama: se tacha cuando se mergee su PR, no antes.
- **En orden, sin cambios:** MDA-3, MDA-4, MDA-5 y MDA-6. MDA-3 no se difiere: es chica, su spec ya está revisado, y los specs 004 (R4) y 005 (R6, R9) tienen criterios sobre tickets cerrados que sin ella no se pueden probar.
- **Diferida:** MDA-7, con su línea de por qué.
- **Partidas:** ninguna. Nada se renumera.

## Cómo se usa

- Se tacha la casilla cuando se mergea la fase.
- El spec de la fase n vive en `specs/NNN-<slug>/`, con NNN el número de fase en tres dígitos. Se escribe cuando le toca, no antes.
- Entre fase y fase se revisa este archivo: qué tachar, reordenar o partir, y qué le faltó a la constitución. Si se parte una fase, cada parte conserva su MDA-n.
