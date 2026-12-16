"""E1 · Módulo 3 — Periodo, proceso y consecutivo (R-1.3.1 a R-1.3.4).

Un solo dato (mes y año) de donde salen los días, las fechas del registro de control y el nombre
del archivo (M-02). Reemplaza `Formulas!C2`, `Datos!AJ4:AJ6`, tecleados por separado (H-07).
"""
import calendar
import re
from dataclasses import dataclass
from datetime import date

from ..comun import constantes as k
from ..comun import mensajes as m
from ..comun.errores import ErrorNegocio


@dataclass(frozen=True)
class Periodo:
    anio: int
    mes: int
    consecutivo: int
    proceso: str = k.ABANDONADAS      # R-1.3.4: la pantalla siempre lo pide; el valor por defecto es solo de la capa interna

    @property
    def fecha_inicial(self):          # R-1.3.2: día 1
        return date(self.anio, self.mes, 1)

    @property
    def dias(self):                   # 28, 29, 30 o 31 (ACLARAR-8)
        return calendar.monthrange(self.anio, self.mes)[1]

    @property
    def fecha_final(self):
        return date(self.anio, self.mes, self.dias)

    @property
    def _formato_fecha(self):         # ddmmaaaa; aaaammdd en inactivas (R-3.2.2, R-3.2.7)
        return "%Y%m%d" if self.proceso == k.INACTIVAS else "%d%m%Y"

    @property
    def texto_fecha_inicial(self):
        return self.fecha_inicial.strftime(self._formato_fecha)

    @property
    def texto_fecha_final(self):
        return self.fecha_final.strftime(self._formato_fecha)

    @property
    def nombre_archivo(self):         # Datos!AJ7: VA (VI en inactivas) + 01 + 013 + consecutivo de 5
        return f"{k.PREFIJO_NOMBRE[self.proceso]}{k.TIPO_ENTIDAD}{k.CODIGO_ENTIDAD}{self.consecutivo:05d}.TXT"

    @property
    def etiqueta(self):
        return f"{self.anio:04d}-{self.mes:02d}"

    @property
    def carpeta_salida(self):         # abandonadas y inactivas pueden repetir consecutivo: no comparten carpeta
        base = f"{self.etiqueta}_{self.consecutivo:05d}"
        return base + "_inactivas" if self.proceso == k.INACTIVAS else base


def crear_periodo(mes, consecutivo, proceso=k.ABANDONADAS):
    """`mes` = "AAAA-MM". Lanza ErrorNegocio con el mensaje para el analista (R-1.3.1, R-1.3.3, R-1.3.4)."""
    if proceso not in k.PROCESOS:
        raise ErrorNegocio(m.ELIJA_PROCESO)
    d = re.fullmatch(r"(\d{4})-(\d{1,2})", str(mes or "").strip())
    if not d or not 1 <= int(d[2]) <= 12:
        raise ErrorNegocio(m.ELIJA_MES)
    texto = str(consecutivo if consecutivo is not None else "").strip()
    if not re.fullmatch(r"\d{1,5}", texto) or not 1 <= int(texto) <= k.CONSECUTIVO_MAX:
        raise ErrorNegocio(m.FALTA_CONSECUTIVO)
    return Periodo(int(d[1]), int(d[2]), int(texto), proceso)
