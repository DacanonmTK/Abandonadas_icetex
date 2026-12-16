"""Datos sintéticos de prueba hechos a mano (nunca registros de la muestra)."""
from datetime import date
from decimal import Decimal

from pathlib import Path

import openpyxl
import pytest

from reliquidador_icetex.comun import constantes as k

# plantilla_tasas.xlsx trae las tasas reales del banco: no se sube al repositorio público; se copia a plantillas/ en cada equipo
PLANTILLA_TASAS = Path(__file__).resolve().parent.parent / "plantillas" / "plantilla_tasas.xlsx"
SIN_PLANTILLA_TASAS = pytest.mark.skipif(not PLANTILLA_TASAS.exists(), reason="falta plantillas/plantilla_tasas.xlsx (no se versiona)")

NOMBRES = [n or f"COL-{i + 1}" for i, n in enumerate(k.COLUMNAS_INSUMO)]
NDV_REF = 0.0022133333333333332   # Tasa NDV del caso de referencia (ESC-2.3.1)
SALDO_MIN = -9999999999999.99
ENC_TASAS = ["Desde", "Rango", "Prod", "Subp", "Desde", "Hasta", "Tasa Nom", "Tasa EA", "Tasa NDV", "Base"]


def fila_cuenta(centro=268, cuenta="200009000", subprod=19, saldo=7404, previo=63.36,
                contrato="C-1", producto=None, **otros):
    """Una fila de las 25 columnas; `otros` pisa por posición (idx=valor)."""
    f = [None] * 25
    f[0], f[2] = date(2026, 1, 5), contrato
    f[k.IDX_CENTRO_ALTA], f[k.IDX_CUENTA] = centro, cuenta
    f[k.IDX_PRODUCTO] = producto if producto is not None else (int(str(cuenta)[0]) if str(cuenta)[:1].isdigit() else None)
    f[k.IDX_SUBPRODU], f[k.IDX_SALDO], f[k.IDX_ACUMULADO] = subprod, saldo, previo
    for clave, v in otros.items():
        f[int(clave.lstrip("i"))] = v
    return f


def escribir_insumo(ruta, filas, hoja="Datos", filas_arriba=0, nombres=None, hueco_en=None):
    """Excel de cuentas: `filas_arriba` filas de relleno, encabezados, filas. `hueco_en`: índice de fila vacía."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = hoja
    for i in range(filas_arriba):
        ws.append([f"relleno {i}"])
    ws.append(list(nombres or NOMBRES))
    for i, f in enumerate(filas):
        if hueco_en == i:
            ws.append([])
        ws.append(f)
    wb.save(ruta)
    return ruta


def tramos_ref(ea=0.8, ndv=NDV_REF, desde=SALDO_MIN):
    return [(desde, ea, ndv)]


def escribir_tasas(ruta, tablas):
    """`tablas` = {llave: [(fecha, [(saldo_desde, ea, ndv), ...]), ...]}.
    Valores sueltos (fecha o EA) pueden ser texto/None/'=FORMULA' para provocar fallos."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for llave, vigencias in tablas.items():
        ws = wb.create_sheet(llave)
        ws.append(ENC_TASAS)
        prod, subp = llave.split("-")
        for fecha, tramos in vigencias:
            for desde, ea, ndv in tramos:
                ws.append([fecha, None, int(prod), int(subp), desde, None, None, ea, ndv, 360])
    wb.save(ruta)
    return ruta


def tablas_ok(llaves=("2-19",), fecha=date(2026, 1, 1)):
    return {ll: [(fecha, tramos_ref())] for ll in llaves}


def resultado_ref():
    """Caso de referencia (ESC-2.4.1): valores esperados en centavos."""
    return dict(dias=30, tasa_ea=0.8, saldo=740400, periodo=480, acumulada=6816, interes_ea=5923)


D = Decimal
