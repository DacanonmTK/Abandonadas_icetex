"""E3 · Módulo 3 — Resumen y cuadre (R-3.3.1 a R-3.3.3).

Reemplaza los controles tecleados `Datos!Y1`, `Y2`, `Y5` (H-14) por un cuadre automático (ACLARAR-18):
Σ acumulado previo + Σ remuneración del periodo = Σ remuneración acumulada.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from .plano_va import tasa_ponderada


@dataclass
class Totales:
    cuentas: int = 0
    saldo_c: int = 0
    previo_c: int = 0
    periodo_c: int = 0
    acumulada_c: int = 0
    interes_ea_c: int = 0

    def sumar(self, r):
        self.cuentas += 1
        self.saldo_c += r.saldo_c
        self.previo_c += r.previo_c
        self.periodo_c += r.periodo_c
        self.acumulada_c += r.acumulada_c
        self.interes_ea_c += r.interes_ea_c


@dataclass
class Resumen:
    periodo: object
    leidas: int
    rechazadas: int
    sin_tasa: int
    en_archivo: int
    totales: Totales
    por_llave: dict = field(default_factory=dict)
    tasa_ponderada: Decimal = Decimal(0)

    @property
    def validas(self):
        return self.leidas - self.rechazadas

    @property
    def diferencia_c(self):                       # R-3.3.2
        t = self.totales
        return t.previo_c + t.periodo_c - t.acumulada_c

    @property
    def por_mes(self):                            # R-3.3.3 (ACLARAR-5): mes calculado y acumulada total
        return [(self.periodo.etiqueta, self.totales.periodo_c, self.totales.acumulada_c)]


def resumir(periodo, resultados, leidas, rechazadas, sin_tasa):
    """`resultados` = cuentas CALCULADA, las mismas que tienen línea en el archivo (R-3.2.5)."""
    total, por_llave = Totales(), {}
    for r in resultados:
        total.sumar(r)
        por_llave.setdefault(r.llave, Totales()).sumar(r)
    return Resumen(periodo, leidas, rechazadas, sin_tasa, len(resultados), total, dict(sorted(por_llave.items())),
                   tasa_ponderada(resultados))
