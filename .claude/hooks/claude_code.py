"""Hook PreToolUse de Claude Code: los mismos frenos que los hooks de Cursor (.cursor/hooks/).

No duplica reglas. Traduce el evento de Claude Code al formato de cada hook de Cursor, lo corre con
el mismo Python y traduce la respuesta. Si una regla cambia, se cambia en .cursor/hooks/.

- Bash y PowerShell: comandos.py (nunca, con OK, solo). Falla cerrado, como en Cursor.
- Read y Grep: contexto.py (los secretos no entran al contexto). Falla cerrado.
- Write, Edit y MultiEdit: contexto.py (los secretos tampoco se editan), spec_primero.py y
  tests_sin_skip.py. Los dos últimos fallan abierto, como en Cursor, y solo miran archivos del
  proyecto: un archivo fuera del repo no es código de una fase. tests_sin_skip recibe solo el texto
  nuevo: sacar un skip no se frena.

Responde por stdout con hookSpecificOutput.permissionDecision: «deny» frena y «ask» le pregunta a
la persona. Si ningún hook objeta, no responde nada y sigue el flujo normal de permisos de Claude
Code: este hook frena, no autoriza.

En .claude/settings.json se registra con `python -c` y runpy, para que funcione con cualquier shell
(cmd, PowerShell o bash) y desde cualquier carpeta. Si Python no está o el script no carga, Claude
Code lo toma como un error que no frena: quedan las reglas deny de settings.json.

Probado con eventos sintéticos (tests/) y no dentro de una sesión de Claude Code.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS_CURSOR = REPO / ".cursor" / "hooks"
LIMITE = 5  # segundos por hook de Cursor; settings.json le da 20 al adaptador entero
COMANDOS = ("Bash", "PowerShell")
LECTURAS = ("Read", "Grep")
ESCRITURAS = ("Write", "Edit", "MultiEdit")


def raiz():
    """La raíz del proyecto: la que informa Claude Code o, si no, la del repo de este archivo."""
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or REPO)


def correr(script, evento, cwd):
    """Corre un hook de Cursor y devuelve (permiso, motivo). Si no responde bien, lanza excepción."""
    resultado = subprocess.run(
        [sys.executable, str(HOOKS_CURSOR / script)],
        input=json.dumps(evento).encode("utf-8"),
        capture_output=True,
        timeout=LIMITE,
        cwd=cwd,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    respuesta = json.loads(resultado.stdout.decode("utf-8"))
    permiso = respuesta["permission"]
    if permiso not in ("allow", "deny", "ask"):
        raise ValueError(f"permiso desconocido: {permiso!r}")
    motivo = " ".join(m for m in (respuesta.get("user_message"), respuesta.get("agent_message")) if m)
    return permiso, motivo


def traducir(permiso, motivo):
    return (None, "") if permiso == "allow" else (permiso, motivo)


def cerrado(script, evento, cwd):
    """Un hook que falla cerrado: si no responde bien, se frena."""
    try:
        return traducir(*correr(script, evento, cwd))
    except Exception as error:
        return "deny", f"Hook {script}: no respondió ({error}). Ante la duda, no se hace."


def abierto(script, evento, cwd):
    """Un hook que falla abierto: si no responde bien, no objeta (como en Cursor)."""
    try:
        return traducir(*correr(script, evento, cwd))
    except Exception:
        return None, ""


def relativa(ruta, base):
    """La ruta relativa a la raíz del proyecto, o None si el archivo queda fuera."""
    try:
        return Path(ruta).resolve().relative_to(base.resolve()).as_posix()
    except (ValueError, OSError):
        return None


def contenido_nuevo(herramienta, entrada):
    """Lo que la herramienta va a escribir, sin el texto que reemplaza."""
    if herramienta == "Write":
        return entrada.get("content") or ""
    if herramienta == "Edit":
        return entrada.get("new_string") or ""
    return "\n".join(e.get("new_string") or "" for e in entrada.get("edits") or [])


def decidir(evento):
    """Devuelve (decisión, motivo): «deny», «ask» o None si nadie objeta. Separada de main para testearla."""
    herramienta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}
    base = raiz()

    if herramienta in COMANDOS:
        cwd = evento.get("cwd") or str(base)
        return cerrado("comandos.py", {"command": entrada.get("command") or "", "cwd": cwd}, base)

    if herramienta in LECTURAS:
        if herramienta == "Read":
            rutas = [entrada.get("file_path")]
        else:  # Grep lee el archivo o lo que hay dentro de la carpeta, filtrado por glob
            carpeta = entrada.get("path")
            rutas = [carpeta, carpeta and str(Path(carpeta) / "*"), entrada.get("glob")]
        for ruta in filter(None, rutas):
            decision = cerrado("contexto.py", {"file_path": ruta}, base)
            if decision[0]:
                return decision
        return None, ""

    if herramienta in ESCRITURAS:
        ruta = entrada.get("file_path") or ""
        decision = cerrado("contexto.py", {"file_path": ruta}, base)
        propia = relativa(ruta, base)
        if decision[0] or propia is None:
            return decision
        evento_cursor = {"tool_input": {"file_path": propia, "content": contenido_nuevo(herramienta, entrada)}}
        for script in ("spec_primero.py", "tests_sin_skip.py"):
            decision = abierto(script, evento_cursor, base)
            if decision[0]:
                return decision
        return None, ""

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
