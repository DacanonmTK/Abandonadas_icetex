"""E2 · Módulos 2 y 4 — Días que causan, interés y acumulado (R-2.2.x, R-2.4.x).

Cada cuenta se calcula de forma independiente (R-2.1.1). RG-001: mismos insumos, mismos resultados que el libro. Los importes quedan en centavos enteros;
el Decimal vive solo dentro de la fórmula (plan §4). Origen: hoja `Formulas` de la muestra.
"""
from dataclasses import dataclass
from decimal import Decimal

from ..comun.dinero import a_centavos, de_centavos
from ..comun.excel_round import excel_round


@dataclass(slots=True)
class SinTasa:
    """Cuenta sin vigencia o tramo en el periodo (R-2.3.1): no entra al archivo VA y se lista con su motivo."""
    fila: int
    llave: str
    cuenta: str
    motivo: str


@dataclass(slots=True)
class Resultado:
    fila: int
    centro: int
    cuenta: str
    producto: int
    llave: str
    dias: int            # Formulas!AO3 → Datos!AA
    tasa_ea: Decimal     # AP3 → AB
    saldo_c: int         # AQ3 → AC "Saldo Trasladado"
    periodo_c: int       # AR3 → AD "Total Intereses"
    acumulada_c: int     # AM3 → Y "Interes Acumulado"
    interes_ea_c: int    # AS3 → AE "Interes EA"
    previo_c: int = 0    # Σ acumulado previo del resumen (R-3.3.1)


def dias_periodo(periodo):
    """R-2.2.1, R-2.2.2 y R-2.2.3: todos los días del periodo causan; ninguna fecha de la cuenta corta días (ACLARAR-12)."""
    return periodo.dias


def reliquidar_cuenta(cuenta, segmentos):
    """`segmentos` = [(días, EA, NDV)] de `Buscador.tasas`. Devuelve el `Resultado` de la cuenta."""
    interes_periodo = 0
    for dias, _, ndv in segmentos:
        # R-2.4.1 (Formulas!G2): ROUND(NDV% × saldo, 2); NDV% = NDV/100
        interes_periodo += a_centavos(ndv.scaleb(-2) * cuenta.saldo) * dias
    dias_total = sum(d for d, _, _ in segmentos)                                   # R-2.2.3
    acumulada = a_centavos(cuenta.previo + de_centavos(interes_periodo))           # R-2.4.3: ROUND(previo + periodo, 2)
    ea = segmentos[-1][1]                                                           # R-2.4.4: EA del último día
    saldo_c = a_centavos(cuenta.saldo)                                              # R-2.4.5
    interes_ea = a_centavos(excel_round(de_centavos(saldo_c) * ea.scaleb(-2), 2))   # R-2.4.6
    return Resultado(cuenta.fila, cuenta.centro, cuenta.cuenta, cuenta.producto, cuenta.llave, dias_total, ea,
                     saldo_c, interes_periodo, acumulada, interes_ea, a_centavos(cuenta.previo))   # R-2.4.2: suma de centavos exactos


def calcular_todas(cuentas, buscador, progreso=None):
    """R-2.1.1: cada cuenta se calcula sola. Devuelve (resultados, sin_tasa) en el orden del insumo."""
    resultados, sin_tasa = [], []
    for i, c in enumerate(cuentas, start=1):
        segmentos, motivo = buscador.tasas(c.llave, c.saldo)
        if segmentos is None:
            sin_tasa.append(SinTasa(c.fila, c.llave, c.cuenta, motivo))
        else:
            resultados.append(reliquidar_cuenta(c, segmentos))
        if progreso and i % 2000 == 0:
            progreso(i)
    return resultados, sin_tasa
