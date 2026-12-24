"""Hook preToolUse de Cursor: los tests no se saltean ni se marcan como fallo esperado.

Frena la escritura de un archivo de tests (carpeta tests/, test_*.py o conftest.py) cuyo contenido
agrega mark.skip, mark.skipif o mark.xfail (con o sin el prefijo pytest.), pytest.skip(),
pytest.xfail(), unittest.skip* o SkipTest. Un test que no corre no prueba nada: si hace falta
saltear uno, lo decide una persona del equipo. Los archivos de .cursor/ y .claude/ quedan libres
(son del harness, no de la aplicación).

Recibe el evento como JSON por stdin y responde JSON por stdout. Ante cualquier error inesperado
deja pasar (falla abierto): es un freno de equipo, no un control de seguridad, igual que
spec_primero.

Límites, a propósito:
- Es una búsqueda de texto: no ve un salto por configuración (pytest.ini, -k, --deselect), por
  plugins ni por pytest.importorskip, que es una dependencia opcional y no un salto del equipo.
- Solo ve las escrituras de la herramienta Write (ver el matcher en hooks.json): un salto agregado
  por la terminal o por otra herramienta no pasa por acá.
- Lee el evento igual que spec_primero (tool_input con campos de ruta y de contenido). Ese esquema
  se supuso a partir del kit y no se probó dentro de Cursor: si Cursor usa otros nombres, el hook
  deja pasar todo en silencio. Confirmarlo en Customize, Hooks, Execution Log.
"""

import json
import re
import sys
from pathlib import PurePath

SALTEO = re.compile(
    r"\bmark\.(?:skip|skipif|xfail)\b"  # pytest.mark.skip y también «from pytest import mark»
    r"|\bpytest\.(?:skip|xfail)\s*\("
    r"|\bunittest\.skip(?:If|Unless)?\b"
    r"|\bSkipTest\b",
)


def responder(permiso, usuario="", agente=""):
    salida = {"permission": permiso}
    if usuario:
        salida["user_message"] = usuario
    if agente:
        salida["agent_message"] = agente
    # ASCII con escapes \uXXXX: con otra codificación de consola, un deny no se convierte en allow.
    print(json.dumps(salida))
    sys.exit(0)


def es_archivo_de_tests(ruta):
    """True si la ruta es de tests de la aplicación: carpeta tests/, test_*.py o conftest.py."""
    p = PurePath(ruta.replace("\\", "/"))
    if ".cursor" in p.parts or ".claude" in p.parts:
        return False
    return "tests" in p.parts[:-1] or p.name == "conftest.py" or (p.name.startswith("test_") and p.suffix == ".py")


def textos_del_evento(evento):
    """Separa rutas y contenido sin depender del nombre exacto de los campos.

    Una cadena es ruta si su clave tiene «path», «file» o «target»; el resto de las cadenas es
    contenido que se va a escribir.
    """
    rutas, contenido = [], []

    def recorrer(valor, clave=""):
        if isinstance(valor, dict):
            for k, v in valor.items():
                recorrer(v, k)
        elif isinstance(valor, list):
            for v in valor:
                recorrer(v, clave)
        elif isinstance(valor, str):
            k = clave.lower()
            if "path" in k or k in ("file", "target"):
                rutas.append(valor)
            else:
                contenido.append(valor)

    recorrer(evento.get("tool_input", evento))
    return rutas, contenido


def decidir(rutas, contenido):
    """Devuelve (permiso, motivo). Separada de main para poder testearla."""
    if not any(es_archivo_de_tests(r) for r in rutas):
        return "allow", ""
    hallado = next((m.group(0) for texto in contenido if (m := SALTEO.search(texto))), None)
    if hallado:
        return "deny", f"agrega «{hallado}» a un archivo de tests"
    return "allow", ""


def main():
    try:
        evento = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        responder("allow")
    rutas, contenido = textos_del_evento(evento)
    permiso, motivo = decidir(rutas, contenido)
    if permiso == "deny":
        responder(
            "deny",
            f"Hook tests_sin_skip: {motivo}. Los tests no se saltean ni se marcan como fallo esperado.",
            "No saltees ni debilites tests para que la suite pase. Arreglá el código o proponé el cambio "
            "del test y esperá el OK de una persona del equipo.",
        )
    responder("allow")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:  # falla abierto
        responder("allow")
