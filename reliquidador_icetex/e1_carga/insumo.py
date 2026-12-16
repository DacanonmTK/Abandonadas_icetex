"""E1 · Módulo 1 — Lector en streaming del Excel de cuentas (R-1.1.1, R-1.1.2).

Nunca se carga el libro entero (≈425 000 filas × 25 columnas): se recorre fila a fila con
`openpyxl` en modo `read_only`. El archivo no se modifica (RG-006).
"""
from ..comun import constantes as k
from ..comun import mensajes as m
from ..comun.errores import ErrorNegocio, ErrorSistema
from .libro import abrir_libro

FILAS_PARA_ENCABEZADO = 100
HOJA_PREFERIDA = "Datos"
FECHAS = (0, 1, 23)   # Fecha Traslado, Fecha Reintegro, Fecha Activación: en .xlsb llegan como número de serie


def _limpio(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def _revisar_encabezado(fila):
    """R-1.1.1: las 25 columnas con sus nombres, en orden. Devuelve la lista de problemas."""
    celdas = [_limpio(c) for c in fila]
    celdas += [None] * (len(k.COLUMNAS_INSUMO) - len(celdas))
    problemas = []
    presentes = {c for c in celdas if c}
    for i, esperado in enumerate(k.COLUMNAS_INSUMO):
        if esperado is None:
            if celdas[i] is None:
                problemas.append(f"Falta el nombre de la columna en la posición {i + 1}. Complete el encabezado")
        elif celdas[i] != esperado:
            if esperado not in presentes:
                problemas.append(m.FALTA_COLUMNA.format(col=esperado))
            else:
                problemas.append(f"La columna {esperado} está en otro orden: debe ir en la posición {i + 1}")
    sobran = [c for c in celdas[len(k.COLUMNAS_INSUMO):] if c]
    if sobran:
        problemas.append(f"Sobra la columna {sobran[0]}: el Excel de cuentas lleva exactamente 25 columnas")
    return problemas


class Insumo:
    """`with Insumo(ruta) as ins: for fila, valores in ins.filas(): ...`. Un recorrido por apertura."""

    def __init__(self, ruta):
        self.ruta, self._libro, self._it = ruta, None, None
        self.fila_encabezado = 0
        self.encabezado = []

    def __enter__(self):
        self._libro = abrir_libro(self.ruta, fechas=FECHAS)
        try:
            hoja = self._libro[HOJA_PREFERIDA] if HOJA_PREFERIDA in self._libro.sheetnames else self._libro.worksheets[0]
            self._it = hoja.iter_rows(values_only=True)
            for n, fila in enumerate(self._it, start=1):
                if _limpio(fila[0] if fila else None) == k.COLUMNAS_INSUMO[0]:
                    self.fila_encabezado, self.encabezado = n, list(fila)
                    break
                if n >= FILAS_PARA_ENCABEZADO:
                    break
            if not self.fila_encabezado:
                raise ErrorNegocio(m.COLUMNAS_NO_ENCONTRADAS)
            problemas = _revisar_encabezado(self.encabezado)
            if problemas:
                raise ErrorNegocio(". ".join(problemas))
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *exc):
        if self._libro is not None:
            self._libro.close()
            self._libro = None

    def filas(self, limpio=True):
        """Genera (número de fila, 25 valores) de cada fila con datos; ignora las vacías.
        `limpio=False` entrega los valores tal como llegaron (para el insumo del mes siguiente)."""
        n = self.fila_encabezado
        largo = len(k.COLUMNAS_INSUMO)
        try:
            for fila in self._it:
                n += 1
                valores = list(fila[:largo])
                if not any(_limpio(v) is not None for v in valores):
                    continue
                valores += [None] * (largo - len(valores))
                if limpio:
                    valores = [_limpio(v) for v in valores]
                yield n, valores
        except OSError:
            raise ErrorSistema(m.ARCHIVO_ABIERTO.format(nombre=getattr(self.ruta, "name", self.ruta)))
