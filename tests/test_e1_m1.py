from decimal import Decimal

import pytest

from reliquidador_icetex.comun import constantes as k
from reliquidador_icetex.comun.errores import ErrorNegocio, ErrorSistema
from reliquidador_icetex.e1_carga.insumo import Insumo
from reliquidador_icetex.e1_carga.validar import validar_filas
from tests.datos import NOMBRES, escribir_insumo, fila_cuenta

LLAVES = {"2-19", "1-1", "2-5"}


def validar(ruta, llaves=LLAVES):
    with Insumo(ruta) as ins:
        return validar_filas(ins.filas(), llaves)


def codigos(r):
    return [(x.fila, x.codigo) for x in r.rechazos]


def test_ESC_1_1_1_tres_cuentas_validas(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001"), fila_cuenta(cuenta="200000002"),
                                                 fila_cuenta(cuenta="100000003", subprod=1)])
    r = validar(ruta)
    assert len(r.cuentas) == 3 and r.rechazos == [] and r.leidas == 3
    c = r.cuentas[0]
    assert (c.fila, c.centro, c.cuenta, c.producto, c.llave) == (2, 268, "200000001", 2, "2-19")
    assert c.saldo == Decimal("7404") and c.previo == Decimal("63.36")
    assert r.cuentas[2].llave == "1-1"


def test_ESC_1_1_2_falta_columna_subprodu(tmp_path):
    nombres = [n for n in NOMBRES if n != "MAE-SUBPRODU"]
    ruta = escribir_insumo(tmp_path / "c.xlsx", [], nombres=nombres)
    with pytest.raises(ErrorNegocio, match="MAE-SUBPRODU"):
        with Insumo(ruta):
            pass


def test_R_1_1_1_columna_de_mas_o_en_otro_orden(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [], nombres=NOMBRES + ["EXTRA"])
    with pytest.raises(ErrorNegocio, match="EXTRA"):
        Insumo(ruta).__enter__()
    n = list(NOMBRES)
    n[6], n[7] = n[7], n[6]
    ruta = escribir_insumo(tmp_path / "d.xlsx", [], nombres=n)
    with pytest.raises(ErrorNegocio, match="orden"):
        Insumo(ruta).__enter__()


def test_encabezado_no_esta_en_la_primera_fila(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta()], filas_arriba=3)
    r = validar(ruta)
    assert len(r.cuentas) == 1 and r.cuentas[0].fila == 5   # 3 de relleno + encabezado + 1


def test_sin_encabezado_se_bloquea(tmp_path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.active.append(["hola"])
    wb.save(tmp_path / "x.xlsx")
    with pytest.raises(ErrorNegocio, match="encabezados"):
        Insumo(tmp_path / "x.xlsx").__enter__()


def test_ESC_1_1_3_cuenta_que_empieza_en_3(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="300000001"), fila_cuenta(cuenta="200000002")])
    r = validar(ruta)
    assert codigos(r) == [(2, "V-01")] and len(r.cuentas) == 1
    assert r.rechazos[0].campo == "MAE-CUENTA" and "corrientes (1) y de ahorros (2)" in r.rechazos[0].que_hacer


def test_ESC_1_1_4_llave_sin_tabla(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(subprod=99)])
    r = validar(ruta)
    assert codigos(r) == [(2, "V-03")] and "2-99" in r.rechazos[0].que_hacer


def test_V_02_subproducto_vacio_o_no_numerico(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(subprod=None), fila_cuenta(subprod="x")])
    assert codigos(validar(ruta)) == [(2, "V-02"), (3, "V-02")]


def test_ESC_1_1_5_saldo_abc(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(saldo="abc"), fila_cuenta(saldo=None), fila_cuenta()])
    r = validar(ruta)
    assert codigos(r) == [(2, "V-04"), (3, "V-04")] and len(r.cuentas) == 1


