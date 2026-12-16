"""Controles humanos C-01, C-02 y C-03 (la pantalla solo traduce a estas acciones)."""
import json
from datetime import date

from reliquidador_icetex.comun.config import Config
from reliquidador_icetex.ejecucion import Motor
from reliquidador_icetex.e3_salidas.resumen import resumir
from reliquidador_icetex.ui.servidor import Aplicacion
from tests.datos import NOMBRES, escribir_insumo, escribir_tasas, fila_cuenta, tablas_ok


def preparar(tmp, filas, tablas=None, nombres=None):
    app = Aplicacion(Motor(Config(tmp / "local")))
    cuentas = escribir_insumo(tmp / "c.xlsx", filas, nombres=nombres)
    tasas = escribir_tasas(tmp / "t.xlsx", tablas or tablas_ok(("2-19",)))
    for tipo, ruta in (("cuentas", cuentas), ("tasas", tasas)):
        with open(ruta, "rb") as f:
            app.motor.recibir(tipo, ruta.name, f, ruta.stat().st_size)
    return app


def validar(app):
    codigo, _ = app.accion({"accion": "validar", "proceso": "ABANDONADAS", "mes": "2026-11", "consecutivo": "41"})
    app.motor.esperar()
    return codigo


def test_C_01_no_calcula_sin_confirmar(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    assert validar(app) == 200 and app.motor.estado()["estado"] == "INSUMO_LISTO"
    codigo, cuerpo = app.accion({"accion": "calcular"})
    assert codigo == 400 and "Confirme" in cuerpo["error"]
    assert app.accion({"accion": "c01", "acepta": False})[0] == 400
    assert app.accion({"accion": "c01", "acepta": True})[0] == 200
    assert app.accion({"accion": "calcular"})[0] == 200


def test_C_01_registra_quien_confirmo(tmp_path):
    app = preparar(tmp_path, [fila_cuenta(), fila_cuenta(cuenta="300000001")])
    validar(app)
    app.accion({"accion": "c01", "acepta": True})
    datos = json.loads(next((tmp_path / "local" / "logs").glob("corrida_*.json")).read_text(encoding="utf-8"))
    d = datos["decisiones"][0]
    assert d["control"] == "C-01" and d["usuario"] and (d["validas"], d["rechazadas"]) == (1, 1) and d["hora"]


def test_C_01_no_calcula_con_insumo_bloqueado(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()], nombres=[n for n in NOMBRES if n != "MAE-SUBPRODU"])
    assert validar(app) == 200                       # la validación arranca y termina bloqueada
    e = app.motor.estado()
    assert e["estado"] == "INSUMO_BLOQUEADO" and "MAE-SUBPRODU" in e["mensaje"]
    assert app.accion({"accion": "c01", "acepta": True})[0] == 400
    assert app.accion({"accion": "calcular"})[0] == 400


