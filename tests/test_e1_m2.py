from datetime import date, datetime
from decimal import Decimal

import openpyxl
import pytest

from reliquidador_icetex.comun.errores import ErrorNegocio
from reliquidador_icetex.e1_carga.tasas import leer_tasas
from tests.datos import ENC_TASAS, NDV_REF, escribir_tasas, tablas_ok, tramos_ref


def test_ESC_1_2_1_tablas_bien_formadas_sin_avisos(tmp_path):
    ruta = escribir_tasas(tmp_path / "t.xlsx", tablas_ok(("2-19", "1-1", "2-5")))
    c = leer_tasas(ruta)
    assert set(c.tablas) == {"2-19", "1-1", "2-5"} and c.avisos == []
    t = c.tablas["2-19"]
    assert t.bloqueada is None and len(t.vigencias) == 1
    v = t.vigencias[0]
    assert v.fecha == date(2026, 1, 1) and v.eas == [Decimal("0.8")] and v.ndvs == [Decimal(repr(NDV_REF))]


def test_R_1_2_1_vigencias_ordenadas_y_tramos_por_saldo(tmp_path):
    tablas = {"2-19": [(date(2026, 3, 1), [(500000, 2, 0.1), (-9999999999999.99, 1, 0.05)]),
                       (date(2026, 1, 1), tramos_ref())]}
    c = leer_tasas(escribir_tasas(tmp_path / "t.xlsx", tablas))
    t = c.tablas["2-19"]
    assert [v.fecha for v in t.vigencias] == [date(2026, 1, 1), date(2026, 3, 1)]
    assert [float(s) for s in t.vigencias[1].saldos] == [-9999999999999.99, 500000]
    assert [float(e) for e in t.vigencias[1].eas] == [1, 2]
    assert any("fuera de orden" in a.texto for a in c.avisos)   # R-1.2.3


def test_ESC_1_2_2_fecha_invalida_bloquea_la_tabla(tmp_path):
    tablas = tablas_ok(("2-19", "2-5"))
    tablas["2-5"].append(("31/06/2026", tramos_ref()))
    c = leer_tasas(escribir_tasas(tmp_path / "t.xlsx", tablas))
    assert c.tablas["2-5"].bloqueada and "31/06/2026" in c.tablas["2-5"].bloqueada
    assert "2-5" in c.tablas["2-5"].bloqueada and "fila 3" in c.tablas["2-5"].bloqueada
    assert c.tablas["2-19"].bloqueada is None


def test_ESC_1_2_3_celda_con_error_bloquea_solo_esa_tabla(tmp_path):
    tablas = tablas_ok(("1-8", "2-19"))
    tablas["1-8"] = [(date(2026, 1, 1), [(-9999999999999.99, 0.8, "#VALOR!")])]
    c = leer_tasas(escribir_tasas(tmp_path / "t.xlsx", tablas))
    assert c.tablas["1-8"].bloqueada and "Tasa NDV" in c.tablas["1-8"].bloqueada
    assert c.tablas["2-19"].bloqueada is None


def test_ESC_1_2_4_tabla_2_23_sin_tasa_diaria(tmp_path):
    tablas = tablas_ok(("2-19",))
    tablas["2-23"] = [(date(2026, 1, 1), [(-9999999999999.99, 4.0, None)])]
    c = leer_tasas(escribir_tasas(tmp_path / "t.xlsx", tablas))
    assert c.tablas["2-23"].sin_tasa_diaria and c.tablas["2-23"].bloqueada is None
    assert any("2-23" in a.texto for a in c.avisos)


def test_ESC_1_2_5_formulas_sin_valor_calculado(tmp_path):
    tablas = {"2-19": [(date(2026, 1, 1), [(-9999999999999.99, "=1+1", "=2+2")])]}
    with pytest.raises(ErrorNegocio, match="guárdelo"):
        leer_tasas(escribir_tasas(tmp_path / "t.xlsx", tablas))


def test_ESC_1_2_6_filas_de_otra_llave_se_aplican_con_aviso(tmp_path):
    ruta = escribir_tasas(tmp_path / "t.xlsx", tablas_ok(("1-6",)))
    wb = openpyxl.load_workbook(ruta)
    wb["1-6"]["C2"], wb["1-6"]["D2"] = 1, 1
    wb.save(ruta)
    c = leer_tasas(ruta)
    assert c.tablas["1-6"].bloqueada is None and len(c.tablas["1-6"].vigencias) == 1
    assert any("1-1" in a.texto and a.hoja == "1-6" for a in c.avisos)


def test_fecha_como_datetime_y_hojas_ajenas_se_ignoran(tmp_path):
    tablas = {"2-19": [(datetime(2026, 1, 1, 0, 0), tramos_ref())]}
    ruta = escribir_tasas(tmp_path / "t.xlsx", tablas)
    wb = openpyxl.load_workbook(ruta)
    wb.create_sheet("DTF").append(["Fecha", "DTF"])
    wb.save(ruta)
    c = leer_tasas(ruta)
    assert list(c.tablas) == ["2-19"] and c.tablas["2-19"].vigencias[0].fecha == date(2026, 1, 1)


def test_sin_hojas_de_tasas(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = "DTF"
    wb.save(tmp_path / "t.xlsx")
    with pytest.raises(ErrorNegocio, match="tabla de tasas"):
        leer_tasas(tmp_path / "t.xlsx")


def test_encabezado_de_tasas_literal():
    assert ENC_TASAS[7:9] == ["Tasa EA", "Tasa NDV"]
