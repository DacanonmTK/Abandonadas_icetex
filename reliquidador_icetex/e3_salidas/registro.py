"""E3 · Módulo 3 — Registro de la corrida (RG-005, R-3.3.5).

Fecha y hora de inicio y fin, usuario, periodo, consecutivo, insumos con huella SHA-256, conteos, totales,
decisiones de control y salidas. Nunca incluye registros de cuentas.
"""
import getpass
import hashlib
import json
from datetime import datetime


def huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _ahora():
    return datetime.now().isoformat(timespec="seconds")


class Registro:
    def __init__(self, carpeta, usuario=None):
        self.carpeta, self.usuario = carpeta, usuario or getpass.getuser()
        self.datos = {"usuario": self.usuario, "decisiones": [], "salidas": [], "avisos_del_sistema": []}
        self.ruta = None

    def iniciar(self, periodo, insumos):
        self.datos.update(inicio=_ahora(), periodo=periodo.etiqueta, proceso=periodo.proceso, consecutivo=periodo.consecutivo,
                          insumos=[{"nombre": p.name, "sha256": huella(p), "bytes": p.stat().st_size} for p in insumos])
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta = self.carpeta / f"corrida_{datetime.now():%Y%m%d_%H%M%S}_{periodo.consecutivo:05d}.json"
        self.guardar()

    def decision(self, control, **datos):
        self.datos["decisiones"].append({"control": control, "hora": _ahora(), **datos})
        self.guardar()

    def nota(self, texto):
        self.datos["avisos_del_sistema"].append(texto)

    def cerrar(self, resumen, salidas, estado):
        t = resumen.totales if resumen else None
        self.datos.update(
            fin=_ahora(), estado=estado, salidas=list(salidas),
            conteos=resumen and {"leidas": resumen.leidas, "validas": resumen.validas, "rechazadas": resumen.rechazadas,
                                 "sin_tasa": resumen.sin_tasa, "en_archivo": resumen.en_archivo},
            totales=t and {"saldo_c": t.saldo_c, "previo_c": t.previo_c, "periodo_c": t.periodo_c,
                           "acumulada_c": t.acumulada_c, "diferencia_c": resumen.diferencia_c})
        self.guardar()

    def guardar(self):
        if self.ruta:
            self.ruta.write_text(json.dumps(self.datos, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
