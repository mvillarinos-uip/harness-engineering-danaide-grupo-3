# Spec 003 · Cerrar tickets

- **Historia de Jira:** MDA-3 · Cerrar tickets
- **Fase:** 3 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Con MDA-2, un ticket se asigna y se responde, pero nunca termina: no hay forma de decir que un pedido quedó resuelto. Sin cierre, soporte no distingue lo pendiente de lo resuelto, y MDA-4 y MDA-7 no tienen cuándo se resolvió cada pedido para medirlo. Esta fase suma el estado "cerrado": quien tiene el ticket lo cierra con una nota que deja constancia de cómo se resolvió, y desde ese momento el ticket ya no recibe respuestas ni cambia de responsable.

La fecha y hora de cierre queda registrada: MDA-4 la usará para medir el SLA de resolución.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como persona responsable de un ticket, quiero cerrarlo con una nota que diga cómo se resolvió, para dejar constancia de la resolución.
- **H2.** Como agente de soporte, quiero que un ticket cerrado no reciba más respuestas ni cambios de responsable, para que lo resuelto no se altere.
- **H3.** Como agente de soporte o de operaciones, quiero ver en el ticket su nota y su fecha de cierre, para saber cuándo y cómo se resolvió.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **Estados:** "abierto" (sin responsable) y "en curso" (con responsable), como los define el [spec 002](../002-asignar-responder/spec.md), y "cerrado", que suma esta fase.
- **Quien cierra:** la persona que pide el cierre, identificada solo por su nombre. No hay autenticación (constitución).
- **Es el responsable:** el nombre de quien cierra, recortado, coincide con el del responsable sin distinguir mayúsculas y minúsculas (igual que en el spec 002). Si el nombre falta, no es el responsable.
- **Nota de cierre válida:** no vacía tras recortar espacios en los extremos, hasta 1000 caracteres.
- **Rechazar:** no cambiar nada del ticket. Los rechazos de respuestas y de asignaciones por ticket cerrado informan el motivo, como ya pide el spec 002 (R11).

### Cerrar un ticket

- **R1.** CUANDO el responsable de un ticket en curso lo cierra con una nota de cierre válida, el sistema DEBE pasar el ticket al estado "cerrado".
- **R2.** CUANDO se cierra un ticket, el sistema DEBE registrar la nota de cierre, recortada de espacios en los extremos, y la fecha y hora del cierre, en UTC.
- **R3.** SI la nota de cierre falta, está vacía o supera los 1000 caracteres tras recortar espacios, ENTONCES el sistema DEBE rechazar el cierre.
- **R4.** SI el ticket no está en curso, ENTONCES el sistema DEBE rechazar el cierre.
- **R5.** SI quien cierra no es el responsable del ticket, ENTONCES el sistema DEBE rechazar el cierre.
- **R6.** CUANDO se cierra un ticket, el sistema DEBE conservar su responsable y sus respuestas.

### Ticket cerrado

- **R7.** MIENTRAS un ticket está cerrado, el sistema DEBE rechazar nuevas respuestas.
- **R8.** MIENTRAS un ticket está cerrado, el sistema DEBE rechazar nuevas asignaciones.

### Consultar y errores

- **R9.** CUANDO se consulta un ticket, el sistema DEBE devolver también su nota de cierre y la fecha y hora de cierre (o su ausencia, si el ticket no está cerrado).
- **R10.** SI se cierra un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE informar que el ticket no existe.
- **R11.** SI se rechaza un cierre, ENTONCES el sistema DEBE informar el motivo.
- **R12.** CUANDO se listan los tickets, el sistema DEBE devolver la fecha y hora de cierre de cada uno (o su ausencia, si no está cerrado), sin la nota de cierre.

## Fuera de alcance

Lo que este tema no toca:

- Reabrir un ticket cerrado: el cierre es definitivo en esta fase.
- Cerrar un ticket abierto, sin responsable: antes hay que asignarlo (MDA-2).
- Vencimientos y SLA (MDA-4, MDA-6): solo se deja registrada la fecha de cierre; no se mide la resolución.
- Niveles y escalamiento (MDA-5).
- Reportes (MDA-7).
- Editar o borrar la nota de cierre: los registros no se modifican.
- Borrar tickets: el proyecto no los borra, se cierran (constitución).
- Cierre automático por inactividad o por SLA.
- Autenticación y roles (constitución): el sistema no verifica que quien cierra sea quien dice ser.

## Preguntas abiertas

- ¿Se puede reabrir un ticket cerrado? Propuesta: no en esta fase. Si el negocio lo pide, va como fase nueva que decida qué pasa con el estado, el responsable y los vencimientos de MDA-4.
- ¿Hace falta al menos una respuesta registrada antes de cerrar? Propuesta: no; la nota de cierre ya deja constancia y un pedido puede resolverse por otro medio.

Decisiones acordadas en la entrevista: solo el responsable cierra un ticket en curso; la nota de cierre es obligatoria (1 a 1000 caracteres) y queda con la fecha y hora de cierre en UTC; un ticket cerrado rechaza respuestas y nuevas asignaciones; no se reabre; una sola fase, sin partir.

Decisión del 31/12/2026: el listado muestra la fecha de cierre, pero no la nota, que se ve al consultar el ticket (R12). Vale para el listado de todos los tickets; la vista de vencidos (spec 006, R10) no cambia. Al crear un ticket también se devuelve ese dato, siempre ausente.