def test_validar_exige_mes_y_consecutivo(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    codigo, cuerpo = app.accion({"accion": "validar", "proceso": "ABANDONADAS", "mes": "", "consecutivo": "41"})
    assert codigo == 400 and "Elija el mes" in cuerpo["error"]
    codigo, cuerpo = app.accion({"accion": "validar", "proceso": "ABANDONADAS", "mes": "2026-11", "consecutivo": ""})
    assert codigo == 400 and "consecutivo" in cuerpo["error"]


def _con_sin_tasa(tmp_path):
    tablas = tablas_ok(("2-19",))
    tablas["2-23"] = [(date(2026, 1, 1), [(-9999999999999.99, 4.0, None)])]
    app = preparar(tmp_path, [fila_cuenta(), fila_cuenta(cuenta="200000009", subprod=23)], tablas)
    validar(app)
    app.accion({"accion": "c01", "acepta": True})
    app.accion({"accion": "calcular"})
    app.motor.esperar()
    return app


def test_C_02_sin_tasa_exige_decision(tmp_path):
    app = _con_sin_tasa(tmp_path)
    e = app.motor.estado()
    assert e["estado"] == "REVISION_SIN_TASA" and e["sin_tasa"]["por_llave"][0]["llave"] == "2-23"
    assert not e["descargas"] and not list((tmp_path / "local" / "salida").rglob("VA*"))   # nada se genera sin decidir
    assert app.accion({"accion": "c02", "decision": "quizas"})[0] == 400
    assert app.accion({"accion": "c02", "decision": "continuar"})[0] == 200
    app.motor.esperar()
    e = app.motor.estado()
    assert e["estado"] == "CORRIDA_TERMINADA" and e["resumen"]["en_archivo"] == 1 and e["resumen"]["sin_tasa"] == 1
    datos = json.loads(next((tmp_path / "local" / "logs").glob("corrida_*.json")).read_text(encoding="utf-8"))
    c02 = [d for d in datos["decisiones"] if d["control"] == "C-02"][0]
    assert c02["decision"] == "continuar" and c02["fuera"] == 1 and c02["usuario"]


def test_C_02_corregir_vuelve_a_cargar_tasas(tmp_path):
    app = _con_sin_tasa(tmp_path)
    assert app.accion({"accion": "c02", "decision": "corregir"})[0] == 200
    e = app.motor.estado()
    assert e["estado"] == "ESPERANDO_ARCHIVOS" and "tasas" not in e["archivos"] and "cuentas" in e["archivos"]


def test_C_02_se_omite_sin_cuentas_sin_tasa(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    validar(app)
    app.accion({"accion": "c01", "acepta": True})
    app.accion({"accion": "calcular"})
    app.motor.esperar()
    assert app.motor.estado()["estado"] == "CORRIDA_TERMINADA"
    datos = json.loads(next((tmp_path / "local" / "logs").glob("corrida_*.json")).read_text(encoding="utf-8"))
    assert {"control": "C-02", "omitido": True}.items() <= [d for d in datos["decisiones"] if d["control"] == "C-02"][0].items()


def test_C_03_descarga_exige_confirmar(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    validar(app)
    app.accion({"accion": "c01", "acepta": True})
    app.accion({"accion": "calcular"})
    app.motor.esperar()
    assert app.motor.estado()["descargas"] == {}
    assert app.accion({"accion": "c03", "acepta": False})[0] == 400
    assert app.accion({"accion": "c03", "acepta": True})[0] == 200
    e = app.motor.estado()
    assert set(e["descargas"]) == {"va", "reporte", "siguiente"} and e["descargas"]["va"] == "VA0101300041.TXT"
    assert app.motor.salida_de("va").read_bytes().startswith(b"01013")


def test_ESC_3_3_6_C_03_con_diferencia_se_confirma_y_queda_en_el_registro(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    validar(app)
    app.accion({"accion": "c01", "acepta": True})
    app.accion({"accion": "calcular"})
    app.motor.esperar()
    app.motor.resultados[0].acumulada_c += 1            # el cuadre ya no cierra
    app.motor.resumen = resumir(app.motor.periodo, app.motor.resultados, 1, 0, 0)
    assert app.motor.estado()["resumen"]["diferencia_c"] == -1
    assert app.accion({"accion": "c03", "acepta": True})[0] == 200
    assert set(app.motor.estado()["descargas"]) == {"va", "reporte", "siguiente"}
    datos = json.loads(next((tmp_path / "local" / "logs").glob("corrida_*.json")).read_text(encoding="utf-8"))
    assert [d for d in datos["decisiones"] if d["control"] == "C-03"][0]["diferencia_c"] == -1

def test_ESC_1_3_7_validar_exige_proceso(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    for proceso in ("", "OTRO"):
        codigo, cuerpo = app.accion({"accion": "validar", "proceso": proceso, "mes": "2026-11", "consecutivo": "41"})
        assert codigo == 400 and "Elija el proceso" in cuerpo["error"]
    assert app.motor.estado()["estado"] == "ESPERANDO_ARCHIVOS"


def test_ESC_1_3_6_inactivas_validan_con_su_nombre(tmp_path):
    app = preparar(tmp_path, [fila_cuenta()])
    codigo, _ = app.accion({"accion": "validar", "proceso": "INACTIVAS", "mes": "2026-11", "consecutivo": "40"})
    app.motor.esperar()
    e = app.motor.estado()
    assert codigo == 200 and e["estado"] == "INSUMO_LISTO"
    assert e["periodo"]["archivo"] == "VI0101300040.TXT" and e["periodo"]["proceso"] == "INACTIVAS"

def test_aviso_de_contrato_llega_a_la_revision_con_el_proceso_elegido(tmp_path):
    app = preparar(tmp_path, [fila_cuenta(contrato="1" * 20)])
    app.accion({"accion": "validar", "proceso": "INACTIVAS", "mes": "2026-11", "consecutivo": "40"})
    app.motor.esperar()
    r = app.motor.estado()["revision"]
    assert r["validas"] == 1 and any("Ninguna de las 1 filas" in a[2] for a in r["avisos_lista"])
