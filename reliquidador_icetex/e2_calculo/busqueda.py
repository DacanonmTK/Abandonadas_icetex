"""E2 · Módulo 3 — Tasa del día (R-2.3.1 a R-2.3.6).

Origen legacy: `Formulas!H2` (vigencia, `VLOOKUP` aproximado sobre la columna A de la hoja de la llave),
`Formulas!F2` y `H2` (tramo por saldo, `VLOOKUP` aproximado sobre la columna E). La tasa solo depende de
llave, día y saldo: nunca de `MAE-TARIFA` (R-2.3.6, H-10).

R-2.3.4: la llave `2-20` usa `Tasa EA` y `Tasa NDV` de su propia tabla (DTF fija ya incluida), sin DTF diaria.

Por rendimiento el cálculo va por segmentos de vigencia, no día por día: dentro de una vigencia y un
tramo el interés diario es el mismo, así que `interés × días` equivale a sumar día a día (se prueba).
"""
from bisect import bisect_right

from ..comun import constantes as k


class Buscador:
    """Prepara una vez por llave los segmentos del periodo y busca el tramo por saldo con `bisect`."""

    def __init__(self, tablas, periodo):
        self.tablas, self.periodo, self._seg = tablas, periodo, {}

    def _segmentos(self, llave):
        """[(días, Vigencia)] o motivo (texto) si algún día del periodo queda sin vigencia (R-1.2.5, R-2.3.1)."""
        tabla = self.tablas.get(llave)
        if tabla is None:
            return f"No hay tabla de tasas para la llave {llave}"
        if tabla.sin_tasa_diaria or llave == k.LLAVE_SIN_TASA_DIARIA:                # R-2.3.5, ACLARAR-9
            return f"la tabla {llave} no tiene tasa diaria"
        if tabla.bloqueada:
            return f"la tabla {llave} está bloqueada: {tabla.bloqueada}"
        p = self.periodo
        fechas = [v.fecha for v in tabla.vigencias]
        i = bisect_right(fechas, p.fecha_inicial) - 1
        if i < 0:
            primera = fechas[0].strftime("%d/%m/%Y") if fechas else "ninguna"
            return (f"La tabla {llave} no tiene vigencia para el periodo {p.etiqueta} "
                    f"(la primera empieza el {primera}): cargue el archivo de tasas con una vigencia anterior")
        segmentos, inicio = [], 0
        for v in tabla.vigencias[i + 1:] + [None]:
            if v is None or v.fecha > p.fecha_final:
                segmentos.append((p.dias - inicio, tabla.vigencias[i]))
                break
            corte = (v.fecha - p.fecha_inicial).days
            segmentos.append((corte - inicio, tabla.vigencias[i]))
            i, inicio = i + 1, corte
        return segmentos

    def tasas(self, llave, saldo):
        """([(días, EA, NDV)], None) o (None, motivo). EA y NDV tal como están en el archivo (R-2.3.2, R-2.3.3)."""
        if llave not in self._seg:
            self._seg[llave] = self._segmentos(llave)
        segmentos = self._seg[llave]
        if isinstance(segmentos, str):
            return None, segmentos
        salida = []
        for dias, v in segmentos:
            j = bisect_right(v.saldos, saldo) - 1                                       # mayor Desde ≤ saldo; Hasta no se usa
            if j < 0:
                return None, f"No hay tramo para el saldo {saldo} en la llave {llave} (vigencia del {v.fecha:%d/%m/%Y})"
            salida.append((dias, v.eas[j], v.ndvs[j]))
        return salida, None
