"""Gate de trazabilidad: una fase tachada en el backlog tiene un test por criterio.

Uso: python gates/trazabilidad.py
Lee specs/backlog.md. Para cada fase tachada ([x]) busca su spec y exige un test test_r<n>_... por
cada criterio R<n>. Si falta alguno, sale con 1: la casilla dice «terminado» y los tests no.
Las fases sin tachar no frenan: se informa su cobertura como aviso.

Cómo vincula cada criterio con su test:
- Si el tasks.md de la fase (junto al spec) tiene una sección «Trazabilidad» con la tabla criterio →
  test (`archivo.py::test_r<n>_...`), usa lo que declara la tabla: cada criterio necesita, en su
  fila, un test definido en ese archivo de tests y cuyo nombre lleve su id. Una tabla sin filas
  legibles, o una fila que apunta a un test que no existe, también frena una fase tachada.
- Si no hay sección, vincula por nombre en todo el repo, como verificar_cierre.py de cerrar-fase:
  un test_r3_... de cualquier fase cubre el R3 de otra. Se avisa.

Corre en el CI para todos, no solo cuando alguien se acuerda de llamar la skill. Que el test sea de
la fase y de verdad cubra el criterio lo sigue mirando una persona en el PR.
"""
import ast
import os
import re
import sys
from pathlib import Path

BACKLOG = Path("specs/backlog.md")
# Carpetas que no son del proyecto: el kit trae sus propios tests con nombres test_r<n>.
EXCLUIR = (".cursor", ".claude", ".git", "gates", "evals", ".venv", ".venv-inspect", "venv", "node_modules")

FASE = re.compile(r"^\s*[-*]\s+\[(?P<marca>[ xX])\]\s+(?P<resto>.*)$", re.M)
CLAVE = re.compile(r"MDA-\d+", re.I)
LINK_SPEC = re.compile(r"\]\(([^)]*spec\.md)\)")
CRITERIO = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?R(\d+)(?:\*\*|\s*[.:)–—-])", re.M | re.I)
TEST_POR_NOMBRE = re.compile(r"^\s*(?:async\s+)?def\s+test_r(\d+)(?:_|\()", re.M | re.I)

# La tabla de trazabilidad de la fase, en el tasks.md junto al spec (formato de specs/006-sla-vencido):
# «| R3 | `test_x.py::test_r3_...`<br>`test_y.py::Clase::test_r3_...` |». La ruta va desde tests/ o
# desde la raíz.
CARPETA_TESTS = Path("tests")
TITULO = re.compile(r"^(#{1,6})\s+(.*)$", re.M)
BLOQUE_DE_CODIGO = re.compile(r"^```.*?^```[^\n]*$", re.M | re.S)
FILA_TABLA = re.compile(r"^\s*\|\s*[`*]*R(\d+)[`*.]*\s*\|(?P<tests>.*)$", re.M | re.I)
REFERENCIA = re.compile(r"`([^`\s]+\.py)::([^`]+?)`")


def anotar(nivel, mensaje):
    """Anotación de GitHub Actions (aparece en el PR); en local, una línea legible."""
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::{nivel}::{mensaje}")
    else:
        print(f"[{nivel}] {mensaje}")


def fases(backlog):
    for m in FASE.finditer(backlog):
        clave = CLAVE.search(m.group("resto"))
        if clave:
            link = LINK_SPEC.search(m.group("resto"))
            yield clave.group(0).upper(), m.group("marca").lower() == "x", link.group(1) if link else None


def spec_de(clave, link):
    """El spec de la fase: el del link del backlog o el que nombra la clave en su encabezado."""
    if link:
        ruta = (BACKLOG.parent / link).resolve()
        if ruta.exists():
            return ruta
    propia = re.compile(rf"(?<![\w-]){clave}(?!\d)", re.I)
    for spec in sorted(Path("specs").glob("*/spec.md")):
        encabezado = spec.read_text(encoding="utf-8", errors="ignore").splitlines()[:5]
        if any(propia.search(linea) for linea in encabezado):
            return spec
    return None


def tests_por_criterio():
    cubiertos = set()
    for archivo in Path(".").rglob("test_*.py"):
        if any(parte in EXCLUIR for parte in archivo.parts):
            continue
        texto = archivo.read_text(encoding="utf-8", errors="ignore")
        cubiertos.update(int(n) for n in TEST_POR_NOMBRE.findall(texto))
    return cubiertos


def tareas_de(spec):
    return spec.parent / "tasks.md"


def secciones_de_trazabilidad(texto):
    """El texto de cada sección cuyo título nombra la trazabilidad, hasta el próximo título de su nivel
    o de uno más alto: una subsección no corta la tabla."""
    titulos = list(TITULO.finditer(texto))
    for i, titulo in enumerate(titulos):
        if "trazabilidad" in titulo.group(2).lower():
            nivel = len(titulo.group(1))
            fin = next((t.start() for t in titulos[i + 1:] if len(t.group(1)) <= nivel), len(texto))
            yield texto[titulo.end():fin]