def test_V_05_saldo_negativo_o_demasiado_grande(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(saldo=-1), fila_cuenta(saldo=10 ** 12),
                                                 fila_cuenta(saldo=999999999999.99)])
    r = validar(ruta)
    assert codigos(r) == [(2, "V-05"), (3, "V-05")] and len(r.cuentas) == 1


def test_V_06_centro_alta(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(centro="ab"), fila_cuenta(centro=12345), fila_cuenta(centro=9)])
    assert codigos(validar(ruta)) == [(2, "V-06"), (3, "V-06")]


def test_ESC_1_1_6_cuenta_de_8_digitos(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="20000001"), fila_cuenta(cuenta="2000000A1")])
    r = validar(ruta)
    assert [c for _, c in codigos(r)] == ["V-07", "V-07"]
    assert "9 dígitos" in r.rechazos[0].que_hacer


def test_ESC_1_1_7_acumulado_vacio_vale_cero_con_aviso(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(previo=None)])
    r = validar(ruta)
    assert len(r.cuentas) == 1 and r.cuentas[0].previo == Decimal(0)
    assert any("Interes Acumulado" in a.campo for a in r.avisos)


def test_V_08_V_09_acumulado(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(previo="x"), fila_cuenta(previo=-0.01),
                                                 fila_cuenta(previo=10 ** 12)])
    assert [c for _, c in codigos(validar(ruta))] == ["V-08", "V-09", "V-09"]


def test_ESC_1_1_8_fila_sin_contrato_no_detiene(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001"), fila_cuenta(contrato=None),
                                                 fila_cuenta(cuenta="200000003")])
    r = validar(ruta)
    assert codigos(r) == [(3, "V-10")] and [c.fila for c in r.cuentas] == [2, 4]


def test_ESC_1_1_9_cuenta_repetida_se_calcula_dos_veces(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(), fila_cuenta()])
    r = validar(ruta)
    assert len(r.cuentas) == 2 and r.rechazos == []
    assert len([a for a in r.avisos if "repetida" in a.texto]) == 1
    assert "2" in r.avisos[0].texto and "3" in r.avisos[0].texto


def test_ESC_1_1_11_archivo_inaccesible(tmp_path):
    with pytest.raises(ErrorSistema, match="Cierre el archivo"):
        Insumo(tmp_path / "no_existe.xlsx").__enter__()


def test_ESC_1_1_12_producto_sale_de_la_cuenta(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001", producto=120211)])
    r = validar(ruta)
    assert r.cuentas[0].producto == 2 and r.cuentas[0].llave == "2-19"
    assert any("MAE-PRODUCTO no coincide" in a.texto for a in r.avisos)


def test_todos_los_rechazos_de_una_vez_y_filas_vacias_se_ignoran(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(saldo="a"), fila_cuenta(cuenta="3"), fila_cuenta()],
                           hueco_en=1)
    r = validar(ruta)
    assert r.leidas == 3 and len(r.cuentas) == 1 and r.filas_rechazadas == 2


def test_el_insumo_no_se_modifica(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta()])
    antes = ruta.read_bytes()
    validar(ruta)
    assert ruta.read_bytes() == antes


def test_columnas_conocidas():
    assert len(k.COLUMNAS_INSUMO) == 25


ARCHIVOS = __import__("pathlib").Path(__file__).parent / "archivos"


def test_ESC_1_1_13_xlsb_da_lo_mismo_que_xlsx(tmp_path):
    """Los .xlsb sintéticos (hechos a mano y guardados con Excel) equivalen a su versión .xlsx."""
    from reliquidador_icetex.e1_carga.tasas import leer_tasas
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001"), fila_cuenta(cuenta="300000001"),
                                                 fila_cuenta(cuenta="200000003", previo=None)])
    def resumen(r):
        return ([(c.fila, c.centro, c.cuenta, c.producto, c.llave, c.saldo, c.previo) for c in r.cuentas],
                codigos(r), [a.texto for a in r.avisos])
    assert resumen(validar(ARCHIVOS / "cuentas_sintetica.xlsb")) == resumen(validar(ruta))
    t = leer_tasas(ARCHIVOS / "tasas_sintetica.xlsb")
    assert set(t.tablas) == {"2-19", "1-1"} and t.tablas["2-19"].vigencias[0].fecha.isoformat() == "2026-01-01"
    assert t.avisos == [] and t.tablas["2-19"].bloqueada is None


