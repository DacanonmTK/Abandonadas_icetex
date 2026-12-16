"""ROUND de Excel con Decimal (RG-002, R-2.4.1, R-2.4.2).

Excel redondea sobre el valor con 15 cifras significativas y la mitad se aleja del cero
(0,125 → 0,13; una suma binaria 4,7999999999999998 → 4,80). `round()` de Python no sirve:
usa mitad al par y mira el binario exacto.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

CIFRAS_SIGNIFICATIVAS = 15


def a_decimal(valor):
    """Convierte lo que llega de una celda en Decimal sin arrastrar el error binario del float."""
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, bool):
        raise TypeError("un booleano no es un importe")
    if isinstance(valor, int):
        return Decimal(valor)
    if isinstance(valor, float):
        return Decimal(repr(valor))  # el decimal más corto que ida y vuelta da el mismo float
    return Decimal(str(valor).strip())


def excel_round(valor, cifras=2):
    """ROUND(valor; cifras) de Excel. Devuelve Decimal."""
    d = a_decimal(valor)
    with localcontext() as ctx:
        ctx.prec = 80
        if d == 0:
            return Decimal(0).quantize(Decimal(1).scaleb(-cifras))
        a15 = d.quantize(Decimal(1).scaleb(d.adjusted() - (CIFRAS_SIGNIFICATIVAS - 1)), rounding=ROUND_HALF_UP)
        return a15.quantize(Decimal(1).scaleb(-cifras), rounding=ROUND_HALF_UP)
