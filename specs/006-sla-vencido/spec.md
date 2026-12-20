# Spec 006 · SLA vencido: marcar y escalar

- **Historia de Jira:** MDA-6 · SLA vencido: marcar el ticket y escalarlo
- **Fase:** 6 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Con MDA-4 cada ticket sabe hasta cuándo debe recibir su primera respuesta y hasta cuándo debe estar resuelto, y con MDA-5 se puede subir de nivel. Pero si un plazo pasa, nadie se entera: el ticket sigue igual y nadie con más capacidad lo toma. Esta fase hace que el sistema, solo, detecte el SLA vencido, deje la marca en el ticket y lo escale al nivel siguiente, y que Operaciones pueda ver qué tickets vencieron y cuál de sus SLA.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como persona de producto, quiero que un ticket con el SLA vencido se escale solo, para que lo tome alguien con más capacidad sin esperar a que alguien lo note.
- **H2.** Como agente de soporte, quiero ver en el ticket qué SLA venció y cuándo, para saber por qué cambió de nivel.
- **H3.** Como persona de operaciones, quiero ver los tickets con algún SLA vencido y cuál, para seguirlos.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **SLA de primera respuesta vencido:** llegó el vencimiento de primera respuesta (spec 004) y el ticket no tenía ninguna respuesta registrada (spec 002) a esa fecha y hora.
- **SLA de resolución vencido:** llegó el vencimiento de resolución y el ticket no estaba cerrado (spec 003) a esa fecha y hora.
- **Marca:** constancia en el ticket de qué SLA venció, la fecha y hora en que se marcó (UTC) y los niveles antes y después de la marca. Un ticket puede tener hasta dos marcas, una por SLA.
- **Ticket verificable:** no cerrado y con vencimientos. Los tickets creados antes de MDA-4 no tienen vencimientos (spec 004, R5) y no se marcan.
- Los plazos se cuentan en horas corridas, como fija el spec 004.

### Marcar

- **R1.** CUANDO vence el SLA de primera respuesta de un ticket verificable, el sistema DEBE marcarlo con ese SLA vencido.
- **R2.** CUANDO vence el SLA de resolución de un ticket verificable, el sistema DEBE marcarlo con ese SLA vencido.
- **R3.** SI un ticket recibió su primera respuesta antes de su vencimiento, ENTONCES el sistema DEBE dejarlo sin marca de primera respuesta.
- **R4.** SI un ticket se cerró antes de su vencimiento de resolución, ENTONCES el sistema DEBE dejarlo sin marca de resolución.
- **R5.** El sistema DEBE marcar el SLA vencido dentro del minuto siguiente a su vencimiento, sin que nadie lo pida.

### Escalar

- **R6.** CUANDO un ticket en nivel 1 o 2 recibe una marca, el sistema DEBE subirlo un nivel, con la misma regla que el escalamiento de MDA-5.
- **R7.** CUANDO un ticket en nivel 3 recibe una marca, el sistema DEBE dejarlo en nivel 3 con la marca registrada.
- **R8.** CUANDO se vuelve a verificar un ticket que ya tiene la marca de un SLA, el sistema DEBE dejar sin cambios esa marca y su nivel.

### Ver

- **R9.** CUANDO se consulta un ticket, el sistema DEBE devolver también sus marcas, cada una con su SLA, su fecha y hora y los niveles antes y después.
- **R10.** CUANDO Operaciones pide los tickets vencidos, el sistema DEBE devolver solo los que tienen al menos una marca, con sus marcas.
- **R11.** CUANDO un ticket marcado recibe una respuesta o se cierra, el sistema DEBE conservar sus marcas.

## Fuera de alcance

- Horas hábiles, calendario y feriados (spec 004).
- Avisar por correo u otro canal: la marca y la vista de Operaciones son el aviso.
- Reasignar al escalar: el responsable queda igual (spec 005).
- Desmarcar o editar una marca.
- Medir cumplimiento de SLA sobre un período (MDA-7).
- Marcar tickets cerrados o creados antes de MDA-4.
- Autenticación y roles (constitución): la vista de Operaciones no se restringe.

## Preguntas abiertas

- Si el sistema deja de verificar un rato, ¿con qué fecha y hora se marca al volver: la del vencimiento o la de la detección? Propuesta: la de la detección, porque la del vencimiento ya está en el ticket; la marca registra cuándo el sistema se enteró.
- Si vencen los dos SLA de un ticket, ¿sube un nivel por cada uno (hasta dos) o una sola vez? Propuesta: uno por cada marca. **La decide el grupo.**
- En nivel 3, ¿el ticket queda marcado sin otro escalamiento (propuesta del criterio sobre nivel 3)? **Decisión de negocio: la firma el grupo.**
