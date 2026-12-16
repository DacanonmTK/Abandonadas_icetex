"""Importes en centavos enteros y su texto de ancho fijo (R-3.1.3, R-3.2.4).

El Decimal vive solo dentro de la fórmula; lo que se guarda por cuenta son enteros (plan §4).
Nada aquí depende de la configuración regional: se formatea a mano.
"""
from decimal import Decimal

from .excel_round import excel_round


def a_centavos(valor):
    """ROUND(valor; 2) expresado en centavos enteros."""
    return int(excel_round(valor, 2).scaleb(2))


def de_centavos(c):
    """Centavos → Decimal con 2 decimales (para hojas de Excel y pantalla)."""
    return Decimal(c).scaleb(-2)


def texto_importe(c, enteros=12):
    """`000000000004,80` (12+3) o, con enteros=20, el total de 23 posiciones."""
    if c < 0 or c // 100 >= 10 ** enteros:
        raise ValueError(f"el importe {c / 100} no cabe en {enteros} enteros")
    return f"{c // 100:0{enteros}d},{c % 100:02d}"


def texto_tasa(valor):
    """`00,800000`: 2 enteros, coma y 6 decimales (R-3.1.4)."""
    d = excel_round(valor, 6)
    if d < 0 or d >= 100:
        raise ValueError(f"la tasa {valor} no cabe en 2 enteros")
    entero, decimales = divmod(int(d.scaleb(6)), 10 ** 6)
    return f"{entero:02d},{decimales:06d}"


def texto_dinero(c):
    """Para pantalla y reportes: 1.234,56 sin depender del equipo."""
    signo = "-" if c < 0 else ""
    c = abs(c)
    return f"{signo}{c // 100:,}".replace(",", ".") + f",{c % 100:02d}"
