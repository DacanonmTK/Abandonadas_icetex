import http.client
import json
import threading

import pytest

from reliquidador_icetex.comun.config import Config
from reliquidador_icetex.ejecucion import Motor
from reliquidador_icetex.ui import servidor
from reliquidador_icetex.ui.servidor import Aplicacion, Vigilante, crear_servidor
from tests.datos import PLANTILLA_TASAS


@pytest.fixture
def srv(tmp_path):
    s = crear_servidor(Aplicacion(Motor(Config(tmp_path / "local"))))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.shutdown()
    s.server_close()


def pedir(s, ruta, token=True, host=None, metodo="GET", cuerpo=None, cabeceras=None):
    c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)
    h = {"Host": host or f"127.0.0.1:{s.server_port}", **(cabeceras or {})}
    if token:
        h["X-Token"] = s.token
    c.request(metodo, ruta, body=cuerpo, headers=h)
    r = c.getresponse()
    datos = r.read()
    c.close()
    return r.status, datos


def test_RG_009_rechaza_sin_token(srv):
    assert pedir(srv, "/api/estado", token=False)[0] == 403
    assert pedir(srv, "/", token=False)[0] == 403
    assert pedir(srv, "/api/estado")[0] == 200


def test_RG_009_rechaza_token_equivocado(srv):
    assert pedir(srv, "/api/estado?t=otro", token=False)[0] == 403
    assert pedir(srv, f"/api/estado?t={srv.token}", token=False)[0] == 200


def test_RG_009_rechaza_host_ajeno(srv):
    assert pedir(srv, "/api/estado", host="evil.example.com")[0] == 403


def test_RG_009_rechaza_origen_ajeno(srv):
    assert pedir(srv, "/api/estado", cabeceras={"Origin": "http://evil.example.com"})[0] == 403


def test_RG_009_solo_escucha_en_loopback(srv):
    assert srv.server_address[0] == "127.0.0.1"


def test_pagina_y_estaticos_sin_recursos_externos(srv):
    estado, html = pedir(srv, "/")
    assert estado == 200 and b"http://" not in html.replace(b"http://www.w3.org", b"") and b"https://" not in html
    assert srv.token.encode() in html
    for nombre in ("app.js", "estilos.css", "logo-teknei.png", "icono.png"):
        assert pedir(srv, f"/{nombre}")[0] == 200


def test_accion_invalida_y_json_mal_formado(srv):
    h = {"Content-Type": "application/json"}
    assert pedir(srv, "/api/accion", metodo="POST", cuerpo=b"{no es json", cabeceras=h)[0] == 400
    estado, cuerpo = pedir(srv, "/api/accion", metodo="POST", cuerpo=json.dumps({"accion": "borrar_todo"}).encode(), cabeceras=h)
    assert estado == 400 and json.loads(cuerpo)["error"]


def test_subir_rechaza_lo_que_no_es_excel(srv):
    estado, cuerpo = pedir(srv, "/api/subir?tipo=cuentas&nombre=virus.exe", metodo="POST", cuerpo=b"MZ")
    assert estado == 400 and "Excel" in json.loads(cuerpo)["error"]


def test_plantillas_se_descargan_con_token_y_la_pagina_las_ofrece(srv):
    for tipo in ("cuentas", "tasas") if PLANTILLA_TASAS.exists() else ("cuentas",):
        estado, datos = pedir(srv, f"/api/plantilla/{tipo}")
        assert estado == 200 and datos[:2] == b"PK"                 # un .xlsx es un zip
        assert pedir(srv, f"/api/plantilla/{tipo}", token=False)[0] == 403
        assert f"api/plantilla/{tipo}?t={srv.token}".encode() in pedir(srv, "/")[1]
    assert pedir(srv, "/api/plantilla/../../main.py")[0] == 404
    assert pedir(srv, "/api/plantilla/otra")[0] == 404


def test_descarga_bloqueada_sin_confirmar(srv):
    assert pedir(srv, "/api/descarga/va")[0] == 403


def test_RG_010_no_cierra_calculando():
    t = [0.0]
    v = Vigilante(reloj=lambda: t[0])
    t[0] = servidor.SEGUNDOS_SIN_ACTIVIDAD + 1          # sin actividad…
    assert v.debe_cerrar(ocupado=False) is True
    assert v.debe_cerrar(ocupado=True) is False         # …pero calculando no se cierra
    t[0] += servidor.TOPE_ESPERA_CALCULO + 1
    assert v.debe_cerrar(ocupado=True) is True           # tope de seguridad


def test_RG_010_cerrar_la_ventana_cierra_tras_unos_segundos():
    t = [0.0]
    v = Vigilante(reloj=lambda: t[0])
    v.adios()
    t[0] += servidor.SEGUNDOS_TRAS_CERRAR + 1
    assert v.debe_cerrar(False) and not Vigilante(reloj=lambda: t[0]).debe_cerrar(False)


def test_icono_de_la_ventana_y_boton_salir_en_la_pagina(srv):
    _, html = pedir(srv, "/")
    assert b'rel="icon"' in html and b"icono.png?t=" in html            # sin icono Edge muestra el globo
    estado, png = pedir(srv, "/icono.png")
    assert estado == 200 and png[:8] == b"\x89PNG\r\n\x1a\n"
    _, js = pedir(srv, "/app.js")
    assert b'accion("cerrar")' in js and b'"Salir"' in js


def test_accion_cerrar_pide_apagar(srv):
    h = {"Content-Type": "application/json"}
    assert pedir(srv, "/api/accion", metodo="POST", cuerpo=json.dumps({"accion": "cerrar"}).encode(), cabeceras=h)[0] == 200
    assert srv.app.vigilante.pedido is True
