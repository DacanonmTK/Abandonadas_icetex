"""La plantilla de cuentas y el archivo de tasas deben pasar por los lectores reales (R-1.1.1, R-1.2.1)."""
import re
import zipfile
from pathlib import Path

import openpyxl

from reliquidador_icetex.comun import constantes as k
from reliquidador_icetex.e1_carga.insumo import Insumo
from reliquidador_icetex.e1_carga.tasas import leer_tasas

from .datos import SIN_PLANTILLA_TASAS, fila_cuenta

PLANTILLAS = Path(__file__).resolve().parent.parent / "plantillas"
CUENTAS, TASAS = PLANTILLAS / "plantilla_cuentas.xlsx", PLANTILLAS / "plantilla_tasas.xlsx"


def test_plantilla_cuentas_pasa_la_revision_de_encabezado_y_acepta_una_fila(tmp_path):
    with Insumo(CUENTAS) as ins:
        assert ins.fila_encabezado == 1 and list(ins.filas()) == []
    wb = openpyxl.load_workbook(CUENTAS)
    for col, v in enumerate(fila_cuenta(), start=1):      # las filas con formato previo hacen que append salte a la 1002
        wb["Datos"].cell(2, col, v)
    copia = tmp_path / "c.xlsx"
    wb.save(copia)
    with Insumo(copia) as ins:
        assert [n for n, _ in ins.filas()] == [2]
    assert wb["Datos"].max_column == len(k.COLUMNAS_INSUMO) == 25


def test_plantilla_cuentas_conserva_los_colores_del_libro_original():
    ws = openpyxl.load_workbook(CUENTAS)["Datos"]
    relleno = lambda c: (c.fill.fgColor.rgb if c.fill.fgColor.type == "rgb" else (c.fill.fgColor.theme, round(c.fill.fgColor.tint, 1)))
    assert relleno(ws["A1"]) == (4, 0.8)            # azul claro: fechas de traslado y reintegro
    assert relleno(ws["C1"]) == "FFFFFF00"          # amarillo: CONTRATO … MAE-*
    assert relleno(ws["V1"]) == (6, 0.6)            # verde: DIAS_INMOV, INTERES_EA, TASA_EA
    assert relleno(ws["Y1"]) == (3, 0.6)            # Interes Acumulado
    assert ws["O2"].number_format == "@" and ws["A2"].number_format != "General"   # formato de las filas de datos


@SIN_PLANTILLA_TASAS
def test_plantilla_tasas_es_el_libro_original_sin_cuentas_ni_vinculos():
    """Estructura, no valores: el analista edita este archivo, así que no se fijan tasas concretas."""
    wf, wv = openpyxl.load_workbook(TASAS), openpyxl.load_workbook(TASAS, data_only=True)
    assert wf.sheetnames and all(re.fullmatch(r"\d-\d+", n) for n in wf.sheetnames)     # sin Datos, Formulas ni DTF
    assert wf["2-18"]["H2"].value.startswith("=ROUND(") and wv["2-18"]["H2"].value is not None   # fórmula y valor calculado
    assert wf["2-18"]["H1"].value == "Tasa EA" and wf["2-18"]["A2"].number_format != "General"   # encabezado y formato
    with zipfile.ZipFile(TASAS) as z:
        assert not [n for n in z.namelist() if "externalLink" in n or "calcChain" in n or "media/" in n]


@SIN_PLANTILLA_TASAS
def test_plantilla_tasas_la_lee_el_lector_real():
    carga = leer_tasas(TASAS)
    assert set(carga.tablas) == set(openpyxl.load_workbook(TASAS, read_only=True).sheetnames)
    assert any(t.vigencias for t in carga.tablas.values())
