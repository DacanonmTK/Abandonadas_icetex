"""Servidor local de la pantalla: http.server en 127.0.0.1 con token por sesión (patrón de OPS, RG-009).

Los datos no salen del equipo: solo escucha en 127.0.0.1, exige el token en cada petición y comprueba
Host y Origin. No hay CDN ni recursos externos.
"""
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from ..comun.errores import ErrorNegocio, ErrorSistema
from ..ejecucion import MAX_BYTES

ESTATICOS = Path(__file__).resolve().parent / "static"
TIPOS = {"app.js": "text/javascript", "estilos.css": "text/css", "logo-teknei.png": "image/png", "icono.png": "image/png"}
MAX_JSON = 64 * 1024
SEGUNDOS_TRAS_CERRAR = 5
SEGUNDOS_SIN_ACTIVIDAD = 30 * 60
TOPE_ESPERA_CALCULO = 3 * 60 * 60     # RG-010 del plan: nunca se cierra a mitad de un cálculo (hasta 3 h)
PLANTILLAS = Path(__file__).resolve().parents[2] / "plantillas"
PLANTILLA_DE = {"cuentas": "plantilla_cuentas.xlsx", "tasas": "plantilla_tasas.xlsx"}   # nombre fijo: sin rutas del cliente
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TIPO_DESCARGA = {"va": "text/plain", "reporte": XLSX, "siguiente": XLSX}


class Vigilante:
    """Decide cuándo apagar: ventana cerrada o sin actividad. Nunca a mitad de un cálculo."""

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self.ultima = reloj()
        self.cerrada = self.esperando = None
        self.pedido = False

    def peticion(self):
        self.ultima = self.reloj()
        self.cerrada = None

    def adios(self):
        self.cerrada = self.reloj()

    def debe_cerrar(self, ocupado):
        ahora = self.reloj()
        salir = (self.pedido or (self.cerrada is not None and ahora - self.cerrada > SEGUNDOS_TRAS_CERRAR)
                 or ahora - self.ultima > SEGUNDOS_SIN_ACTIVIDAD)
        if not salir or not ocupado:
            self.esperando = None
            return salir
        if self.esperando is None:
            self.esperando = ahora
        return ahora - self.esperando > TOPE_ESPERA_CALCULO


def _abrir_carpeta(ruta):
    os.startfile(ruta)  # abre el Explorador; la ruta siempre sale del propio motor


class Aplicacion:
    """Traduce las peticiones a llamadas del motor (sin reglas de negocio)."""

    def __init__(self, motor, abrir=_abrir_carpeta):
        self.motor, self.abrir = motor, abrir
        self.candado = threading.Lock()
        self.vigilante = Vigilante()

    def accion(self, d):
        """Devuelve (código HTTP, cuerpo)."""
        m = self.motor
        acciones = {
            "validar": ((("proceso", str), ("mes", str), ("consecutivo", str)), self._validar),
            "c01": ((("acepta", bool),), m.confirmar_insumo),
            "calcular": ((), m.calcular),
            "c02": ((("decision", str),), m.decidir_sin_tasa),
            "reemplazo": ((("acepta", bool),), m.reemplazo),
            "c03": ((("acepta", bool),), m.confirmar_totales),
            "nuevo": ((), m.nuevo),
            "abrir": ((), self._abrir),
            "cerrar": ((), self._cerrar),
        }
        if not isinstance(d, dict) or d.get("accion") not in acciones:
            return 400, {"error": "Acción no válida"}
        campos, funcion = acciones[d["accion"]]
        if not all(isinstance(d.get(c), t) for c, t in campos):
            return 400, {"error": "Acción no válida"}
        try:
            with self.candado:
                funcion(*[d[c] for c, _ in campos])
        except (ErrorNegocio, ErrorSistema) as e:
            return 400, {"error": str(e)}
        except OSError:
            return 500, {"error": "No se pudo completar la acción. Revise la carpeta y vuelva a intentar"}
        return 200, {}

    def _validar(self, proceso, mes, consecutivo):
        self.motor.fijar_periodo(mes, consecutivo, proceso)
        self.motor.validar()

    def _abrir(self):
        carpeta = self.motor.carpeta_salida()
        if not carpeta or not carpeta.is_dir():
            raise ErrorNegocio("Todavía no hay una carpeta de salida")
        self.abrir(str(carpeta))

    def _cerrar(self):
        self.vigilante.pedido = True


class _Cuerpo:
    """Lee el cuerpo de la petición sin pasarse del largo declarado."""

    def __init__(self, flujo, largo):
        self.flujo, self.resta = flujo, largo

    def read(self, n):
        b = self.flujo.read(min(n, self.resta)) if self.resta else b""
        self.resta -= len(b)
        return b

    def descartar(self):
        """El cuerpo se consume antes de responder: si queda sin leer, Windows corta la conexión."""
        while self.resta and self.read(65536):
            pass


