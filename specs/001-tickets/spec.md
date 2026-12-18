# Spec 001 · Crear y consultar tickets

- **Historia de Jira:** MDA-1 · Crear y consultar tickets
- **Fase:** 1 de [`specs/backlog.md`](../backlog.md)
- **Constitución:** [`constitution.md`](../../constitution.md)

## Contexto y problema

Mesa de Ayuda arranca sin tickets. Soporte necesita registrar los pedidos de los clientes y poder volver a encontrarlos. Sin ese registro no hay nada que asignar, responder, escalar, medir ni reportar (MDA-2 a MDA-7). Esta fase es el cimiento: crear tickets y consultarlos.

Este spec dice qué hace el sistema y por qué. El cómo (tecnología, interfaces, almacenamiento) va en el plan.

## Historias

- **H1.** Como agente de soporte, quiero crear un ticket con los datos del cliente, la categoría, la prioridad y la descripción, para registrar su pedido.
- **H2.** Como agente de soporte, quiero consultar un ticket por su identificador, para retomar un pedido sin volver a preguntarle al cliente.
- **H3.** Como agente de soporte o de operaciones, quiero ver el listado de tickets, del más reciente al más antiguo, para saber qué pedidos entraron.

## Criterios de aceptación

Los ids son estables: no se renumeran. Cada criterio se vuelve al menos un test con el mismo id.

### Términos

- **Ticket:** el pedido de un cliente. Sus datos son: identificador, nombre del cliente, contacto del cliente, categoría, prioridad, descripción, estado, y fecha y hora de creación.
- **Datos obligatorios al crear:** nombre del cliente, contacto del cliente, categoría, prioridad y descripción. El identificador, el estado y la fecha los asigna el sistema.
- **Vacío:** sin texto o solo con espacios.
- **Datos válidos:** los cinco datos obligatorios presentes y no vacíos tras recortar espacios en los extremos, dentro del largo máximo permitido (nombre hasta 100 caracteres, contacto hasta 100 caracteres, descripción hasta 1000 caracteres), con categoría y prioridad entre los valores permitidos (sin distinguir mayúsculas y minúsculas).
- **Prioridades permitidas:** baja, media, alta.
- **Categorías permitidas:** acceso, incidente, consulta, solicitud.
- **Rechazar la creación:** no registrar ningún ticket.

### Crear un ticket

- **R1.** CUANDO se crea un ticket con datos válidos, el sistema DEBE devolver el ticket creado con los datos normalizados (textos recortados de espacios en los extremos y categoría y prioridad en minúsculas).
- **R2.** SI algún dato obligatorio falta, está vacío o supera el largo máximo permitido tras recortar espacios (100 caracteres para nombre y contacto, 1000 para descripción), ENTONCES el sistema DEBE rechazar la creación sin registrar ningún ticket.
- **R3.** SI la categoría o la prioridad no están entre los valores permitidos (sin distinguir mayúsculas y minúsculas), ENTONCES el sistema DEBE rechazar la creación sin registrar ningún ticket.
- **R4.** SI se rechaza la creación, ENTONCES el sistema DEBE informar cuáles datos faltan o son inválidos.
- **R5.** El sistema DEBE asignar a cada ticket un identificador opaco único.
- **R6.** CUANDO se crea un ticket, el sistema DEBE dejarlo en estado "abierto".
- **R7.** CUANDO se crea un ticket, el sistema DEBE registrar su fecha y hora de creación, en UTC.

### Consultar tickets

- **R8.** CUANDO se consulta un ticket por su identificador, el sistema DEBE devolver el ticket con todos sus datos.
- **R9.** SI el identificador consultado no corresponde a ningún ticket, ENTONCES el sistema DEBE informar que el ticket no existe.
- **R10.** CUANDO se pide el listado de tickets, el sistema DEBE devolver todos los tickets, del más reciente al más antiguo (y en caso de empate en fecha y hora, del último creado al primero).
- **R11.** SI no hay ningún ticket, ENTONCES el sistema DEBE devolver un listado vacío.

## Fuera de alcance

Lo que este tema no toca:

- Asignar y responder tickets (MDA-2).
- Cerrar tickets (MDA-3). Por eso "abierto" es el único estado de esta fase.
- Vencimientos y SLA (MDA-4) y SLA vencido (MDA-6). Al crear un ticket no se calcula ningún vencimiento.
- Niveles y escalamiento (MDA-5). El ticket todavía no tiene nivel.
- Reportes (MDA-7).
- Editar los datos de un ticket ya creado: no está en ninguna historia.
- Borrar tickets: el proyecto no los borra (constitución).
- Autenticación y roles (constitución).

## Preguntas abiertas

Ninguna pendiente para esta fase (decisiones acordadas: categorías `acceso`, `incidente`, `consulta`, `solicitud` y prioridades `baja`, `media`, `alta` normalizadas a minúsculas; contacto de texto libre; máximos de 100/100/1000 caracteres tras recortar espacios; listado completo sin filtros ni paginación en MDA-1; se permiten duplicados; identificador opaco único; desempate por orden de creación; el ciclo de vida completo se define en MDA-2).
