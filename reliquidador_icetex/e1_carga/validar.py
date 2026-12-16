"""E1 · Módulo 1 — Validaciones V-01 a V-10 por cuenta (R-1.1.3 a R-1.1.6) y aviso de CONTRATO (R-1.1.8).

Una cuenta inválida no detiene la corrida (RG-003): se lista con fila, campo, valor, código y qué
hacer, y se siguen las demás. Nada se corrige, completa ni recorta (spec E1, "no debe").
"""
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from ..comun import constantes as k
from ..comun import mensajes as m
from ..comun.dinero import a_centavos
from ..comun.excel_round import a_decimal

TOPE_ENTERO = 10 ** (k.MAX_ENTEROS_CUENTA + 2)   # centavos que caben en 12+2


@dataclass(slots=True)
class Cuenta:
    fila: int
    centro: int
    cuenta: str          # MAE-CUENTA tal cual, 9 dígitos
    producto: int        # R-1.1.6: primer dígito de MAE-CUENTA
    subproducto: int
    saldo: Decimal       # sin redondear (Formulas!D2)
    previo: Decimal      # Interes Acumulado (vacío = 0)
    llave: str


@dataclass(slots=True)
class Rechazo:
    fila: int
    campo: str
    valor: object
    codigo: str
    que_hacer: str


@dataclass(slots=True)
class Aviso:
    fila: int
    campo: str
    valor: object
    texto: str


@dataclass
class ResultadoValidacion:
    cuentas: list = field(default_factory=list)
    rechazos: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    leidas: int = 0
    filas_rechazadas: int = 0


def _texto_entero(v):
    """'200000001' desde 200000001, 200000001.0 o '200000001'; None si no es un entero sin signo."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return str(v) if v >= 0 else None
    if isinstance(v, float):
        return str(int(v)) if v >= 0 and v == int(v) else None
    if isinstance(v, str) and v.isascii() and v.isdigit():
        return v
    return None


def _numero(v):
    """Decimal finito o None. Texto con punto decimal; nunca se adivina otro formato."""
    if v is None or isinstance(v, bool):
        return None
    try:
        d = a_decimal(v)
    except (InvalidOperation, TypeError, ValueError):
        return None
    return d if d.is_finite() else None


def validar_filas(filas, llaves_con_tabla, progreso=None, largo_contrato=None, proceso=""):
    """`filas` genera (fila, 25 valores). Devuelve ResultadoValidacion con todas las filas decididas.
    `largo_contrato`: si se da, avisa cuando CONTRATO no mide eso (R-1.1.8); nunca rechaza por eso."""
    r = ResultadoValidacion()
    vistas = {}
    con_contrato = malas = primera = 0
    rechazo = lambda fila, campo, v, cod, **kw: r.rechazos.append(  # noqa: E731
        Rechazo(fila, campo, v, cod, m.QUE_HACER[cod].format(**kw)))
    for fila, f in filas:
        r.leidas += 1
        if progreso and r.leidas % 5000 == 0:
            progreso(r.leidas)
        antes = len(r.rechazos)
        if f[k.IDX_CONTRATO] is None:                                              # V-10
            rechazo(fila, "CONTRATO", None, "V-10")
        if largo_contrato and f[k.IDX_CONTRATO] is not None:                      # R-1.1.8
            con_contrato += 1
            contrato = _texto_entero(f[k.IDX_CONTRATO])
            if contrato is None or len(contrato) != largo_contrato:
                malas, primera = malas + 1, primera or fila
        cuenta = _texto_entero(f[k.IDX_CUENTA])
        texto_cuenta = cuenta if cuenta is not None else f[k.IDX_CUENTA]
        if cuenta is not None and cuenta[0] not in "12":                          # V-01 (un no dígito es V-07)
            rechazo(fila, "MAE-CUENTA", f[k.IDX_CUENTA], "V-01")
        if cuenta is None or len(cuenta) != 9:                                    # V-07
            rechazo(fila, "MAE-CUENTA", f[k.IDX_CUENTA], "V-07")
        sub = _texto_entero(f[k.IDX_SUBPRODU])
        if sub is None:                                                           # V-02
            rechazo(fila, "MAE-SUBPRODU", f[k.IDX_SUBPRODU], "V-02")
        centro = _texto_entero(f[k.IDX_CENTRO_ALTA])
        if centro is None or len(centro) > 4:                                     # V-06
            rechazo(fila, "MAE-CENTRO-ALTA", f[k.IDX_CENTRO_ALTA], "V-06")
        saldo = _numero(f[k.IDX_SALDO])
        if saldo is None:                                                         # V-04
            rechazo(fila, "MAE-SALDO-DISPUE", f[k.IDX_SALDO], "V-04")
        elif saldo < 0 or a_centavos(saldo) >= TOPE_ENTERO:                       # V-05
            rechazo(fila, "MAE-SALDO-DISPUE", f[k.IDX_SALDO], "V-05")
        previo = Decimal(0)
        if f[k.IDX_ACUMULADO] is None:
            r.avisos.append(Aviso(fila, "Interes Acumulado", None, "Interes Acumulado vacío: se toma 0, como Excel"))
        else:
            previo = _numero(f[k.IDX_ACUMULADO])
            if previo is None:                                                    # V-08
                rechazo(fila, "Interes Acumulado", f[k.IDX_ACUMULADO], "V-08")
            elif previo < 0 or a_centavos(previo) >= TOPE_ENTERO:                 # V-09
                rechazo(fila, "Interes Acumulado", f[k.IDX_ACUMULADO], "V-09")
        llave = None
        if cuenta is not None and cuenta[0] in "12" and sub is not None:
            llave = f"{cuenta[0]}-{int(sub)}"
            if llave not in llaves_con_tabla:                                     # V-03
                rechazo(fila, "MAE-SUBPRODU", f[k.IDX_SUBPRODU], "V-03", llave=llave)
        if len(r.rechazos) > antes:
            r.filas_rechazadas += 1
            continue
        producto = int(cuenta[0])                                                  # R-1.1.6
        dado = _texto_entero(f[k.IDX_PRODUCTO])
        if f[k.IDX_PRODUCTO] is not None and dado != str(producto):
            r.avisos.append(Aviso(fila, "MAE-PRODUCTO", f[k.IDX_PRODUCTO],
                                  f"MAE-PRODUCTO no coincide con MAE-CUENTA: se usa {producto}"))
        clave = (int(centro), cuenta)                                              # R-1.1.4
        if clave in vistas:
            r.avisos.append(Aviso(fila, "MAE-CUENTA", texto_cuenta,
                                  f"Cuenta repetida en las filas {vistas[clave]} y {fila}: se calculan ambas"))
        else:
            vistas[clave] = fila
        r.cuentas.append(Cuenta(fila, int(centro), cuenta, producto, int(sub), saldo, previo, llave))
    if malas:
        texto = m.AVISO_CONTRATO_NINGUNA if malas == con_contrato else m.AVISO_CONTRATO_ALGUNAS
        r.avisos.append(Aviso(primera, "CONTRATO", None, texto.format(
            malas=malas, con=con_contrato, largo=largo_contrato, proceso=proceso.capitalize(), primera=primera)))
    return r
