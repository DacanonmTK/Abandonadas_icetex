"""E3 · Módulo 3 — Insumo del mes siguiente (R-3.3.6, ACLARAR-16).

Segunda pasada sobre el Excel de cuentas: se escribe fila a fila con `Interes Acumulado` y `MAE-PRODUCTO`
actualizados en las cuentas calculadas; las RECHAZADA y SIN_TASA quedan como llegaron, para no perder
su acumulado. No se guardan 425 000 × 25 celdas en memoria.
"""
import openpyxl

from ..comun import constantes as k
from ..comun.dinero import de_centavos
from ..comun.errores import ErrorSistema
from ..e1_carga.insumo import Insumo


def escribir_siguiente_mes(ruta_insumo, destino, calculadas):
    """`calculadas` = {fila del insumo: (acumulada en centavos, producto)}."""
    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("Datos")
    with Insumo(ruta_insumo) as ins:
        ws.append(ins.encabezado[:len(k.COLUMNAS_INSUMO)])
        for fila, valores in ins.filas(limpio=False):
            if fila in calculadas:
                acumulada_c, producto = calculadas[fila]
                valores[k.IDX_ACUMULADO] = de_centavos(acumulada_c)
                valores[k.IDX_PRODUCTO] = producto
            ws.append(valores)
    temporal = destino.with_name(destino.name + ".tmp")
    try:
        wb.save(temporal)
        temporal.replace(destino)
    except OSError as e:
        temporal.unlink(missing_ok=True)
        raise ErrorSistema(f"No se pudo escribir el insumo del mes siguiente ({e.strerror or e}). Revise la carpeta y el espacio")
    return destino
