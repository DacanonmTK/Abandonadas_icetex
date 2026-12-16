"""Apertura de libros de Excel de solo lectura: `.xlsx`/`.xlsm` con openpyxl y `.xlsb` con pyxlsb (R-1.1.7, ACLARAR-24).

Los dos devuelven el mismo objeto: `sheetnames`, `libro[nombre].iter_rows(max_col=, values_only=True)` y `close()`.
En `.xlsb` las fechas llegan como números de serie: solo las columnas indicadas en `fechas` se convierten en fecha.
"""
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import openpyxl

from ..comun import mensajes as m
from ..comun.errores import ErrorNegocio, ErrorSistema

BASE_SERIE = datetime(1899, 12, 30)


def _fecha(v):
    return BASE_SERIE + timedelta(days=v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else v


class _HojaXlsb:
    def __init__(self, libro, nombre, fechas):
        self.libro, self.nombre, self.fechas = libro, nombre, fechas

    def iter_rows(self, max_col=None, values_only=True):
        siguiente = 0
        with self.libro.get_sheet(self.nombre) as hoja:
            for fila in hoja.rows(sparse=False):
                if not fila:
                    continue
                n = fila[0].r
                for _ in range(n - siguiente):          # filas vacías que pyxlsb no entrega
                    yield ()
                siguiente = n + 1
                valores = [_fecha(c.v) if c.c in self.fechas else c.v for c in fila]
                yield tuple(valores[:max_col] if max_col else valores)


class _LibroXlsb:
    def __init__(self, ruta, fechas):
        from pyxlsb import open_workbook
        self._libro, self._fechas = open_workbook(ruta), fechas
        self.sheetnames = list(self._libro.sheets)

    def __getitem__(self, nombre):
        return _HojaXlsb(self._libro, nombre, self._fechas)

    def close(self):
        self._libro.close()


def abrir_libro(ruta, fechas=()):
    """Archivo inaccesible → ErrorSistema; no es un libro de Excel → ErrorNegocio."""
    nombre = getattr(ruta, "name", str(ruta))
    try:
        if Path(ruta).suffix.lower() == ".xlsb":
            return _LibroXlsb(ruta, set(fechas))
        return openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError):
        raise ErrorNegocio(f"{nombre} no es un libro de Excel válido. Guárdelo como .xlsx o .xlsb y vuelva a cargarlo")
    except OSError:
        raise ErrorSistema(m.ARCHIVO_ABIERTO.format(nombre=nombre))
