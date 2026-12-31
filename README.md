# Mesa de Ayuda

Una API para gestionar tickets de soporte con SLA y escalamiento. Este repo arranca vacío: lo
construimos entre todos, de a una fase por vez, trabajando con un agente de código.

## Input de los stakeholders

- Lucía, de ingeniería, quiere un servicio confiable sobre un stack popular y fácil de mantener:
  Python con FastAPI, PostgreSQL como base de datos, pruebas con pytest y todo corriendo con Docker
  Compose.
- Martín, de producto, tiene un conjunto de funcionalidades sobre tickets: crearlos (cliente,
  categoría, prioridad, descripción), asignarlos, responderlos, escalarlos de nivel (1, 2 y 3) y
  cerrarlos. Cada prioridad tiene un SLA de primera respuesta y de resolución; cuando un SLA se
  vence, el ticket se marca y se escala.
- Sofía, de operaciones, quiere ver cómo viene el trabajo: tickets abiertos por nivel y
  cumplimiento de SLA.

## Historias cargadas en Jira

Martín ya cargó estas historias. Las claves son las de Jira; el número no es el orden de trabajo.

- **MDA-1** Crear y consultar tickets.
- **MDA-2** Asignar y responder tickets.
- **MDA-3** Cerrar tickets.
- **MDA-4** SLA por prioridad: vencimientos de primera respuesta y de resolución.
- **MDA-5** Escalar de nivel (1, 2 y 3).
- **MDA-6** SLA vencido: marcar el ticket y escalarlo.
- **MDA-7** Reportes para operaciones: abiertos por nivel y cumplimiento de SLA.

## Cómo arranca cada grupo

Cada grupo trabaja en su propio fork de este repo. Este repo queda con el punto de partida y para
las demos de clase.

1. Un integrante hace el fork con el nombre `harness-engineering-danaide-grupo-NN` (por ejemplo,
   `harness-engineering-danaide-grupo-03`, con el número del Sheet de grupos) y suma al resto del
   grupo como colaboradores (Settings, Collaborators).
2. Cada integrante clona el fork: `git clone https://github.com/<usuario>/harness-engineering-danaide-grupo-NN.git`.
3. Una rama por fase, con la clave de la historia en el nombre: `git switch -c MDA-1-tickets`.
4. El PR va al `main` **del fork**. Al abrirlo, GitHub propone como destino este repo: cambiar
   "base repository" por el fork del grupo.
5. Otro integrante revisa el PR y el grupo lo mergea. Ese merge cierra la fase.
6. El link del fork va en la columna **Fork (GitHub)** del Sheet de grupos.

Para los gates en CI, habilitar las Actions en la pestaña **Actions** del fork: GitHub las deja
apagadas en los forks. Si este README cambia después de hacer el fork, el botón **Sync fork** trae
los cambios.

## Cómo levantar con Docker

1. Copiar `.env.example` a `.env` y cambiar `POSTGRES_PASSWORD`.
2. Levantar la API y PostgreSQL: `docker compose up --build -d`.
3. Prueba de humo. `python gates/humo.py` la corre entera en un minuto y medio, y el CI la corre en cada PR.
   Crea tickets de prueba. Los mismos pasos, a mano:
   - `curl http://localhost:8000/salud` responde `{"estado":"ok"}`.
   - `curl -X POST http://localhost:8000/tickets -H "Content-Type: application/json" -d '{"nombre_cliente":"Ana","contacto_cliente":"ana@ejemplo.com","categoria":"consulta","prioridad":"media","descripcion":"Prueba"}'` responde `201` con el ticket creado.
   - `curl http://localhost:8000/tickets` lista ese ticket.
   - Asignar, responder y consultar (MDA-2), con el `id` que devolvió la creación:
     - `curl -X PUT http://localhost:8000/tickets/<id>/responsable -H "Content-Type: application/json" -d '{"nombre":"Laura Gomez"}'` responde `200` y deja el ticket "en curso".
     - `curl -X POST http://localhost:8000/tickets/<id>/respuestas -H "Content-Type: application/json" -d '{"autor":"Laura Gomez","texto":"Ya lo revisamos"}'` responde `201`. Solo puede responder el responsable: otro autor, o un ticket sin responsable, responde `409`.
     - `curl http://localhost:8000/tickets/<id>` devuelve el ticket con su `responsable` y sus `respuestas`.
   - Cerrar (MDA-3):
     - `curl -X POST http://localhost:8000/tickets/<id>/cierre -H "Content-Type: application/json" -d '{"autor":"Laura Gomez","nota":"Se cambio el toner"}'` responde `200` con el ticket "cerrado", su `nota_cierre` y su `cerrado_en`. Solo cierra el responsable de un ticket en curso: si no, `409`.
     - Responder o asignar el ticket cerrado responde `409`.
   - Escalar (MDA-5): `curl -X POST http://localhost:8000/tickets/<id>/escalamiento` sube el ticket un nivel (de 1 a 2 y de 2 a 3); en nivel 3 o cerrado responde `409`.
   - SLA vencido (MDA-6): el servicio `verificador` revisa cada minuto. `docker compose logs verificador` muestra «SLA vencidos marcados» cuando marca algo; `curl http://localhost:8000/tickets/vencidos` lista los tickets marcados, con cada marca (`primera_respuesta` o `resolucion`), cuándo se marcó y los niveles antes y después. Para verlo sin esperar una hora, crear un ticket de prioridad `alta` y adelantar su vencimiento en la base: `docker compose exec db psql -U mesa -d mesa_ayuda -c "UPDATE tickets SET vence_primera_respuesta = now() - interval '1 minute' WHERE id = '<id>';"`.
   - Vencimientos (MDA-4): la creación ya devuelve `vence_primera_respuesta` y `vence_resolucion`; con prioridad `media`, 4 y 24 horas después de `creado_en`.
