"""E1 · Módulo 2 — Tablas de tasas (R-1.2.1 a R-1.2.7).

El archivo de tasas es un .xlsx con una hoja por llave (`2-19`). Hojas `A Desde (fecha)`, `C Prod`,
`D Subp`, `E Desde (saldo)`, `H Tasa EA`, `I Tasa NDV`. `Tasa EA` y `Tasa NDV` se leen como las calculó
Excel (R-1.2.1): la solución no las recalcula ni las redondea. Una fecha o celda inválida bloquea
la tabla de esa llave (ACLARAR-10), no el archivo. La hoja `DTF` y `Formulas!J:L` no se leen (R-1.2.7).
"""
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from ..comun import constantes as k
from ..comun import mensajes as m
from ..comun.errores import ErrorNegocio
from ..comun.excel_round import a_decimal
from .libro import abrir_libro

FILAS_PARA_ENCABEZADO = 10
MAX_PROBLEMAS_POR_TABLA = 5
COL_FECHA, COL_PROD, COL_SUBP, COL_SALDO, COL_EA, COL_NDV = 0, 2, 3, 4, 7, 8


@dataclass
class Vigencia:
    fecha: date
    saldos: list = field(default_factory=list)    # Decimal, ascendente
    eas: list = field(default_factory=list)
    ndvs: list = field(default_factory=list)


@dataclass
class TablaTasas:
    llave: str
    vigencias: list = field(default_factory=list)   # ascendente por fecha
    bloqueada: str | None = None                    # motivo (INSUMO_BLOQUEADO de la tabla)
    sin_tasa_diaria: bool = False                   # 2-23 (R-2.3.5)


@dataclass(slots=True)
class AvisoTabla:
    hoja: str
    fila: int
    columna: str
    valor: object
    texto: str


@dataclass
class CargaTasas:
    tablas: dict = field(default_factory=dict)
    avisos: list = field(default_factory=list)


def _fecha(v):
    if isinstance(v, datetime):
        return v.date()
    return v if isinstance(v, date) else None


def _entero(v):
    """En .xlsb los enteros llegan como 2.0: se muestran y comparan como 2."""
    return int(v) if isinstance(v, float) and v == int(v) else v


def _numero(v):
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return None
    try:
        return a_decimal(v)
    except (ValueError, TypeError, ArithmeticError):
        return None


def _leer_hoja(ws, llave, carga):
    tabla = TablaTasas(llave)
    carga.tablas[llave] = tabla
    problemas = []
    grupos, previa, vistas, con_datos, sin_valor = {}, None, set(), 0, 0

    def problema(fila, columna, valor, texto):
        carga.avisos.append(AvisoTabla(llave, fila, columna, valor, texto))
        problemas.append(f"Hoja {llave}, fila {fila}, columna {columna}: {texto} (valor: {valor!r})")

    inicio = None
    for n, fila in enumerate(ws.iter_rows(max_col=10, values_only=True), start=1):
        if n > FILAS_PARA_ENCABEZADO and inicio is None:
            break
        if inicio is None:
            if fila[COL_EA] == "Tasa EA":
                inicio = n
            continue
        fila = list(fila) + [None] * (10 - len(fila))
        if all(fila[i] is None for i in (COL_FECHA, COL_SALDO, COL_EA, COL_NDV)):
            continue
        con_datos += 1
        fecha, saldo, ea, ndv = _fecha(fila[COL_FECHA]), _numero(fila[COL_SALDO]), _numero(fila[COL_EA]), _numero(fila[COL_NDV])
        if fecha is None:                                                  # R-1.2.2: fecha inválida bloquea la tabla
            problema(n, "Desde (fecha)", fila[COL_FECHA], "la vigencia no es una fecha válida; corrija el archivo de tasas")
        if saldo is None:                                                  # R-1.2.6: solo números ya calculados
            problema(n, "Desde (saldo)", fila[COL_SALDO], "el saldo del tramo no es un número calculado")
        if ea is None:
            problema(n, "Tasa EA", fila[COL_EA], "la tasa no es un número calculado")
        if ndv is None:
            problema(n, "Tasa NDV", fila[COL_NDV], "la tasa no es un número calculado")
        if ea is None and ndv is None and fila[COL_EA] is None and fila[COL_NDV] is None:
            sin_valor += 1
        otra = f"{_entero(fila[COL_PROD])}-{_entero(fila[COL_SUBP])}"
        if fila[COL_PROD] is not None and otra != llave:                    # R-1.2.4, ACLARAR-17
            carga.avisos.append(AvisoTabla(llave, n, "Prod/Subp", otra,
                                           f"la fila es de la llave {otra}; se aplica igual que hoy"))
        if fecha is None or saldo is None or ea is None or ndv is None:
            continue
        if fecha != previa:                                                    # R-1.2.3, ACLARAR-11
            if (previa is not None and fecha < previa) or fecha in vistas:
                carga.avisos.append(AvisoTabla(llave, n, "Desde (fecha)", fecha,
                                               "vigencia fuera de orden o repetida; se usa la de fecha mayor al día calculado"))
            vistas.add(fecha)
            previa = fecha
        g = grupos.setdefault(fecha, [])
        g.append((saldo, ea, ndv))
    carga._sin_valor = getattr(carga, "_sin_valor", 0) + sin_valor
    carga._con_datos = getattr(carga, "_con_datos", 0) + con_datos
    if inicio is None:
        tabla.bloqueada = f"Hoja {llave}: no se encontró la fila de encabezados (columna 'Tasa EA')"
        return
    if problemas:
        tabla.bloqueada = ". ".join(problemas[:MAX_PROBLEMAS_POR_TABLA]) + (
            f". Y {len(problemas) - MAX_PROBLEMAS_POR_TABLA} más" if len(problemas) > MAX_PROBLEMAS_POR_TABLA else "")
        return
    for fecha in sorted(grupos):
        tramos = sorted(grupos[fecha], key=lambda t: t[0])
        tabla.vigencias.append(Vigencia(fecha, [t[0] for t in tramos], [t[1] for t in tramos], [t[2] for t in tramos]))


def leer_tasas(ruta):
    """Lee las hojas con nombre de llave. Sin valores calculados o sin hojas → ErrorNegocio."""
    carga = CargaTasas()
    carga._sin_valor = carga._con_datos = 0
    libro = abrir_libro(ruta, fechas=(COL_FECHA,))
    try:
        for nombre in libro.sheetnames:
            if not re.fullmatch(r"\d-\d+", nombre):
                continue
            if nombre == k.LLAVE_SIN_TASA_DIARIA:                               # R-2.3.5
                carga.tablas[nombre] = TablaTasas(nombre, sin_tasa_diaria=True)
                carga.avisos.append(AvisoTabla(nombre, 0, "—", None,
                                               "la tabla 2-23 no tiene tasa diaria: sus cuentas quedan SIN_TASA"))
                continue
            _leer_hoja(libro[nombre], nombre, carga)
    finally:
        libro.close()
    if not carga.tablas:
        raise ErrorNegocio(m.SIN_TABLAS)
    if carga._con_datos and carga._sin_valor == carga._con_datos:               # R-1.2.8, ESC-1.2.5
        raise ErrorNegocio(m.TASAS_SIN_VALOR)
    del carga._sin_valor, carga._con_datos
    return carga