class Manejador(BaseHTTPRequestHandler):
    server_version = "ReliquidadorICETEX"
    sys_version = ""
    timeout = 120

    def log_message(self, *args):  # sin ruido en consola; el detalle va al registro
        pass

    def _responder(self, codigo, cuerpo, tipo="application/json", extra=()):
        if not isinstance(cuerpo, bytes):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        for nombre, valor in extra:
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(cuerpo)

    def _autorizado(self, consulta):
        """RG-009: Host propio, Origin propio (si viene) y token en cada petición."""
        validos = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if self.headers.get("Host") not in validos:
            return False
        origen = self.headers.get("Origin")
        if origen and urlsplit(origen).netloc not in validos:
            return False
        token = self.headers.get("X-Token") or consulta.get("t", [""])[0]
        return secrets.compare_digest(token.encode(), self.server.token.encode())

    def do_GET(self):
        url = urlsplit(self.path)
        if not self._autorizado(parse_qs(url.query)):
            return self._responder(403, {"error": "No autorizado"})
        app = self.server.app
        app.vigilante.peticion()
        if url.path == "/":
            html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
            return self._responder(200, html.replace("{{TOKEN}}", self.server.token).encode("utf-8"), "text/html")
        if url.path[1:] in TIPOS:
            return self._responder(200, (ESTATICOS / url.path[1:]).read_bytes(), TIPOS[url.path[1:]])
        if url.path == "/api/inicio":
            return self._responder(200, app.motor.inicio_datos())
        if url.path == "/api/estado":
            return self._responder(200, app.motor.estado())
        if url.path.startswith("/api/plantilla/"):
            nombre = PLANTILLA_DE.get(url.path.rsplit("/", 1)[1])
            try:
                datos = (PLANTILLAS / nombre).read_bytes()
            except (TypeError, OSError):
                return self._responder(404, {"error": "No se encontró la plantilla"})
            return self._responder(200, datos, XLSX, [("Content-Disposition", f"attachment; filename={nombre}")])
        if url.path.startswith("/api/descarga/"):
            try:
                ruta = app.motor.salida_de(url.path.rsplit("/", 1)[1])      # solo con CORRIDA_TERMINADA y C-03
                datos = ruta.read_bytes()
            except ErrorNegocio as e:
                return self._responder(403, {"error": str(e)})
            except OSError:
                return self._responder(404, {"error": "No se encontró el archivo"})
            return self._responder(200, datos, TIPO_DESCARGA[url.path.rsplit("/", 1)[1]],
                                   [("Content-Disposition", f"attachment; filename*=UTF-8''{quote(ruta.name)}")])
        return self._responder(404, {"error": "No existe"})

    def do_POST(self):
        url = urlsplit(self.path)
        consulta = parse_qs(url.query)
        try:
            largo = int(self.headers.get("Content-Length", ""))
        except ValueError:
            largo = -1
        if not 0 <= largo <= MAX_BYTES + MAX_JSON:
            return self._responder(411, {"error": "Petición no válida"})
        cuerpo = _Cuerpo(self.rfile, largo)
        try:
            codigo, respuesta = self._post(url.path, consulta, cuerpo, largo)
        finally:
            cuerpo.descartar()
        return self._responder(codigo, respuesta)

    def _post(self, ruta, consulta, cuerpo, largo):
        if not self._autorizado(consulta):
            return 403, {"error": "No autorizado"}
        app = self.server.app
        if ruta == "/api/adios":
            app.vigilante.adios()
            return 200, {}
        app.vigilante.peticion()
        if ruta == "/api/subir":
            try:
                with app.candado:
                    app.motor.recibir(consulta.get("tipo", [""])[0], consulta.get("nombre", [""])[0], cuerpo, largo)
            except (ErrorNegocio, ErrorSistema) as e:
                return 400, {"error": str(e)}
            app.vigilante.peticion()
            return 200, {}
        if ruta != "/api/accion":
            return 404, {"error": "No existe"}
        try:
            if not 0 < largo <= MAX_JSON or not self.headers.get("Content-Type", "").startswith("application/json"):
                raise ValueError
            datos = json.loads(cuerpo.read(largo))
        except ValueError:
            return 400, {"error": "Petición no válida"}
        return app.accion(datos)


def crear_servidor(app):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)  # puerto libre al azar
    s.daemon_threads = True
    s.app = app
    s.token = secrets.token_urlsafe(32)
    return s


def url_de(s):
    return f"http://127.0.0.1:{s.server_port}/?t={s.token}"


def servir(s):
    """Atiende hasta que el Vigilante pida cerrar; luego espera al motor."""
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        while not s.app.vigilante.debe_cerrar(s.app.motor.ocupado):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        s.shutdown()
        s.server_close()
        s.app.motor.cerrar()