def tabla_de(spec):
    """{criterio: [(archivo, test), ...]} de la tabla de trazabilidad del tasks.md de la fase.

    None si el tasks.md no tiene sección de trazabilidad; {} si la tiene y no se lee ninguna fila."""
    tareas = tareas_de(spec)
    if not tareas.exists():
        return None
    texto = BLOQUE_DE_CODIGO.sub("", tareas.read_text(encoding="utf-8", errors="ignore"))
    secciones = list(secciones_de_trazabilidad(texto))
    if not secciones:
        return None
    tabla = {}
    for seccion in secciones:
        for fila in FILA_TABLA.finditer(seccion):
            tabla.setdefault(int(fila.group(1)), []).extend(REFERENCIA.findall(fila.group("tests")))
    return tabla


def funciones(arbol, clases):
    """Nombres de las funciones definidas en el módulo o, si se nombran clases, dentro de esa clase."""
    cuerpo = arbol.body
    for clase in clases:
        cuerpo = next((n.body for n in cuerpo if isinstance(n, ast.ClassDef) and n.name == clase), [])
    return {n.name for n in cuerpo if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def definido(archivo, test):
    """True si el test está definido en un archivo de tests que pytest junta (test_*.py, fuera de
    EXCLUIR), con la ruta desde tests/ o desde la raíz. «Clase::test» lo busca dentro de esa clase.
    Lee el código con ast: un def escrito dentro de un string no cuenta."""
    *clases, nombre = test.split("::")
    nombre = nombre.split("[")[0].strip()
    relativa = Path(archivo.replace("\\", "/"))
    for ruta in (CARPETA_TESTS / relativa, relativa):
        if ruta.is_file():
            if not ruta.name.startswith("test_") or any(parte in EXCLUIR for parte in ruta.parts):
                return False
            try:
                arbol = ast.parse(ruta.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                return False
            return nombre in funciones(arbol, clases)
    return False


def lleva_id(test, n):
    """True si el nombre lleva el id del criterio: test_r3_..., o test_r2_r3_... si cubre varios."""
    return re.match(rf"test(?:_r\d+)*_r{n}(?:_|\[|$)", test.split("::")[-1], re.I) is not None


def revisar_tabla(criterios, tabla):
    """(criterios sin un test válido en su fila, problemas de la tabla). Un test es válido si está
    definido en su archivo y su nombre lleva el id de su fila."""
    problemas = [] if tabla else ["la sección de trazabilidad no tiene filas legibles "
                                  "(«| R<n> | `archivo.py::test_r<n>_...` |»)"]
    cubiertos = set()
    for n, referencias in sorted(tabla.items()):
        if not referencias:
            problemas.append(f"la fila R{n} no tiene referencias `archivo.py::test` legibles")
        for archivo, test in referencias:
            if definido(archivo, test) and lleva_id(test, n):
                cubiertos.add(n)
            else:
                problemas.append(f"R{n} → {archivo}::{test} no está definido o no lleva el id R{n}")
    return criterios - cubiertos, problemas


def lista(numeros):
    return ", ".join(f"R{n}" for n in sorted(numeros)) or "ninguno"


def main():
    if not BACKLOG.exists():
        print("Sin specs/backlog.md todavía: nada que verificar.")
        return 0
    cubiertos = tests_por_criterio()
    rama = os.environ.get("GITHUB_HEAD_REF", "")
    fallas = 0
    for clave, tachada, link in fases(BACKLOG.read_text(encoding="utf-8", errors="ignore")):
        spec = spec_de(clave, link)
        if spec is None:
            if tachada:
                anotar("error", f"{clave} está tachada pero no tiene spec en specs/*/spec.md.")
                fallas += 1
            continue
        criterios = {int(n) for n in CRITERIO.findall(spec.read_text(encoding="utf-8", errors="ignore"))}
        tabla = tabla_de(spec)
        tareas = os.path.relpath(tareas_de(spec)).replace("\\", "/")
        if tabla is None:
            faltan, problemas, vinculo = criterios - cubiertos, [], "por número"
        else:
            (faltan, problemas), vinculo = revisar_tabla(criterios, tabla), f"por la tabla de {tareas}"
        if tachada and (faltan or problemas):
            if faltan:
                anotar("error", f"{clave} está tachada y le faltan tests: {lista(faltan)}.")
            if problemas:
                anotar("error", f"{clave}: la tabla de trazabilidad de {tareas} no se puede verificar: "
                                f"{'; '.join(problemas)}.")
            fallas += 1
        elif tachada:
            print(f"{clave}: tachada, {len(criterios)} criterios con test ({vinculo}).")
            if tabla is None:
                anotar("notice", f"{clave}: sin tabla de trazabilidad en {tareas}, así que se vincula por "
                                 "número y un test_r<n> de otra fase cuenta.")
        elif criterios and not faltan and not problemas and clave.lower() in rama.lower():
            anotar("warning", f"{clave}: todos los criterios tienen test y la casilla sigue sin tachar. "
                              "Si este PR cierra la fase, se tacha en el mismo PR.")
        elif criterios:
            detalle = f" Tabla de {tareas}: {'; '.join(problemas)}." if problemas else ""
            anotar("notice", f"{clave} (sin tachar): con test {lista(criterios - faltan)}; "
                             f"sin test {lista(faltan)}.{detalle}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
