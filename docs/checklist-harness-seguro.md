# Checklist de harness seguro

Los controles que el harness del grupo hace cumplir, y dónde está cada uno. Es la plantilla del
enunciado del TFI (§3.2): la completa el grupo, y puede sumar filas.

La columna **Dónde está** apunta a algo concreto del repo: un archivo, un hook, un paso del pipeline,
una configuración del fork. Si un control solo está escrito en el `AGENTS.md`, es una instrucción:
decirlo así en «Cómo lo resolvemos». La columna **Capa** dice en cuál vive el control: regla, hook, gate o
persona. Lo que falta no se tapa: queda en «Pendiente», con quién.

Estado al 2026-12-16.

| Control | Cómo lo resolvemos | Dónde está | Capa |
|---|---|---|---|
| Contexto que ve el agente | `.cursorignore` saca `.env`, claves y `secrets/` del índice. El hook `contexto` niega la lectura de `.env` (salvo `.env.example`), claves, certificados, `secrets/` y `mcp.json`, y falla cerrado. | `.cursorignore`; `.cursor/hooks/contexto.py` (evento `beforeReadFile` en `.cursor/hooks.json`); tests en `.cursor/hooks/tests/test_hooks.py` | Hook |
| Secretos fuera del repo | `.gitignore` excluye `.env`, `.env.*` y `.cursor/mcp.json`. `.env.example` trae solo un valor de ejemplo. `docker-compose.yml` exige definir `POSTGRES_PASSWORD`. El job `secretos` corre gitleaks sobre toda la historia de la rama. El token del MCP va en `~/.cursor/mcp.json`, no en el repo. | `.gitignore`; `.env.example`; `docker-compose.yml`; `.github/workflows/gates.yml` (job `secretos`); `docs/mcp-github.md` | Gate, con regla de apoyo |
| Datos personales y redacción | Acuerdo escrito: solo datos sintéticos y, de quien reporta, nombre y contacto y nada más. **No hay hook ni gate que lo haga cumplir**: gitleaks busca secretos, no datos personales ni datos que no sean sintéticos. El spec 001 no tiene criterio sobre logs ni sobre qué datos expone el listado. | `constitution.md` (Seguridad y datos); `specs/001-tickets/spec.md` | Regla. Vive solo en una instrucción |
| Aislamiento de repositorio y entorno | Un fork por grupo; el PR va al `main` del fork con `--repo` explícito, no al repo de la cursada. La base de datos corre en un contenedor sin puerto publicado y las pruebas usan SQLite en memoria. El fork es público: todo lo que se sube es visible. | Fork del grupo en GitHub; `docker-compose.yml` (el servicio `db` no publica puertos); `tests/conftest.py`; `AGENTS.md` (Cómo trabajamos) | Persona y configuración del fork |
| Niveles de permiso del agente | El hook `comandos` aplica tres carriles en la terminal: nunca (push a `main`, push forzado, `--no-verify`, `rm -rf`, `curl \| sh`, tocar `.env`), con OK (cualquier otro push) y solo (el resto); falla cerrado. `spec_primero` (código solo en la rama de una fase con su spec) y `tests_sin_skip` (los tests no se saltean) fallan abierto: son frenos de equipo. Un MCP, si se conecta, va de solo lectura. | `.cursor/hooks/comandos.py`, `spec_primero.py`, `tests_sin_skip.py`; `.cursor/hooks.json`; `docs/mcp-github.md`; `AGENTS.md` (Qué no se toca) | Hook, con regla de apoyo |
| Revisión humana antes del merge | Todo cambio entra por PR revisado por otra persona. La skill `cerrar-fase` no mergea. El subagente `revisor` da una segunda lectura, no reemplaza a la persona. **GitHub hoy no lo exige** (ver Pendiente). | `constitution.md` (Calidad); `.cursor/skills/cerrar-fase/SKILL.md`; `.cursor/agents/revisor.md`; historial de los PR | Persona |
| Hooks y gates en CI | Cuatro hooks en Cursor (en la máquina de quien los tiene) y cuatro jobs en CI (para todos, en el servidor): trazabilidad (fase tachada = un test por criterio), eval del spec, secretos (gitleaks) y tests con lint (ruff). | `.cursor/hooks.json`; `.github/workflows/gates.yml`; `gates/trazabilidad.py`; `evals/eval_spec.py` | Hook y gate. **Hoy los gates no corren en GitHub** (ver Pendiente) |
| Eval de la calidad del trabajo del agente | La eval puntúa el spec de 0 a 100: ids, forma EARS, máximo de 12 criterios, fuera de alcance, preguntas abiertas y sin stack. Umbral de 70; el spec 001 saca 100. Mide forma, no sentido: la revisión de una persona sigue siendo necesaria. | `evals/eval_spec.py` (`UMBRAL`); `evals/tests/`; job `eval-spec` en `.github/workflows/gates.yml` | Gate |

## Pendiente

| # | Qué falta | Con quién |
|---|---|---|
| 1 | Habilitar las Actions del fork. Hasta entonces ningún gate corre en GitHub. | Propietario del fork (`mvillarinos-uip`): es quien tiene el permiso |
| 2 | Proteger `main`: exigir los checks de `gates` y una revisión para mergear. Hoy `main` no está protegido y el PR #1 se mergeó sin ninguna revisión registrada en GitHub. | Propietario del fork |
| 3 | Datos personales: acordar si «los logs no llevan nombre ni contacto» es un criterio del spec o una regla de la constitución, y qué datos expone el listado (hoy devuelve nombre y contacto de todos los tickets). | El equipo (decisión de producto); a asignar en la revisión del PR |
| 4 | Un control para datos que no son sintéticos: gitleaks no los detecta y hoy depende de la revisión del PR. | A asignar en la revisión del PR |
| 5 | Los hooks de `.cursor/` los ejecuta Cursor y no frenan a otras herramientas. Quien use Claude Code necesita permisos equivalentes en `.claude/settings.json` (por ejemplo, denegar la lectura de `.env`). | A asignar en la revisión del PR |
| 6 | La prueba de humo con `docker compose up` y PostgreSQL está documentada en el README, pero nunca se ejecutó. | A asignar en la revisión del PR |
| 7 | Si se conecta el MCP: verificar sus permisos efectivos y dónde vive la credencial, antes de usarlo. | Quien lo conecte |
| 8 | Ajustar el umbral de la eval a la constitución del grupo: hoy es el 70 del kit. | El equipo |

La lente de la ISO/IEC 42001 ayuda a ordenar los controles. El checklist es de buenas prácticas:
queda fuera la política de IA o la auditoría.