4. Apagar con `docker compose down`.

### Actualizar una base que ya tenía tickets (MDA-2)

MDA-2 suma la columna `responsable` a la tabla `tickets` y la tabla `respuestas`. La API crea las
tablas que faltan al arrancar, pero **no agrega columnas a una tabla que ya existe**. Con una base
creada antes de MDA-2, la API arranca y, aun así, toda operación sobre tickets (crear, listar,
consultar, asignar y responder) responde `500` (en el log: `column tickets.responsable does not
exist`); solo `/salud` sigue respondiendo. Hay dos salidas:

- **Conservar los tickets.** Levantar la versión nueva (`docker compose up --build -d`) y agregar la
  columna a mano, sin reiniciar la API:
  `docker compose exec db psql -U mesa -d mesa_ayuda -c "ALTER TABLE tickets ADD COLUMN responsable VARCHAR(100);"`.
  Los tickets previos quedan sin responsable.
- **Empezar de cero** (los datos son sintéticos): `docker compose down -v` borra el volumen con
  todos los tickets, y `docker compose up --build -d` crea la base completa.

### Actualizar una base que ya tenía tickets (MDA-3)

MDA-3 suma las columnas `nota_cierre` y `cerrado_en` a `tickets`, con el mismo problema: una base
creada antes responde `500` hasta agregarlas. Para conservar los tickets:
`docker compose exec db psql -U mesa -d mesa_ayuda -c "ALTER TABLE tickets ADD COLUMN nota_cierre VARCHAR(1000), ADD COLUMN cerrado_en TIMESTAMP WITH TIME ZONE;"`.
Los tickets previos quedan sin cierre. Para empezar de cero, `docker compose down -v` como arriba.

### Actualizar una base que ya tenía tickets (MDA-4)

MDA-4 suma `vence_primera_respuesta` y `vence_resolucion` a `tickets`. Para conservar los tickets:
`docker compose exec db psql -U mesa -d mesa_ayuda -c "ALTER TABLE tickets ADD COLUMN vence_primera_respuesta TIMESTAMP WITH TIME ZONE, ADD COLUMN vence_resolucion TIMESTAMP WITH TIME ZONE;"`.
Los tickets previos quedan sin vencimientos (spec 004, R5): MDA-6 no los marca como vencidos.

### Actualizar una base que ya tenía tickets (MDA-5)

MDA-5 suma `nivel` a `tickets`. Para conservar los tickets (quedan en nivel 1):
`docker compose exec db psql -U mesa -d mesa_ayuda -c "ALTER TABLE tickets ADD COLUMN nivel INTEGER NOT NULL DEFAULT 1;"`.

MDA-6 suma la tabla `marcas_sla`, que se crea sola al arrancar: no hace falta `ALTER TABLE`.

Sin Docker, con SQLite, alcanza con borrar el archivo `mesa_ayuda.db`: se recrea al arrancar. El
proyecto no usa herramientas de migración; si el esquema vuelve a cambiar, esta sección se actualiza.

## Cómo trabajamos

- `constitution.md`: los acuerdos del proyecto. Cambian poco y con acuerdo del equipo.
- `specs/backlog.md`: el orden de los temas. Fases chicas, en orden de implementación, cada una con
  su historia `MDA-n`. El orden y el tamaño de las fases los decide el equipo. Se revisa entre fase
  y fase.
- `specs/NNN-<tema>/spec.md`: el spec de cada fase, antes de escribir código.

Todos los datos del proyecto son sintéticos: no uses datos reales de personas ni de sistemas.
