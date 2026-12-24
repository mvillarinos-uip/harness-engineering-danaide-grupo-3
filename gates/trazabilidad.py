"""Gate de trazabilidad: una fase tachada en el backlog tiene un test por criterio.

Uso: python gates/trazabilidad.py
Lee specs/backlog.md. Para cada fase tachada ([x]) busca su spec y exige un test test_r<n>_... por
cada criterio R<n>. Si falta alguno, sale con 1: la casilla dice «terminado» y los tests no.
Las fases sin tachar no frenan: se informa su cobertura como aviso.

Cómo vincula cada criterio con su test:
- Si el tasks.md de la fase (junto al spec) tiene la sección «Trazabilidad» con la tabla criterio →
  test (`archivo.py::test_r<n>_...`), vincula por fase: cada criterio necesita, en su fila, un test
  que exista en ese archivo y lleve su id. Una fila que apunta a un test que no existe también frena.
- Si no, vincula por nombre en todo el repo, como verificar_cierre.py de cerrar-fase: un test_r3_...
  de cualquier fase cubre el R3 de otra. Se avisa.

Corre en el CI para todos, no solo cuando alguien se acuerda de llamar la skill. Que el test de verdad
cubra el criterio lo sigue mirando una persona en el PR.
"""
import os
import re
import sys
from pathlib import Path

BACKLOG = Path("specs/backlog.md")
# Carpetas que no son del proyecto: el kit trae sus propios tests con nombres test_r<n>.
EXCLUIR = (".cursor", ".git", "gates", "evals", ".venv", "venv", "node_modules")

FASE = re.compile(r"^\s*[-*]\s+\[(?P<marca>[ xX])\]\s+(?P<resto>.*)$", re.M)
CLAVE = re.compile(r"MDA-\d+", re.I)
LINK_SPEC = re.compile(r"\]\(([^)]*spec\.md)\)")
CRITERIO = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?R(\d+)(?:\*\*|\s*[.:)–—-])", re.M | re.I)
TEST_POR_NOMBRE = re.compile(r"^\s*(?:async\s+)?def\s+test_r(\d+)(?:_|\()", re.M | re.I)

# La tabla de trazabilidad de la fase, en el tasks.md junto al spec (formato de specs/006-sla-vencido):
# «| R3 | `test_x.py::test_r3_...`<br>`test_y.py::test_r3_...` |». La ruta va desde tests/ o desde la raíz.
CARPETA_TESTS = Path("tests")
SECCION_TABLA = re.compile(r"^#{2,4}\s.*trazabilidad.*$", re.M | re.I)
SECCION_SIGUIENTE = re.compile(r"^#{1,4}\s", re.M)
FILA_TABLA = re.compile(r"^\s*\|\s*(?:\*\*)?R(\d+)(?:\*\*)?\s*\|(?P<tests>.*)$", re.M | re.I)
REFERENCIA = re.compile(r"`([^`\s]+\.py)::([^`\s]+)`")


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


def tabla_de(spec):
    """{criterio: [(archivo, test), ...]} de la tabla de trazabilidad del tasks.md de la fase, o None."""
    tareas = spec.parent / "tasks.md"
    if not tareas.exists():
        return None
    texto = tareas.read_text(encoding="utf-8", errors="ignore")
    titulo = SECCION_TABLA.search(texto)
    if not titulo:
        return None
    seccion = texto[titulo.end():]
    siguiente = SECCION_SIGUIENTE.search(seccion)
    tabla = {}
    for fila in FILA_TABLA.finditer(seccion[:siguiente.start()] if siguiente else seccion):
        tabla.setdefault(int(fila.group(1)), []).extend(REFERENCIA.findall(fila.group("tests")))
    return tabla or None


def definido(archivo, test):
    """True si el test está definido en el archivo (ruta desde tests/ o desde la raíz del repo)."""
    nombre = test.split("::")[-1].split("[")[0]
    for ruta in (CARPETA_TESTS / archivo, Path(archivo)):
        if ruta.is_file():
            texto = ruta.read_text(encoding="utf-8", errors="ignore")
            return re.search(rf"^\s*(?:async\s+)?def\s+{re.escape(nombre)}\s*\(", texto, re.M) is not None
    return False


def lleva_id(test, n):
    """True si el nombre lleva el id del criterio: test_r3_..., o test_r2_r3_... si cubre varios."""
    return re.match(rf"test(?:_r\d+)*_r{n}(?:_|\[|$)", test.split("::")[-1], re.I) is not None


def revisar_tabla(criterios, tabla):
    """(criterios sin un test válido en su fila, filas rotas). Un test es válido si existe en su
    archivo y lleva el id de su fila; si no, la fila apunta a algo que no es lo que dice."""
    validos = {n: [definido(archivo, test) and lleva_id(test, n) for archivo, test in refs]
               for n, refs in tabla.items()}
    rotas = [f"R{n} → {archivo}::{test}" for n, refs in sorted(tabla.items())
             for (archivo, test), ok in zip(refs, validos[n]) if not ok]
    return criterios - {n for n, oks in validos.items() if any(oks)}, rotas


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
        if tabla is None:
            faltan, rotas, vinculo = criterios - cubiertos, [], "por número"
        else:
            (faltan, rotas), vinculo = revisar_tabla(criterios, tabla), "por la tabla de tasks.md"
        if tachada and (faltan or rotas):
            if faltan:
                anotar("error", f"{clave} está tachada y le faltan tests: {lista(faltan)}.")
            if rotas:
                anotar("error", f"{clave}: la tabla de trazabilidad apunta a tests que no existen o no llevan "
                                f"el id de su fila: {'; '.join(rotas)}.")
            fallas += 1
        elif tachada:
            print(f"{clave}: tachada, {len(criterios)} criterios con test ({vinculo}).")
            if tabla is None:
                anotar("notice", f"{clave}: sin tabla de trazabilidad en su tasks.md, se vincula por número "
                                 "y un test_r<n> de otra fase cuenta.")
        elif criterios and not faltan and not rotas and clave.lower() in rama.lower():
            anotar("warning", f"{clave}: todos los criterios tienen test y la casilla sigue sin tachar. "
                              "Si este PR cierra la fase, se tacha en el mismo PR.")
        elif criterios:
            rotas_txt = f" Filas rotas: {'; '.join(rotas)}." if rotas else ""
            anotar("notice", f"{clave} (sin tachar): con test {lista(criterios - faltan)}; "
                             f"sin test {lista(faltan)}.{rotas_txt}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
