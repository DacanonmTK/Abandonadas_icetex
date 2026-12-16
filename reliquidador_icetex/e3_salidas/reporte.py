"""E3 · Módulo 3 — Reporte de control .xlsx con `openpyxl` en modo `write_only` (R-3.3.4).

Escribe fila a fila: ≈425 000 filas no caben en memoria como celdas. Si una hoja pasa del límite de
Excel se parte en `Calculadas_2`, … (ESC-3.3.3).
"""
import openpyxl

from ..comun import constantes as k
from ..comun.dinero import de_centavos
from ..comun.errores import ErrorSistema
from .plano_va import detalle_de

ENC_CALCULADAS = ["Fila", "MAE-CENTRO-ALTA", "MAE-CUENTA", "MAE-PRODUCTO", "Llave", "Interes Acumulado previo",
                  "Dias", "Tasa EA", "Saldo Trasladado", "Total Intereses", "Interes EA", "Interes Acumulado",
                  "Linea VA"]


def _calculada(r, proceso):
    return [r.fila, r.centro, r.cuenta, r.producto, r.llave, de_centavos(r.previo_c), r.dias, r.tasa_ea,
            de_centavos(r.saldo_c), de_centavos(r.periodo_c), de_centavos(r.interes_ea_c),
            de_centavos(r.acumulada_c), detalle_de(r, proceso)]


def _aviso(a):
    if isinstance(a, str):
        return [None, None, None, a]
    if hasattr(a, "hoja"):
        return [f"Tabla {a.hoja}", a.fila, a.columna, a.texto]
    return [a.fila, a.campo, str(a.valor) if a.valor is not None else None, a.texto]


def _hoja_resumen(wb, periodo, res):
    ws = wb.create_sheet("Resumen")
    t = res.totales
    ws.append(["Reliquidador de cuentas abandonadas ICETEX"])
    ws.append(["Periodo", f"{periodo.fecha_inicial:%d/%m/%Y} – {periodo.fecha_final:%d/%m/%Y}", f"{periodo.dias} días"])
    ws.append(["Proceso", periodo.proceso])
    ws.append(["Consecutivo", periodo.consecutivo])
    ws.append([])
    for etiqueta, valor in (("Cuentas leídas", res.leidas), ("Cuentas válidas", res.validas),
                            ("Cuentas rechazadas", res.rechazadas), ("Cuentas sin tasa", res.sin_tasa),
                            ("Cuentas en el archivo VA", res.en_archivo)):
        ws.append([etiqueta, valor])
    ws.append([])
    for etiqueta, c in (("Saldo trasladado", t.saldo_c), ("Interes Acumulado previo", t.previo_c),
                        ("Remuneración del periodo", t.periodo_c), ("Remuneración acumulada", t.acumulada_c),
                        ("Diferencia del cuadre", res.diferencia_c)):
        ws.append([etiqueta, de_centavos(c)])
    ws.append(["Tasa ponderada EA", res.tasa_ponderada])
    ws.append([])
    ws.append(["Por mes", "Remuneración del mes", "Acumulada total"])
    for mes, p, a in res.por_mes:
        ws.append([mes, de_centavos(p), de_centavos(a)])
    ws.append([])
    ws.append(["Llave", "Cuentas", "Saldo trasladado", "Remuneración del periodo", "Remuneración acumulada"])
    for llave, x in res.por_llave.items():
        ws.append([llave, x.cuentas, de_centavos(x.saldo_c), de_centavos(x.periodo_c), de_centavos(x.acumulada_c)])


def escribir_reporte(ruta, periodo, resumen, resultados, rechazos, sin_tasa, avisos):
    wb = openpyxl.Workbook(write_only=True)
    _hoja_resumen(wb, periodo, resumen)
    limite = k.MAX_FILAS_HOJA - 1
    for i in range(0, max(len(resultados), 1), limite):
        ws = wb.create_sheet("Calculadas" if i == 0 else f"Calculadas_{i // limite + 1}")
        ws.append(ENC_CALCULADAS)
        for r in resultados[i:i + limite]:
            ws.append(_calculada(r, periodo.proceso))
    for nombre, enc, filas in (
            ("Rechazadas", ["Fila", "Campo", "Valor", "Validación", "Qué hacer"],
             ([x.fila, x.campo, None if x.valor is None else str(x.valor), x.codigo, x.que_hacer] for x in rechazos)),
            ("SinTasa", ["Fila", "Llave", "MAE-CUENTA", "Motivo"],
             ([x.fila, x.llave, x.cuenta, x.motivo] for x in sin_tasa)),
            ("Avisos", ["Fila u hoja", "Campo o fila", "Columna", "Aviso"], (_aviso(a) for a in avisos))):
        ws = wb.create_sheet(nombre)
        ws.append(enc)
        for fila in filas:
            ws.append(fila)
    temporal = ruta.with_name(ruta.name + ".tmp")
    try:
        wb.save(temporal)
        temporal.replace(ruta)
    except OSError as e:
        temporal.unlink(missing_ok=True)
        raise ErrorSistema(f"No se pudo escribir el reporte de control ({e.strerror or e}). Revise la carpeta y el espacio")
    return ruta

