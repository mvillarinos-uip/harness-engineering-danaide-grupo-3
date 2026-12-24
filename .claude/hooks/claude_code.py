"""Hook PreToolUse de Claude Code: los mismos frenos que los hooks de Cursor (.cursor/hooks/).

No duplica reglas: usa las funciones `decidir` de los hooks de Cursor y, para spec_primero (que no
la tiene), corre el script. Si una regla cambia, se cambia en .cursor/hooks/.

- Bash, PowerShell y Monitor: comandos (nunca, con OK, solo). Falla cerrado, como en Cursor.
- Read y Grep: contexto (los secretos no entran al contexto). Falla cerrado.
- Write, Edit y MultiEdit: contexto (los secretos tampoco se editan; falla cerrado), spec_primero y
  tests_sin_skip (fallan abierto, como en Cursor). Estos dos miran el archivo dentro de su repo: un
  worktree, como los de .claude/worktrees/, se mira con su propia rama y sus specs, y un archivo
  fuera del proyecto no es código de una fase. En Edit y MultiEdit, tests_sin_skip recibe las
  líneas completas donde cambia algo. Sacar un skip no se frena.

Responde por stdout con hookSpecificOutput.permissionDecision: «deny» frena y «ask» le pregunta a
la persona. Si ningún hook objeta, no responde nada y sigue el flujo normal de permisos de Claude
Code: este hook frena, no autoriza.

«Falla cerrado» vale adentro de este script. Si Python no arranca, el script no carga o se pasa
del timeout de settings.json, Claude Code deja pasar la acción (así trata los errores de un hook,
salvo con onFailure: block). Para ese caso quedan las reglas deny de settings.json.

En .claude/settings.json se registra con `python -c` y runpy, para que funcione con Git Bash o
PowerShell (los shells de Claude Code en Windows) y desde cualquier carpeta.

Probado con eventos sintéticos (tests/) y no dentro de una sesión de Claude Code.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS_CURSOR = REPO / ".cursor" / "hooks"
LIMITE = 10  # segundos para spec_primero, el único hook que corre como proceso aparte
COMANDOS = ("Bash", "PowerShell", "Monitor")
LECTURAS = ("Read", "Grep")
ESCRITURAS = ("Write", "Edit", "MultiEdit")


def proyecto():
    """La carpeta donde arrancó la sesión, según Claude Code; si no la informa, la de este repo."""
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or REPO).resolve()


def repo_de(carpeta):
    """La raíz del repo o del worktree que contiene la carpeta: la primera, hacia arriba, con .git."""
    for actual in (carpeta, *carpeta.parents):
        if (actual / ".git").exists():
            return actual
    return None


def ubicar(ruta, cwd):
    """(raíz, ruta relativa) del archivo en su repo, o None si no es de este proyecto.

    Es del proyecto si su repo es la carpeta de la sesión, queda adentro (los worktrees de
    .claude/worktrees/) o es el repo del cwd (una sesión que entró a un worktree). La raíz es de
    donde spec_primero toma la rama y los specs: la del worktree, no la del checkout principal.
    """
    archivo = (Path(cwd) / ruta).resolve()  # si la ruta es absoluta, queda la ruta
    raiz = repo_de(archivo.parent)
    if raiz is None:
        return None
    base = proyecto()
    if raiz == base or base in raiz.parents or raiz == repo_de(Path(cwd).resolve()):
        return raiz, archivo.relative_to(raiz).as_posix()
    return None


def hook(nombre):
    """Carga un hook de Cursor como módulo, para usar su función decidir sin abrir otro proceso."""
    spec = importlib.util.spec_from_file_location(f"cursor_{nombre}", HOOKS_CURSOR / f"{nombre}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def comandos(comando, cwd):
    modulo = hook("comandos")
    rama = modulo.rama_actual(cwd) if modulo.CON_OK.search(comando) else ""
    permiso, motivo = modulo.decidir(comando, rama)
    if permiso == "deny":
        return "deny", (f"Hook comandos: frenado ({motivo}). No corras este comando; si hace falta, "
                        "pedile a una persona del equipo que lo haga.")
    if permiso == "ask":
        return "ask", f"Hook comandos: {motivo}."
    return None, ""


def contexto(ruta):
    permiso, motivo = hook("contexto").decidir(ruta)
    return ("deny", f"Hook contexto: el agente no lee ni edita {motivo} ({ruta}).") if permiso == "deny" else (None, "")


def spec_primero(ruta, raiz):
    """spec_primero no tiene decidir: se corre el script en la raíz del repo del archivo."""
    resultado = subprocess.run(
        [sys.executable, str(HOOKS_CURSOR / "spec_primero.py")],
        input=json.dumps({"tool_input": {"file_path": ruta}}).encode("utf-8"),
        capture_output=True, timeout=LIMITE, cwd=raiz,
    )
    respuesta = json.loads(resultado.stdout.decode("utf-8"))
    if respuesta["permission"] == "deny":
        motivo = " ".join(m for m in (respuesta.get("user_message"), respuesta.get("agent_message")) if m)
        return "deny", motivo
    return None, ""


def reemplazar(texto, viejo, nuevo, todas=False):
    """Aplica el reemplazo de un Edit. Devuelve (texto nuevo, líneas completas de cada reemplazo);
    si el archivo no se pudo leer o el texto viejo no está, (None, [texto nuevo del Edit])."""
    viejo, nuevo = viejo.replace("\r\n", "\n"), nuevo.replace("\r\n", "\n")
    if texto is None or not viejo or viejo not in texto:
        return None, [nuevo]
    partes = texto.split(viejo) if todas else texto.split(viejo, 1)
    resultado = nuevo.join(partes)
    lineas, inicio_reemplazo = [], 0
    for parte in partes[:-1]:
        inicio_reemplazo += len(parte)
        inicio = resultado.rfind("\n", 0, inicio_reemplazo) + 1
        fin = resultado.find("\n", inicio_reemplazo + max(len(nuevo) - 1, 0))
        lineas.append(resultado[inicio:fin] if fin >= 0 else resultado[inicio:])
        inicio_reemplazo += len(nuevo)
    return resultado, lineas


def contenido_nuevo(herramienta, entrada, archivo):
    """Lo que la herramienta va a escribir. En Edit y MultiEdit, las líneas completas donde cambia
    algo: «@pytest.mark.» y «skip» se ven juntos aunque el Edit cambie solo una parte de la línea."""
    if herramienta == "Write":
        return [entrada.get("content") or ""]
    try:
        texto = archivo.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        texto = None
    fragmentos = []
    for edicion in [entrada] if herramienta == "Edit" else list(entrada.get("edits") or []):
        texto, lineas = reemplazar(texto, edicion.get("old_string") or "", edicion.get("new_string") or "",
                                   bool(edicion.get("replace_all")))
        fragmentos += lineas
    return fragmentos


def tests_sin_skip(herramienta, entrada, raiz, ruta):
    permiso, motivo = hook("tests_sin_skip").decidir([ruta], contenido_nuevo(herramienta, entrada, raiz / ruta))
    if permiso == "deny":
        return "deny", (f"Hook tests_sin_skip: {motivo}. Los tests no se saltean ni se marcan como fallo "
                        "esperado: arreglá el código o proponé el cambio del test y esperá el OK del equipo.")
    return None, ""


def cerrado(nombre, funcion, *args):
    """Un hook que falla cerrado: si no puede decidir, se frena."""
    try:
        return funcion(*args)
    except Exception as error:
        return "deny", f"Hook {nombre}: no pudo decidir ({error}). Ante la duda, no se hace."


def abierto(funcion, *args):
    """Un hook que falla abierto: si no puede decidir, no objeta (como en Cursor)."""
    try:
        return funcion(*args)
    except Exception:
        return None, ""


def escritura(herramienta, entrada, ruta, cwd):
    """spec_primero y tests_sin_skip, sobre el archivo dentro de su repo."""
    lugar = ubicar(ruta, cwd)
    if lugar is None:
        return None, ""
    raiz, propia = lugar
    decision = abierto(spec_primero, propia, raiz)
    if decision[0]:
        return decision
    return abierto(tests_sin_skip, herramienta, entrada, raiz, propia)


def decidir(evento):
    """Devuelve (decisión, motivo): «deny», «ask» o None si nadie objeta. Separada de main para testearla."""
    herramienta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}
    cwd = evento.get("cwd") or str(proyecto())

    if herramienta in COMANDOS:
        return cerrado("comandos", comandos, entrada.get("command") or "", cwd)

    if herramienta in LECTURAS:
        if herramienta == "Read":
            rutas = [entrada.get("file_path")]
        else:  # Grep lee el archivo o lo que hay dentro de la carpeta, filtrado por glob
            carpeta = entrada.get("path")
            rutas = [carpeta, carpeta and str(Path(carpeta) / "*"), entrada.get("glob")]
        for ruta in filter(None, rutas):
            decision = cerrado("contexto", contexto, ruta)
            if decision[0]:
                return decision
        return None, ""

    if herramienta in ESCRITURAS:
        ruta = entrada.get("file_path") or ""
        decision = cerrado("contexto", contexto, ruta)
        if decision[0] or not ruta:
            return decision
        return abierto(escritura, herramienta, entrada, ruta, cwd)

    return None, ""


def responder(decision, motivo):
    if decision:
        salida = {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": motivo}
        # ASCII con escapes \uXXXX: con otra codificación de consola, un deny no se rompe.
        print(json.dumps({"hookSpecificOutput": salida}))
    sys.exit(0)


def main():
    try:
        evento = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        decision, motivo = decidir(evento)
    except Exception as error:  # falla cerrado: sin un evento legible no se sabe qué se deja pasar
        decision, motivo = "deny", f"Hook de Claude Code: no se pudo evaluar la acción ({error})."
    responder(decision, motivo)


if __name__ == "__main__":
    main()
