# Spec 002 · Asignar y responder tickets

- **Historia de Jira:** MDA-2 · Asignar y responder tickets
- **Fase:** 2 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Con los tickets ya registrados (MDA-1), soporte necesita saber quién se ocupa de cada uno y dejar constancia de lo que se le contesta al cliente. Sin responsable no hay a quién pedirle cuentas; sin respuestas registradas no hay forma de saber si un ticket fue atendido. Esta fase suma el primer ciclo de vida: un ticket nace "abierto", pasa a "en curso" cuando alguien lo toma y acumula respuestas.

La fecha de la primera respuesta queda registrada: MDA-4 la usará para medir el SLA de primera respuesta.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como agente de soporte, quiero asignar un ticket a una persona, para que haya un responsable claro.
- **H2.** Como agente de soporte, quiero reasignar un ticket a otra persona, para repartir la carga o cubrir una ausencia.
- **H3.** Como persona responsable de un ticket, quiero registrar mis respuestas, para dejar constancia de lo atendido.
- **H4.** Como agente de soporte, quiero ver en el ticket su responsable y sus respuestas, para retomarlo sin preguntar.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **Responsable:** la persona a cargo de un ticket. Se identifica solo por su nombre, en texto libre. No hay catálogo de personas ni autenticación (constitución).
- **Nombre válido:** no vacío tras recortar espacios en los extremos, hasta 100 caracteres.
- **Texto de respuesta válido:** no vacío tras recortar espacios en los extremos, hasta 1000 caracteres.
- **Estados de esta fase:** "abierto" (sin responsable) y "en curso" (con responsable). El cierre es de MDA-3.
- **Es el responsable:** el nombre del autor, recortado, coincide con el del responsable sin distinguir mayúsculas y minúsculas.
- **Rechazar:** no cambiar nada del ticket.

### Asignar y reasignar

- **R1.** CUANDO se asigna un ticket abierto a una persona con nombre válido, el sistema DEBE registrarla como responsable y pasar el ticket al estado "en curso".
- **R2.** CUANDO se asigna un ticket en curso a otra persona con nombre válido, el sistema DEBE reemplazar al responsable y dejar el ticket en estado "en curso".
- **R3.** SI el nombre del responsable falta, está vacío o supera los 100 caracteres tras recortar espacios, ENTONCES el sistema DEBE rechazar la asignación.

### Responder

- **R4.** CUANDO el responsable de un ticket envía una respuesta con texto válido, el sistema DEBE registrar la respuesta con el texto recortado, su autor y su fecha y hora, en UTC, y devolverla.
- **R5.** SI el texto de la respuesta falta, está vacío o supera los 1000 caracteres tras recortar espacios, ENTONCES el sistema DEBE rechazar la respuesta.
- **R6.** SI el ticket no tiene responsable, ENTONCES el sistema DEBE rechazar la respuesta.
- **R7.** SI el autor de la respuesta no es el responsable del ticket, ENTONCES el sistema DEBE rechazar la respuesta.
- **R8.** CUANDO se registra una respuesta, el sistema DEBE dejar sin cambios el estado y el responsable del ticket.

### Consultar y errores

- **R9.** CUANDO se consulta un ticket, el sistema DEBE devolver también su responsable (o su ausencia) y sus respuestas, de la más antigua a la más reciente (y en caso de empate en fecha y hora, en el orden en que se registraron).
- **R10.** SI se asigna o se responde a un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE informar que el ticket no existe.
- **R11.** SI se rechaza una asignación o una respuesta, ENTONCES el sistema DEBE informar el motivo.
- **R12.** CUANDO se listan los tickets, el sistema DEBE devolver también el responsable de cada uno (o su ausencia), sin las respuestas.

## Fuera de alcance

Lo que este tema no toca:

- Cerrar tickets y rechazar respuestas en tickets cerrados (MDA-3). En esta fase no existe el estado "cerrado".
- Vencimientos y SLA (MDA-4, MDA-6): solo se deja registrada la fecha de cada respuesta.
- Niveles y escalamiento (MDA-5).
- Equipos, categoría que define el equipo y catálogo de personas: el responsable es una sola persona, identificada por nombre.
- Autenticación y roles (constitución): el sistema no verifica que quien envía sea quien dice ser.
- Editar o borrar respuestas: los registros no se modifican.
- Historial de asignaciones: se guarda solo el responsable actual.
- Reportes (MDA-7).

## Preguntas abiertas

- Asignar a la persona que ya es responsable: ¿se acepta sin cambios o se rechaza? Propuesta: se acepta y el ticket queda igual.
- ¿Una respuesta puede ser interna (nota para el equipo) o siempre va al cliente? Propuesta: no se distingue en esta fase.

Decisiones acordadas en la entrevista: un solo responsable por ticket, persona y no equipo; reasignable mientras el ticket no esté cerrado; asignar pasa el estado de "abierto" a "en curso"; responder no cambia el estado; solo el responsable responde, con varias respuestas por ticket; nombre en texto libre de hasta 100 caracteres; una sola fase, sin partir.

Decisión del 31/12/2026: el listado de tickets (R10 de MDA-1) muestra el responsable, sin las respuestas (R12). Vale para el listado de todos los tickets; la vista de vencidos (spec 006, R10) no cambia. Al crear un ticket también se devuelve ese dato, siempre ausente.