def test_ESC_1_1_13_las_fechas_del_xlsb_salen_como_fechas():
    with Insumo(ARCHIVOS / "cuentas_sintetica.xlsb") as ins:
        fila = next(ins.filas())[1]
    assert fila[0].isoformat()[:10] == "2026-01-05"


def test_ESC_1_1_14_hoja_datos_o_la_primera(tmp_path):
    import openpyxl
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(cuenta="200000001")], hoja="Otra")
    wb = openpyxl.load_workbook(ruta)
    wb.create_sheet("Datos", 0 if False else 1).append(["basura"])         # Datos existe pero la primera es otra
    wb.save(ruta)
    with pytest.raises(ErrorNegocio, match="encabezados"):                  # se lee 'Datos', que no tiene encabezados
        Insumo(ruta).__enter__()
    ruta2 = escribir_insumo(tmp_path / "d.xlsx", [fila_cuenta(cuenta="200000001")], hoja="LoQueSea")
    assert len(validar(ruta2).cuentas) == 1                                 # sin 'Datos': la primera hoja

def _avisos_contrato(tmp_path, contratos, proceso):
    filas = [fila_cuenta(cuenta=f"20000000{i}", contrato=c) for i, c in enumerate(contratos, start=1)]
    ruta = escribir_insumo(tmp_path / "c.xlsx", filas)
    with Insumo(ruta) as ins:
        r = validar_filas(ins.filas(), LLAVES, None, k.LARGO_CONTRATO[proceso], proceso)
    return r, [a for a in r.avisos if a.campo == "CONTRATO"]


def test_ESC_1_1_15_inactivas_con_contrato_de_20_avisa_que_revise_el_proceso(tmp_path):
    r, avisos = _avisos_contrato(tmp_path, ["1" * 20, "2" * 20], "INACTIVAS")
    assert len(avisos) == 1 and "Ninguna de las 2 filas" in avisos[0].texto and "18 dígitos" in avisos[0].texto
    assert "Inactivas" in avisos[0].texto and "proceso correcto" in avisos[0].texto
    assert len(r.cuentas) == 2 and not r.rechazos            # solo avisa: las cuentas se calculan igual


def test_ESC_1_1_16_contrato_del_largo_del_proceso_no_avisa(tmp_path):
    assert _avisos_contrato(tmp_path, ["1" * 18, "2" * 18], "INACTIVAS")[1] == []
    assert _avisos_contrato(tmp_path, ["1" * 20, "2" * 20], "ABANDONADAS")[1] == []


def test_ESC_1_1_17_algunas_filas_fuera_del_largo_un_solo_aviso_con_la_primera(tmp_path):
    r, avisos = _avisos_contrato(tmp_path, ["1" * 20, "2" * 20, "3" * 18, "4" * 20], "ABANDONADAS")
    assert len(avisos) == 1 and avisos[0].fila == 4 and "1 de 4 filas" in avisos[0].texto and "fila 4" in avisos[0].texto   # fila 4 de Excel: encabezado en la 1
    assert len(r.cuentas) == 4


def test_R_1_1_8_contrato_con_letras_cuenta_como_fuera_del_largo(tmp_path):
    assert len(_avisos_contrato(tmp_path, ["A" * 20, "1" * 20], "ABANDONADAS")[1]) == 1


def test_R_1_1_8_sin_largo_no_hay_aviso(tmp_path):
    ruta = escribir_insumo(tmp_path / "c.xlsx", [fila_cuenta(contrato="C-1")])
    assert [a for a in validar(ruta).avisos if a.campo == "CONTRATO"] == []
