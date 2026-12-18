# Spec 004 · SLA por prioridad (vencimientos)

- **Historia de Jira:** MDA-4 · SLA por prioridad: vencimientos de primera respuesta y de resolución
- **Fase:** 4 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Producto promete tiempos distintos según la prioridad, pero hoy un ticket no dice hasta cuándo debe recibir su primera respuesta ni hasta cuándo debe estar resuelto. Sin esas fechas límite, soporte atiende a ojo, MDA-6 no puede detectar un SLA vencido y MDA-7 no puede medir cumplimiento.

Esta fase fija, al crear el ticket, los dos vencimientos que corresponden a su prioridad, y los muestra. No marca nada como vencido (MDA-6) ni reporta cumplimiento (MDA-7): solo deja escritas las dos fechas contra las que esas fases van a medir.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como agente de soporte, quiero ver hasta cuándo un ticket debe recibir su primera respuesta, para atender primero lo que vence antes.
- **H2.** Como agente de soporte, quiero ver hasta cuándo un ticket debe estar resuelto, para planificar mi trabajo.
- **H3.** Como persona de producto, quiero que los plazos dependan de la prioridad del ticket, para que lo urgente se atienda antes.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **Vencimiento de primera respuesta:** la fecha y hora límite para dar la primera respuesta al ticket.
- **Vencimiento de resolución:** la fecha y hora límite para cerrar el ticket.
- **Horas corridas:** se cuentan las 24 horas de todos los días, sin calendario ni feriados. Los plazos se cuentan desde la fecha y hora de creación del ticket.
- **Plazos por prioridad** (valores sintéticos acordados para el caso):

| Prioridad | Primera respuesta | Resolución |
|---|---|---|
| alta | 1 hora | 8 horas |
| media | 4 horas | 24 horas |
| baja | 8 horas | 72 horas |

### Fijar los vencimientos

- **R1.** CUANDO se crea un ticket, el sistema DEBE fijar su vencimiento de primera respuesta sumando, a su fecha y hora de creación, el plazo de primera respuesta de su prioridad.
- **R2.** CUANDO se crea un ticket, el sistema DEBE fijar su vencimiento de resolución sumando, a su fecha y hora de creación, el plazo de resolución de su prioridad.
- **R3.** El sistema DEBE expresar los dos vencimientos en UTC.
- **R4.** CUANDO un ticket se asigna, se reasigna, recibe una respuesta o se cierra, el sistema DEBE dejar sin cambios sus dos vencimientos.

### Consultar

- **R5.** CUANDO se crea o se consulta un ticket, el sistema DEBE devolverlo con sus dos vencimientos (o su ausencia, si el ticket se creó antes de esta fase).

## Fuera de alcance

Lo que este tema no toca:

- Marcar un ticket como vencido y escalarlo (MDA-6).
- Medir o reportar cumplimiento (MDA-7). La fecha de la primera respuesta (MDA-2) y la del cierre (MDA-3) ya quedan registradas; compararlas con los vencimientos es de MDA-6 y MDA-7.
- Horas hábiles, calendario y feriados: los plazos se cuentan en horas corridas.
- Plazos configurables o distintos por categoría: son los de la tabla.
- Pausar o extender un plazo.
- Recalcular vencimientos: la prioridad no se puede editar (spec 001), así que los vencimientos se fijan una sola vez, al crear el ticket.
- Niveles y escalamiento (MDA-5): escalar no cambia los vencimientos.
- Autenticación y roles (constitución).

## Preguntas abiertas

- Los tickets creados antes de esta fase (datos sintéticos de MDA-1 y MDA-2): ¿quedan sin vencimientos o se calculan con su fecha de creación? Propuesta: quedan sin vencimientos (R5 ya admite su ausencia); calcularlos los marcaría como vencidos de golpe cuando llegue MDA-6, que junto con MDA-7 tendría que ignorar los tickets sin vencimientos. Si el equipo prefiere calcularlos, cambia R5.
- ¿El listado de tickets muestra los dos vencimientos? Propuesta: sí; se confirma en el plan.

Decisiones acordadas en la entrevista: plazos en horas corridas, contados desde la creación y en UTC; alta 1 h / 8 h, media 4 h / 24 h y baja 8 h / 72 h (primera respuesta / resolución); esta fase solo fija y muestra los vencimientos; una sola fase, sin partir en primera respuesta y resolución.
