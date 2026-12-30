# Kit de evals con Inspect (clase 5)

La rama `referencia/clase-05` suma al kit de la clase 4 una eval hecha con
[Inspect](https://inspect.aisi.org.uk/), el framework open source (licencia MIT) para evaluar modelos
de lenguaje que desarrollan el UK AI Security Institute y Meridian Labs.

| Pieza | Archivo | Qué hace |
|---|---|---|
| Eval de specs con Inspect | `evals/inspect_spec.py` | Un modelo escribe el spec de cada historia MDA-1 a MDA-7; dos scorers lo puntúan |
| Dependencias | `evals/requirements-inspect.txt` | Inspect (versión probada) y los paquetes de cada proveedor |
| Eval determinista | `evals/eval_spec.py` | La de la clase 4, sin cambios. Inspect la reutiliza como scorer `forma` |

## Cómo está armada

Una eval de Inspect es un `Task` con tres piezas:

- **Dataset:** las siete historias del README, una muestra (`Sample`) por historia.
- **Solver:** cómo se le pide al modelo. Un mensaje de sistema con las reglas del spec (sin stack,
  criterios EARS con id, como mucho 12) y `generate()`.
- **Scorers:** `forma` corre la eval determinista de la clase 4 sobre el spec que escribió el modelo
  (0 a 100, con el mismo umbral). `juez` le pasa el spec a un modelo con una rúbrica de cinco puntos
  (alcance, criterios verificables, fuera de alcance, preguntas abiertas, sin implementación) y le
  pide una nota por punto: C (cumple) vale 1, P (en parte) 0,5 e I (no cumple) 0. El total va de 0 a
  5, y la tabla muestra el promedio de cada punto: así se ve en qué falla cada modelo, no solo si
  falla. El razonamiento queda en la explicación de cada muestra.

La gate de la clase 4 evalúa los specs que escribió el grupo. Esta eval mide otra cosa: **cómo escribe
specs un modelo con estas instrucciones**. Sirve para comparar modelos con el mismo set, o para ver si
un cambio en las instrucciones mejora o empeora el resultado, como un test de regresión.

## Cómo traerlo al fork

En una rama nueva `evals` que sale de `main` (el kit de la clase 4 ya tiene que estar mergeado: esta
eval usa `evals/eval_spec.py`):

```bash
git switch main
git pull
git remote add upstream https://github.com/deployr-ai/harness-engineering-danaide.git  # si no está
git fetch upstream referencia/clase-05
git switch -c evals
git checkout upstream/referencia/clase-05 -- evals/inspect_spec.py evals/requirements-inspect.txt docs/kit-clase-05.md
```

Y sumen al `.gitignore` del grupo las líneas que le falten. No traigan el del kit: pisaría el suyo.

```text
logs/
.venv-inspect/
__pycache__/
```

`logs/` porque los logs de Inspect guardan todo lo que se le mandó al modelo; `.venv-inspect/` es el
entorno de la eval y `__pycache__/`, lo que compila Python al correrla.

## Cómo se instala

Inspect pide Python 3.10 o más nuevo. Va en un entorno virtual propio, separado del de la API, para
no mezclar dependencias. Desde la raíz del repo:

PowerShell (Windows):

```powershell
python -m venv .venv-inspect
.venv-inspect\Scripts\Activate.ps1
pip install -r evals/requirements-inspect.txt
```

Si PowerShell no deja correr `Activate.ps1`, habilitarlo solo para esa terminal con
`Set-ExecutionPolicy -Scope Process Bypass` y repetir.

bash (macOS, Linux o WSL; en macOS puede ser `python3`):

```bash
python -m venv .venv-inspect
source .venv-inspect/bin/activate
pip install -r evals/requirements-inspect.txt
```

`requirements-inspect.txt` fija la versión de Inspect con la que se probó el kit (0.3.297) y trae los
paquetes de OpenAI, Anthropic y xAI (Grok). Cada terminal nueva necesita activar el entorno otra vez.

## Cómo se corre

**1. Sin clave y sin costo**, para probar que todo anda. El modelo de prueba devuelve siempre el
mismo texto, así que `forma` y el juez dan 0: lo que importa es que termine y deje el log.

```bash
inspect eval evals/inspect_spec.py --model mockllm/model --limit 2
inspect view
```

`inspect view` abre en el navegador (http://127.0.0.1:7575) los logs de `./logs`: cada muestra con el
pedido, la respuesta, los dos puntajes y su explicación.

**2. Con un modelo de verdad.** La clave va en una variable de entorno de la terminal, nunca en un
archivo del repo:

| Proveedor | Variable | `--model` |
|---|---|---|
| xAI (Grok) | `XAI_API_KEY` | `grok/<modelo>` |
| OpenAI | `OPENAI_API_KEY` | `openai/<modelo>` |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/<modelo>` |
| Google (Gemini) | `GOOGLE_API_KEY` | `google/<modelo>` |

```powershell
$env:XAI_API_KEY = "..."                                   # en bash: export XAI_API_KEY=...
inspect eval evals/inspect_spec.py --model grok/<modelo> --sample-id MDA-6 --epochs 2
```

- `--sample-id MDA-6` corre una sola historia; `--limit 2`, las dos primeras.
- `--epochs 2` repite cada muestra: el modelo no escribe dos veces lo mismo, y con una sola corrida
  no se sabe si salió bien de casualidad.
- Por defecto, el juez es el mismo modelo que escribe. Otro juez se elige con
  `--model-role grader=<proveedor>/<modelo>`.

**3. Medir su propia skill.** En `evals/inspect_spec.py`, reemplacen el texto de `CONSTITUCION` (las
reglas genéricas del kit) por las de su skill de specs, corran lo mismo y comparen en `inspect view`
en qué punto de la rúbrica mejora o empeora.

## Qué no hace

- No corre en el CI: cada corrida llama a un modelo y cuesta. Se corre a mano, cuando cambian las
  instrucciones o cuando se quiere probar otro modelo.
- El juez también se equivoca. Su puntaje es una señal para mirar la explicación, no un veredicto.
- Las claves van en variables de entorno, nunca en el repo.
