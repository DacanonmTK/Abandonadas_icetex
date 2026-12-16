"""E3 · Módulos 1 y 2 — Líneas de detalle, registro de control y archivo VA / VI (R-3.1.x, R-3.2.x).

Origen legacy: `Formulas!AW3:BB3` (detalle de 75 caracteres) y `Datos!AF12` (registro de control de
113). El texto se arma a mano, sin `format` regional: el mismo archivo en cualquier equipo (ESC-3.1.6).
El archivo se escribe con nombre temporal y se renombra al final: nunca queda uno a medias (RG-004).
Inactivas (RG-012, R-3.1.6, R-3.2.7): se arma igual que abandonadas y solo se ajusta el texto final.
"""
from datetime import datetime
from decimal import Decimal

from ..comun import constantes as k
from ..comun import mensajes as m
from ..comun.dinero import texto_importe, texto_tasa
from ..comun.errores import ErrorNegocio, ErrorSistema


class ArchivoExiste(Exception):
    """Ya hay un archivo VA con ese nombre: la pantalla pregunta antes de reemplazarlo (ESC-3.2.4)."""


def linea_detalle(r):
    """75 caracteres: cuenta de 20, tipo, saldo, remuneración, acumulada, tasa EA (R-3.1.1 a R-3.1.4)."""
    cuenta = f"{k.PREFIJO_CUENTA}{r.centro:04d}000{r.cuenta}"                  # AW3
    tipo = "1" if r.producto == 1 else "3"                                       # R-3.1.2 · AX3
    try:
        linea = (cuenta + tipo + texto_importe(r.saldo_c) + texto_importe(r.periodo_c)
                 + texto_importe(r.acumulada_c) + texto_tasa(r.tasa_ea))         # AY3:BB3
    except ValueError as e:                                                      # ACLARAR-23: falla a la vista
        raise ErrorNegocio(f"La cuenta {r.cuenta} (llave {r.llave}) no cabe en el archivo VA: {e}. "
                           "Corrija el archivo de tasas o el insumo y vuelva a cargarlos") from e
    if len(linea) != k.LARGO_DETALLE:
        raise ValueError(f"la línea de la cuenta {r.cuenta} mide {len(linea)} y no {k.LARGO_DETALLE}")
    return linea


def detalle_de(r, proceso):
    """Línea de detalle según el proceso: inactivas = la de abandonadas sin el "00" inicial y con punto decimal (R-3.1.6)."""
    linea = linea_detalle(r)
    if proceso != k.INACTIVAS:
        return linea
    linea = linea[k.CEROS_INICIALES_INACTIVAS:].replace(",", ".")
    if len(linea) != k.LARGO_DETALLE - k.CEROS_INICIALES_INACTIVAS:
        raise ValueError(f"la línea de la cuenta {r.cuenta} mide {len(linea)} en inactivas")
    return linea


def tasa_ponderada(resultados):
    """R-3.2.3: Σ interés EA / Σ saldo trasladado × 100 (Datos!AB11), sobre todas las cuentas (ACLARAR-18)."""
    saldo = sum(r.saldo_c for r in resultados)
    return Decimal(sum(r.interes_ea_c for r in resultados)) / Decimal(saldo) * 100 if saldo else Decimal(0)


def linea_control(periodo, resultados):
    """Registro de control de 113 caracteres (R-3.2.1 a R-3.2.5); totales sobre las cuentas con línea."""
    linea = (k.TIPO_ENTIDAD + k.CODIGO_ENTIDAD + periodo.texto_fecha_inicial + periodo.texto_fecha_final
             + texto_tasa(tasa_ponderada(resultados))
             + texto_importe(sum(r.saldo_c for r in resultados), 20)
             + texto_importe(sum(r.periodo_c for r in resultados), 20)
             + texto_importe(sum(r.acumulada_c for r in resultados), 20)
             + f"{len(resultados):09d}" + f"{periodo.consecutivo:05d}")
    if periodo.proceso == k.INACTIVAS:                                            # R-3.2.7: punto decimal en todo el archivo
        linea = linea.replace(",", ".")
    if len(linea) != k.LARGO_CONTROL:
        raise ValueError(f"el registro de control mide {len(linea)} y no {k.LARGO_CONTROL}")
    return linea


def escribir_va(carpeta, periodo, resultados, reemplazar=None):
    """Escribe `VA0101300nnn.TXT` o `VI0101300nnn.TXT` según el proceso (ASCII, CRLF en cada línea). R-3.2.6: completo o no se escribe. R-3.1.5: solo cuentas CALCULADA, en el orden del insumo. `reemplazar`: None pregunta, True conserva el anterior."""
    if not resultados:
        raise ErrorNegocio(m.SIN_CUENTAS_ARCHIVO)
    destino = carpeta / periodo.nombre_archivo
    if destino.exists():
        if reemplazar is None:
            raise ArchivoExiste(destino.name)
        if not reemplazar:
            raise ErrorNegocio(f"No se reemplazó {destino.name}. Cambie el consecutivo o acepte reemplazarlo")
    temporal = destino.with_name(destino.name + ".tmp")
    try:
        with open(temporal, "w", encoding="ascii", newline="") as f:
            f.write(linea_control(periodo, resultados) + "\r\n")
            for r in resultados:
                f.write(detalle_de(r, periodo.proceso) + "\r\n")
        if destino.exists():
            destino.replace(destino.with_name(f"{destino.stem}_anterior_{datetime.now():%Y%m%d_%H%M%S}{destino.suffix}"))
        temporal.replace(destino)
    except ErrorNegocio:
        temporal.unlink(missing_ok=True)
        raise
    except (OSError, UnicodeEncodeError) as e:
        temporal.unlink(missing_ok=True)
        raise ErrorSistema(f"No se pudo escribir el archivo VA ({getattr(e, 'strerror', None) or e.__class__.__name__}). "
                           "Revise la carpeta y el espacio y vuelva a intentar") from e
    return destino
