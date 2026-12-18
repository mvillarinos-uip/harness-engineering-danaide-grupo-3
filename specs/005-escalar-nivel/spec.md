# Spec 005 · Escalar de nivel

- **Historia de Jira:** MDA-5 · Escalar de nivel (1, 2 y 3)
- **Fase:** 5 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Hoy todos los tickets están al mismo nivel: cuando un pedido excede lo que puede resolver quien lo tiene, no hay forma de pasarlo a alguien con más capacidad. Mesa de Ayuda trabaja con tres niveles de atención (1, 2 y 3). Esta fase le da nivel a cada ticket y permite subirlo, de a un nivel.

Escalar solo sube el nivel: no cambia el responsable ni el estado. La persona del nivel superior toma el ticket cuando se lo reasigna (spec 002). El escalamiento automático de un ticket con el SLA vencido es de MDA-6, que va a usar este mismo movimiento.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como agente de soporte, quiero escalar un ticket al nivel siguiente cuando no puedo resolverlo, para que lo atienda quien tiene más capacidad.
- **H2.** Como agente de soporte o de operaciones, quiero ver en qué nivel está cada ticket, para saber qué tan escalado está.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **Nivel:** 1, 2 o 3. El 3 es el más alto.
- **Escalar:** subir el nivel de un ticket de a uno, del 1 al 2 y del 2 al 3. No hay forma de bajar de nivel ni de saltear uno.
- **Ticket escalable:** abierto o en curso (no cerrado) y en nivel 1 o 2. Estados como en los specs 002 y 003.
- **Quién escala:** cualquier pedido de escalar vale. Sin autenticación ni roles (constitución), el sistema no identifica a quien lo pide.
- **Rechazar:** no cambiar nada del ticket.

### Nivel de un ticket

- **R1.** CUANDO se crea un ticket, el sistema DEBE dejarlo en nivel 1.
- **R2.** CUANDO se consulta un ticket, el sistema DEBE devolver también su nivel.

### Escalar un ticket

- **R3.** CUANDO se escala un ticket abierto o en curso que está en nivel 1 o 2, el sistema DEBE subirlo un nivel.
- **R4.** CUANDO se escala un ticket, el sistema DEBE dejar sin cambios todos sus datos, salvo el nivel.
- **R5.** SI el ticket está en nivel 3, ENTONCES el sistema DEBE rechazar el escalamiento.
- **R6.** SI el ticket está cerrado, ENTONCES el sistema DEBE rechazar el escalamiento.
- **R7.** SI se escala un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE informar que el ticket no existe.
- **R8.** SI se rechaza un escalamiento, ENTONCES el sistema DEBE informar el motivo.

### El nivel no cambia solo

- **R9.** CUANDO un ticket se asigna, se reasigna, recibe una respuesta o se cierra, el sistema DEBE dejar sin cambios su nivel.

## Fuera de alcance

Lo que este tema no toca:

- Bajar de nivel y saltear niveles: se sube de a uno y no se baja.
- Cambiar el responsable al escalar: se reasigna aparte, con la asignación de MDA-2.
- Escalar automáticamente un ticket con el SLA vencido (MDA-6).
- Vencimientos y SLA (MDA-4): escalar no los cambia.
- Equipos o personas por nivel: no hay catálogo de personas ni roles (constitución).
- Registrar quién escaló, cuándo y por qué.
- Reportes de tickets por nivel (MDA-7).
- Autenticación y roles (constitución).

## Preguntas abiertas

- Los tickets creados antes de esta fase (datos sintéticos de MDA-1 a MDA-3): ¿en qué nivel quedan? Propuesta: en nivel 1, como si se hubieran creado ahora.
- Tras escalar, el responsable anterior sigue siendo el único que puede responder el ticket hasta que se lo reasigne (spec 002, R7). ¿Alcanza así o conviene que escalar libere al responsable? Propuesta: alcanza; reasignar es parte del flujo de escalar.
- ¿Hace falta guardar el historial de escalamientos (cuándo y por qué)? Propuesta: no en esta fase; si MDA-6 o MDA-7 lo necesitan, entra en su spec.
- ¿El listado de tickets muestra el nivel? Propuesta: sí; se confirma en el plan.

Decisiones acordadas en la entrevista: todo ticket nace en nivel 1 y sube de a uno hasta el 3, sin bajar; en nivel 3 se rechaza; se escala un ticket abierto o en curso, no uno cerrado; el responsable y el estado quedan como están; una sola fase, sin partir.
