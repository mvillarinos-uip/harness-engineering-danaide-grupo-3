"""Gate de humo: la aplicación de verdad, con Docker Compose y PostgreSQL.

Uso, con los servicios ya levantados (docker compose up --build -d): python gates/humo.py
Sigue la prueba de humo del README contra http://127.0.0.1:8000 y sale con 1 en el primer paso que
no da lo esperado. Tarda hasta un minuto y medio, porque espera una pasada del verificador.

Cubre lo que los tests no ven, porque corren con SQLite: que la imagen arranca, que el esquema se
crea en PostgreSQL, que el servicio `verificador` marca solo y que dos escalamientos simultáneos no se
pisan. Los otros cruces (cierre, asignación, respuesta, verificador) no los prueba. Solo usa datos sintéticos y crea tickets: no correrlo contra una base que importe.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

URL = "http://127.0.0.1:8000"
RESPONSABLE = "Laura Gomez"
ESPERA_ARRANQUE = 60
# El verificador pasa cada 60 s más lo que tarda la pasada (límite conocido de R5 de MDA-6).
DEMORA_MAXIMA = 65
# Uno es normal: la API y el verificador pueden chocar al crear las tablas en una base vacía.
REINICIOS_MAXIMOS = 1


def pedir(metodo, ruta, cuerpo=None):
    """Devuelve (código, JSON) de la API."""
    pedido = urllib.request.Request(
        URL + ruta,
        method=metodo,
        data=None if cuerpo is None else json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=30) as respuesta:
            return respuesta.status, json.load(respuesta)
    except urllib.error.HTTPError as error:
        texto = error.read().decode("utf-8", "replace")
        try:
            return error.code, json.loads(texto)
        except ValueError:
            return error.code, {"texto": texto}


def sql(sentencia):
    """Comando de Compose que corre la sentencia en la base."""
    return ["docker", "compose", "exec", "-T", "db", "psql", "-U", "mesa", "-d", "mesa_ayuda",
            "-v", "ON_ERROR_STOP=1", "-qtAc", sentencia]


def consultar(sentencia):
    return subprocess.run(sql(sentencia), capture_output=True, text=True, check=True).stdout.strip()


def esperar_sesiones(paso, condicion, cantidad):
    """Espera hasta que esa cantidad de sesiones de la base cumpla la condición."""
    for _ in range(20):
        sesiones = consultar(f"SELECT count(*) FROM pg_stat_activity WHERE {condicion}")
        if sesiones == str(cantidad):
            break
        time.sleep(0.1)
    verificar(paso, sesiones, str(cantidad))


def verificar(paso, obtenido, esperado):
    if obtenido != esperado:
        print(f"MAL {paso}: dio {obtenido!r}, se esperaba {esperado!r}")
        sys.exit(1)
    print(f"ok  {paso}")


def esperar_api():
    limite = time.monotonic() + ESPERA_ARRANQUE
    while time.monotonic() < limite:
        try:
            if pedir("GET", "/salud") == (200, {"estado": "ok"}):
                print("ok  la API responde en /salud")
                return
        except OSError:
            pass
        time.sleep(1)
    print(f"MAL la API no respondió en {ESPERA_ARRANQUE} s")
    sys.exit(1)


def crear(prioridad="media", asignado=True):
    codigo, ticket = pedir("POST", "/tickets", {
        "nombre_cliente": "Ana", "contacto_cliente": "ana@ejemplo.com", "categoria": "consulta",
        "prioridad": prioridad, "descripcion": "Prueba de humo",
    })
    if codigo != 201:
        verificar("crear un ticket", (codigo, ticket), 201)
    if asignado:
        codigo, ticket = pedir("PUT", f"/tickets/{ticket['id']}/responsable", {"nombre": RESPONSABLE})
        if codigo != 200:
            verificar("asignar un ticket", (codigo, ticket), 200)
    return ticket


def recorrido():
    """Crear, listar, asignar, responder, escalar y cerrar, con sus rechazos."""
    ticket = crear(asignado=False)
    ruta = f"/tickets/{ticket['id']}"
    verificar("un ticket nuevo está abierto y en nivel 1", (ticket["estado"], ticket["nivel"]), ("abierto", 1))
    creado, *vencen = (datetime.fromisoformat(ticket[c])
                       for c in ("creado_en", "vence_primera_respuesta", "vence_resolucion"))
    verificar("con prioridad media vence a las 4 y a las 24 horas",
              [(v - creado).total_seconds() / 3600 for v in vencen], [4, 24])
    verificar("el listado lo trae", ticket["id"] in [t["id"] for t in pedir("GET", "/tickets")[1]], True)

    respuesta = {"autor": RESPONSABLE, "texto": "Ya lo revisamos"}
    verificar("sin responsable no se responde", pedir("POST", f"{ruta}/respuestas", respuesta)[0], 409)
    codigo, asignado = pedir("PUT", f"{ruta}/responsable", {"nombre": RESPONSABLE})
    verificar("asignar lo deja en curso", (codigo, asignado.get("estado")), (200, "en curso"))
    verificar("el responsable responde", pedir("POST", f"{ruta}/respuestas", respuesta)[0], 201)
    verificar("otra persona no", pedir("POST", f"{ruta}/respuestas", {**respuesta, "autor": "Pedro"})[0], 409)

    niveles = [pedir("POST", f"{ruta}/escalamiento") for _ in range(3)]
    verificar("escalar sube a 2 y a 3, y ahí se rechaza",
              [niveles[0][1].get("nivel"), niveles[1][1].get("nivel"), niveles[2][0]], [2, 3, 409])

    codigo, cerrado = pedir("POST", f"{ruta}/cierre", {"autor": RESPONSABLE, "nota": "Se cambio el toner"})
    verificar("el responsable lo cierra", (codigo, cerrado.get("estado")), (200, "cerrado"))
    verificar("cerrado no se responde ni se asigna",
              [pedir("POST", f"{ruta}/respuestas", respuesta)[0],
               pedir("PUT", f"{ruta}/responsable", {"nombre": "Pedro"})[0]], [409, 409])
    consultado = pedir("GET", ruta)[1]
    verificar("la consulta trae responsable, respuestas y nota de cierre",
              (consultado.get("responsable"), len(consultado.get("respuestas", [])), consultado.get("nota_cierre")),
              (RESPONSABLE, 1, "Se cambio el toner"))


def choque():
    """Dos escalamientos a la vez: otra sesión retiene el ticket para que los dos se crucen seguro."""
    ticket = crear()
    retener = subprocess.Popen(sql(
        f"BEGIN; SELECT 1 FROM tickets WHERE id = '{ticket['id']}' FOR UPDATE; SELECT pg_sleep(12); COMMIT;"
    ), stdout=subprocess.DEVNULL)
    esperar_sesiones("otra sesión retiene el ticket", "wait_event = 'PgSleep'", 1)
    with ThreadPoolExecutor(2) as hilos:
        pedidos = [hilos.submit(pedir, "POST", f"/tickets/{ticket['id']}/escalamiento") for _ in range(2)]
        esperar_sesiones("los dos escalamientos esperan a la vez", "wait_event_type = 'Lock'", 2)
        codigos = [p.result()[0] for p in pedidos]
    verificar("la otra sesión soltó el ticket", retener.wait(timeout=30), 0)
    nivel = pedir("GET", f"/tickets/{ticket['id']}")[1]["nivel"]
    verificar("dos escalamientos a la vez suben dos niveles", (codigos, nivel), ([200, 200], 3))


def preparar_vencido():
    """Un ticket cuya primera respuesta vence enseguida."""
    ticket = crear(prioridad="alta")
    subprocess.run(sql(
        "UPDATE tickets SET vence_primera_respuesta = now() + interval '2 seconds' "
        f"WHERE id = '{ticket['id']}'"), check=True, stdout=subprocess.DEVNULL)
    return ticket["id"]


def esperar_marca(ticket_id):
    """El servicio `verificador` lo marca y lo escala solo; la vista de Operaciones lo muestra."""
    limite = time.monotonic() + DEMORA_MAXIMA + 10
    while True:
        vencido = next((t for t in pedir("GET", "/tickets/vencidos")[1] if t["id"] == ticket_id), None)
        if vencido or time.monotonic() > limite:
            break
        time.sleep(2)
    verificar("el verificador marcó el ticket vencido", vencido is not None, True)
    marca = vencido["marcas"][0]
    verificar("la marca escala de 1 a 2",
              (marca["sla"], marca["nivel_antes"], marca["nivel_despues"], vencido["nivel"]),
              ("primera_respuesta", 1, 2, 2))
    demora = (datetime.fromisoformat(marca["marcado_en"])
              - datetime.fromisoformat(vencido["vence_primera_respuesta"])).total_seconds()
    verificar(f"tardó {demora:.1f} s desde el vencimiento (máximo {DEMORA_MAXIMA})",
              0 <= demora <= DEMORA_MAXIMA, True)


def sin_reinicios_de_mas():
    """Los servicios se reinician si fallan: un gate en verde no puede tapar uno que se cae seguido."""
    for servicio in ("api", "verificador"):
        contenedor = subprocess.run(["docker", "compose", "ps", "-q", servicio],
                                    capture_output=True, text=True, check=True).stdout.strip()
        reinicios = int(subprocess.run(["docker", "inspect", "-f", "{{.RestartCount}}", contenedor],
                                       capture_output=True, text=True, check=True).stdout)
        verificar(f"{servicio}: {reinicios} reinicios (máximo {REINICIOS_MAXIMOS})",
                  reinicios <= REINICIOS_MAXIMOS, True)


def main():
    esperar_api()
    vencido = preparar_vencido()  # primero, así el resto corre mientras vence
    recorrido()
    choque()
    esperar_marca(vencido)
    sin_reinicios_de_mas()
    print("Prueba de humo completa.")


if __name__ == "__main__":
    main()
