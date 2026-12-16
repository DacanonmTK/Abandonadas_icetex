import json
from decimal import Decimal

import openpyxl

from reliquidador_icetex.comun import constantes as k
from reliquidador_icetex.e1_carga.insumo import Insumo
from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e1_carga.tasas import AvisoTabla
from reliquidador_icetex.e1_carga.validar import Aviso, Rechazo
from reliquidador_icetex.e3_salidas.registro import Registro, huella
from reliquidador_icetex.e3_salidas.reporte import escribir_reporte
from reliquidador_icetex.e2_calculo.calculo import SinTasa
from reliquidador_icetex.e3_salidas.resumen import resumir
from reliquidador_icetex.e3_salidas.siguiente_mes import escribir_siguiente_mes
from tests.datos import escribir_insumo, fila_cuenta
from tests.test_e3_m1 import res

D = Decimal
NOV = crear_periodo("2026-11", 41)


def con_previo(r, previo_c):
    r.previo_c = previo_c
    return r


def test_ESC_3_3_1_resumen_por_llave_y_cuadre():
    a = con_previo(res(saldo=100000, periodo=480, acum=6816), 6336)
    b = con_previo(res(cuenta="200000002", saldo=50000, periodo=240, acum=1240), 1000)
    c = con_previo(res(cuenta="100000003", producto=1, saldo=20000, periodo=100, acum=300), 200)
    r = resumir(NOV, [a, b, c], leidas=3, rechazadas=0, sin_tasa=0)
    assert set(r.por_llave) == {"2-19", "1-19"} and r.por_llave["2-19"].cuentas == 2
    assert r.totales.saldo_c == 170000 and r.totales.periodo_c == 820 and r.totales.acumulada_c == 8356
    assert r.totales.periodo_c == sum(t.periodo_c for t in r.por_llave.values())
    assert r.diferencia_c == 0 and r.en_archivo == 3
    assert r.por_mes == [("2026-11", 820, 8356)]                                   # R-3.3.3


def test_R_3_3_2_diferencia_si_no_cuadra():
    a = con_previo(res(periodo=480, acum=9999), 6336)
    assert resumir(NOV, [a], 1, 0, 0).diferencia_c == 6336 + 480 - 9999


def test_ESC_3_3_2_rechazadas_y_sin_tasa_en_el_reporte(tmp_path):
    rs = [con_previo(res(), 6336)]
    rechazos = [Rechazo(7, "MAE-CUENTA", "3000", "V-01", "excluya la cuenta")]
    sin = [SinTasa(9, "2-23", "200000009", "la tabla 2-23 no tiene tasa diaria")]
    avisos = [Aviso(3, "Interes Acumulado", None, "vacío: se toma 0"), AvisoTabla("1-6", 5, "Prod/Subp", "1-1", "otra llave"),
              "texto suelto"]
    ruta = escribir_reporte(tmp_path / "r.xlsx", NOV, resumir(NOV, rs, 3, 1, 1), rs, rechazos, sin, avisos)
    wb = openpyxl.load_workbook(ruta, read_only=True)
    assert wb.sheetnames == ["Resumen", "Calculadas", "Rechazadas", "SinTasa", "Avisos"]
    filas = lambda n: [list(f) for f in wb[n].iter_rows(values_only=True)]  # noqa: E731
    assert filas("Rechazadas")[1][:5] == [7, "MAE-CUENTA", "3000", "V-01", "excluya la cuenta"]
    assert filas("SinTasa")[1][:3] == [9, "2-23", "200000009"]
    calc = filas("Calculadas")
    assert calc[1][2] == "200009000" and calc[1][-1].startswith("0013026800020000900")     # línea VA
    assert len(filas("Avisos")) == 4
    assert any("Cuentas" in str(c) for f in filas("Resumen") for c in f)


def test_R_3_3_3_el_reporte_se_parte_si_pasa_del_limite(tmp_path, monkeypatch):
    monkeypatch.setattr(k, "MAX_FILAS_HOJA", 5)
    rs = [con_previo(res(cuenta=f"20000000{i}"), 0) for i in range(1, 10)]
    ruta = escribir_reporte(tmp_path / "r.xlsx", NOV, resumir(NOV, rs, 9, 0, 0), rs, [], [], [])
    wb = openpyxl.load_workbook(ruta, read_only=True)
    assert [n for n in wb.sheetnames if n.startswith("Calculadas")] == ["Calculadas", "Calculadas_2", "Calculadas_3"]


def test_ESC_3_3_4_registro_de_la_corrida(tmp_path):
    insumo = tmp_path / "c.xlsx"
    insumo.write_bytes(b"abc")
    reg = Registro(tmp_path / "logs", usuario="analista1")
    reg.iniciar(NOV, [insumo])
    reg.decision("C-01", usuario="analista1", validas=3, rechazadas=1, avisos=2)
    reg.cerrar(resumir(NOV, [con_previo(res(), 6336)], 1, 0, 0), ["VA0101300041.TXT"], "CORRIDA_TERMINADA")
    datos = json.loads(next((tmp_path / "logs").glob("corrida_*.json")).read_text(encoding="utf-8"))
    assert datos["usuario"] == "analista1" and datos["consecutivo"] == 41 and datos["periodo"] == "2026-11"
    assert datos["insumos"][0]["sha256"] == huella(insumo) and datos["insumos"][0]["nombre"] == "c.xlsx"
    assert datos["inicio"] and datos["fin"] and datos["estado"] == "CORRIDA_TERMINADA"
    assert datos["decisiones"][0]["control"] == "C-01" and datos["salidas"] == ["VA0101300041.TXT"]
    assert datos["totales"]["periodo_c"] == 480 and "200009000" not in json.dumps(datos)   # sin registros de cuentas


def test_ESC_3_3_5_insumo_del_mes_siguiente(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001", previo=63.36, producto=120211),
                                                 fila_cuenta(cuenta="200000002", previo=10.0, producto=120211)])
    salida = escribir_siguiente_mes(ruta, tmp_path / "sig.xlsx", {2: (6816, 2)})
    filas = [list(f) for f in openpyxl.load_workbook(salida, read_only=True).active.iter_rows(values_only=True)]
    assert len(filas) == 3 and filas[0][0] == "Fecha Traslado" and len(filas[1]) == 25
    assert (filas[1][k.IDX_ACUMULADO], filas[1][k.IDX_PRODUCTO]) == (68.16, 2)          # calculada
    assert (filas[2][k.IDX_ACUMULADO], filas[2][k.IDX_PRODUCTO]) == (10.0, 120211)      # SIN_TASA: como llegó
    # y es un insumo válido para el mes siguiente
    with Insumo(salida) as ins:
        assert len(list(ins.filas())) == 2
