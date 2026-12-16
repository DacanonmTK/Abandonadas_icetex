"""E2 · Módulo 1 — Motor de la corrida (R-2.1.1 a R-2.1.4, RG-004, RG-006, RG-008).

R-2.1.2: no hay fecha de caducidad (no se consulta la fecha del equipo para calcular).
R-2.1.3: etapa, hora de inicio de cada etapa, avance y tiempo total en `estado()`.
Solo encadena las etapas: leer tasas → leer y validar cuentas → (C-01) → calcular → (C-02) → salidas →
(C-03). No tiene reglas de negocio ni `input`/`print`. El trabajo corre en un hilo y el avance se consulta
con `estado()`. Los insumos nunca se modifican: el resultado va a salidas nuevas (RG-006).
"""
import hashlib
import threading
import traceback
from datetime import datetime
from pathlib import Path

from .comun import constantes as k
from .comun import mensajes as m
from .comun.errores import ErrorNegocio, ErrorSistema
from .e1_carga.insumo import Insumo
from .e1_carga.periodo import crear_periodo
from .e1_carga.tasas import leer_tasas
from .e1_carga.validar import validar_filas
from .e2_calculo.busqueda import Buscador
from .e2_calculo.calculo import calcular_todas
from .e3_salidas.plano_va import ArchivoExiste, escribir_va
from .e3_salidas.registro import Registro
from .e3_salidas.reporte import escribir_reporte
from .e3_salidas.resumen import resumir
from .e3_salidas.siguiente_mes import escribir_siguiente_mes

MAX_BYTES = 1 << 30                 # 1 GiB por archivo subido
EXTENSIONES = (".xlsx", ".xlsm", ".xlsb")
MAX_LISTADO = 200                   # filas de rechazos y avisos que se envían a la pantalla
TIPOS = ("cuentas", "tasas")

# Estados de la pantalla
ESPERANDO, VALIDANDO, CALCULANDO, GENERANDO = "ESPERANDO_ARCHIVOS", "VALIDANDO", "CALCULANDO", "GENERANDO"
REVISION_SIN_TASA, PIDE_REEMPLAZO = "REVISION_SIN_TASA", "PIDE_REEMPLAZO"


def _hora(t):
    return t.strftime("%H:%M:%S") if t else None


class Motor:
    def __init__(self, config, avisos=(), usuario=None):
        self.config, self.avisos, self.usuario = config, list(avisos), usuario
        self.candado = threading.RLock()
        self._hilo = None
        self.nuevo()

    # ---- ciclo de vida ----
    def nuevo(self):
        """Empieza una corrida limpia (no toca archivos ya generados)."""
        with self.candado:
            self.estado_, self.mensaje, self.etapas = ESPERANDO, "", []
            self.avance, self.inicio, self.fin = {"procesadas": 0, "total": 0}, None, None
            self.archivos, self.periodo = {}, None
            self.carga = self.validacion = self.resultados = self.sin_tasa = self.resumen = self.registro = None
            self.c01 = self.c03 = False
            self.salidas, self._carpeta_salida, self._id = {}, None, datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    @property
    def ocupado(self):
        return bool(self._hilo and self._hilo.is_alive())

    def esperar(self, timeout=None):
        if self._hilo:
            self._hilo.join(timeout)

    def cerrar(self):
        self.esperar(5)

    def _exigir(self, *estados):
        if self.ocupado or self.estado_ not in estados:
            raise ErrorNegocio("Esta acción no está disponible en este momento")

    def _lanzar(self, funcion, *args):
        self._hilo = threading.Thread(target=self._proteger, args=(funcion, *args), daemon=True)
        self._hilo.start()

    def _proteger(self, funcion, *args):
        """Una falla de sistema o inesperada detiene la corrida con mensaje claro; el servidor sigue vivo."""
        try:
            funcion(*args)
        except ErrorNegocio as e:
            self._fallar(str(e), INSUMO=True)
        except ErrorSistema as e:
            self._fallar(str(e))
        except Exception:
            traza = self.config.logs / f"error_{datetime.now():%Y%m%d_%H%M%S}.log"
            try:
                traza.parent.mkdir(parents=True, exist_ok=True)
                traza.write_text(traceback.format_exc(), encoding="utf-8")
            except OSError:
                pass
            self._fallar(m.FALLA_INESPERADA)

    def _fallar(self, mensaje, INSUMO=False):
        with self.candado:
            self.estado_ = k.INSUMO_BLOQUEADO if INSUMO and self.estado_ == VALIDANDO else k.CORRIDA_FALLIDA
            self.mensaje, self.fin = mensaje, datetime.now()
            self._cerrar_etapa()
            self.salidas = {} if self.estado_ == k.CORRIDA_FALLIDA else self.salidas
        if self.registro:
            self.registro.cerrar(self.resumen, [], self.estado_)

    def _etapa(self, nombre, total=0):
        with self.candado:
            self._cerrar_etapa()
            self.etapas.append({"nombre": nombre, "inicio": datetime.now(), "fin": None})
            self.avance = {"procesadas": 0, "total": total}

    def _cerrar_etapa(self):
        if self.etapas and self.etapas[-1]["fin"] is None:
            self.etapas[-1]["fin"] = datetime.now()

    def _progreso(self, n):
        self.avance["procesadas"] = n

    # ---- entrada ----
    def recibir(self, tipo, nombre, flujo, largo):
        """Copia local del archivo con su SHA-256 (RG-005); el navegador no entrega rutas."""
        self._exigir(ESPERANDO, k.INSUMO_LISTO, k.INSUMO_BLOQUEADO, k.CORRIDA_FALLIDA)
        nombre = Path(str(nombre)).name
        if tipo not in TIPOS or not nombre.lower().endswith(EXTENSIONES):
            raise ErrorNegocio("Cargue un libro de Excel (.xlsx, .xlsm o .xlsb)")
        if not 0 < largo <= MAX_BYTES:
            raise ErrorNegocio("El archivo está vacío o supera el tamaño máximo permitido")
        carpeta = self.config.entrada / self._id
        destino, h, resta = carpeta / f"{tipo}_{nombre}", hashlib.sha256(), largo
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            with open(destino, "wb") as f:
                while resta:
                    bloque = flujo.read(min(1 << 20, resta))
                    if not bloque:
                        break
                    f.write(bloque)
                    h.update(bloque)
                    resta -= len(bloque)
        except OSError as e:
            destino.unlink(missing_ok=True)
            raise ErrorSistema(m.FALLA_SISTEMA.format(detalle=e.strerror or "disco")) from e
        if resta:
            destino.unlink(missing_ok=True)
            raise ErrorNegocio("El archivo llegó incompleto. Vuelva a elegirlo")
        with self.candado:
            self.archivos[tipo] = {"ruta": destino, "nombre": nombre, "bytes": largo, "sha256": h.hexdigest()}
            self.estado_, self.mensaje, self.validacion, self.carga, self.c01 = ESPERANDO, "", None, None, False
        return tipo

    def fijar_periodo(self, mes, consecutivo, proceso=None):
        """R-1.3.4: el proceso es obligatorio; sin él la pantalla no avanza."""
        self._exigir(ESPERANDO, k.INSUMO_LISTO, k.INSUMO_BLOQUEADO, k.CORRIDA_FALLIDA)
        self.periodo = crear_periodo(mes, consecutivo, proceso)
        if self.estado_ != ESPERANDO:
            self.estado_, self.c01 = ESPERANDO, False
        return self.periodo

    # ---- E1 ----
    def validar(self):
        self._exigir(ESPERANDO, k.INSUMO_LISTO, k.INSUMO_BLOQUEADO, k.CORRIDA_FALLIDA)
        if self.periodo is None:
            crear_periodo(None, None)       # lanza el mensaje que corresponde
        for tipo, texto in (("cuentas", "el Excel de cuentas"), ("tasas", "el archivo de tasas")):
            if tipo not in self.archivos:
                raise ErrorNegocio(f"Cargue {texto} antes de validar")
        with self.candado:
            self.estado_, self.mensaje, self.etapas, self.inicio, self.fin = VALIDANDO, "", [], datetime.now(), None
            self.c01 = self.c03 = False
            self.salidas = {}
        self._lanzar(self._trabajo_validar)

    def _trabajo_validar(self):
        self.registro = Registro(self.config.logs, self.usuario)
        self.registro.iniciar(self.periodo, [a["ruta"] for a in self.archivos.values()])
        for aviso in self.avisos:
            self.registro.nota(aviso)
        self._etapa("Leer tasas")
        self.carga = leer_tasas(self.archivos["tasas"]["ruta"])
        self._etapa("Leer y validar cuentas")
        with Insumo(self.archivos["cuentas"]["ruta"]) as ins:
            self.validacion = validar_filas(ins.filas(), set(self.carga.tablas), self._progreso,
                                         k.LARGO_CONTRATO[self.periodo.proceso], self.periodo.proceso)
        with self.candado:
            self._cerrar_etapa()
            self.avance = {"procesadas": self.validacion.leidas, "total": self.validacion.leidas}
            self.estado_ = k.INSUMO_LISTO

    def confirmar_insumo(self, acepta):
        """C-01 — Confirmación del insumo: el analista revisó rechazos, avisos y periodo."""
        self._exigir(k.INSUMO_LISTO)
        if not acepta:
            raise ErrorNegocio("Marque que revisó los rechazos y avisos para poder calcular")
        v = self.validacion
        self.registro.decision("C-01", usuario=self.registro.usuario, validas=len(v.cuentas),
                               rechazadas=v.filas_rechazadas, avisos=len(v.avisos) + len(self.carga.avisos))
        self.c01 = True

    # ---- E2 ----
    def calcular(self):
        self._exigir(k.INSUMO_LISTO)
        if not self.c01:
            raise ErrorNegocio("Confirme la revisión del insumo antes de calcular")
        with self.candado:
            self.estado_, self.fin = CALCULANDO, None
        self._lanzar(self._trabajo_calcular)

    def _trabajo_calcular(self):
        cuentas = self.validacion.cuentas
        self._etapa("Calcular", len(cuentas))
        buscador = Buscador(self.carga.tablas, self.periodo)
        self.resultados, self.sin_tasa = calcular_todas(cuentas, buscador, self._progreso)
        self.avance["procesadas"] = len(cuentas)
        if self.sin_tasa:                                                         # C-02
            with self.candado:
                self._cerrar_etapa()
                self.estado_ = REVISION_SIN_TASA
            return
        self.registro.decision("C-02", omitido=True, motivo="no hay cuentas SIN_TASA")
        self._trabajo_generar(None)

    def decidir_sin_tasa(self, decision):
        """C-02 — 'continuar' entrega el archivo sin esas cuentas; 'corregir' vuelve a cargar tasas."""
        self._exigir(REVISION_SIN_TASA)
        if decision not in ("continuar", "corregir"):
            raise ErrorNegocio("Elija una opción")
        self.registro.decision("C-02", usuario=self.registro.usuario, decision=decision, fuera=len(self.sin_tasa))
        if decision == "corregir":
            with self.candado:
                self.archivos.pop("tasas", None)
                self.estado_, self.mensaje = ESPERANDO, "Cargue el archivo de tasas corregido y vuelva a validar"
                self.resultados = self.sin_tasa = self.validacion = self.carga = None
                self.c01 = False
            self.registro.cerrar(None, [], "RECALCULO_SOLICITADO")
            return
        self._lanzar(self._trabajo_generar, None)

    # ---- E3 ----
    def _trabajo_generar(self, reemplazar):
        with self.candado:
            self.estado_ = GENERANDO
        self._etapa("Generar salidas", len(self.resultados))
        v = self.validacion
        self.resumen = resumir(self.periodo, self.resultados, v.leidas, v.filas_rechazadas, len(self.sin_tasa))
        carpeta = self.config.salida / self.periodo.carpeta_salida
        carpeta.mkdir(parents=True, exist_ok=True)
        self._carpeta_salida = carpeta
        try:
            va = escribir_va(carpeta, self.periodo, self.resultados, reemplazar)
        except ArchivoExiste as e:
            with self.candado:
                self._cerrar_etapa()
                self.estado_, self.mensaje = PIDE_REEMPLAZO, m.EXISTE_VA.format(nombre=e)
            return
        reporte = escribir_reporte(carpeta / f"Reporte_control_{self.periodo.etiqueta}_{self.periodo.consecutivo:05d}.xlsx",
                                   self.periodo, self.resumen, self.resultados, v.rechazos, self.sin_tasa,
                                   self.avisos + self.carga.avisos + v.avisos)
        siguiente = escribir_siguiente_mes(
            self.archivos["cuentas"]["ruta"], carpeta / f"Insumo_mes_siguiente_{self.periodo.etiqueta}.xlsx",
            {r.fila: (r.acumulada_c, r.producto) for r in self.resultados})
        with self.candado:
            self.salidas = {"va": va, "reporte": reporte, "siguiente": siguiente}
            self.avance["procesadas"] = self.avance["total"]
            self._cerrar_etapa()
            self.estado_, self.fin = k.CORRIDA_TERMINADA, datetime.now()
        self.registro.cerrar(self.resumen, [p.name for p in self.salidas.values()], k.CORRIDA_TERMINADA)

    def reemplazo(self, acepta):
        """ESC-3.2.4: ya existe el archivo VA; pregunta antes de reemplazarlo."""
        self._exigir(PIDE_REEMPLAZO)
        if not acepta:
            self._fallar(f"No se reemplazó {self.periodo.nombre_archivo}. Cambie el consecutivo o acepte reemplazarlo")
            return
        self._lanzar(self._trabajo_generar, True)

    def confirmar_totales(self, acepta):
        """C-03 — Revisión de totales: habilita las descargas. Con diferencia en el cuadre se puede confirmar y queda en el registro (ACLARAR-21)."""
        self._exigir(k.CORRIDA_TERMINADA)
        if not acepta:
            raise ErrorNegocio("Marque que confirma los totales para habilitar las descargas")
        t = self.resumen.totales
        self.registro.decision("C-03", usuario=self.registro.usuario, saldo_c=t.saldo_c, periodo_c=t.periodo_c,
                               acumulada_c=t.acumulada_c, diferencia_c=self.resumen.diferencia_c)   # R-3.3.2, ACLARAR-21
        self.c03 = True

    def salida_de(self, clave):
        """Ruta de una salida solo si la corrida terminó y el analista confirmó los totales (C-03)."""
        if self.estado_ != k.CORRIDA_TERMINADA or not self.c03 or clave not in self.salidas:
            raise ErrorNegocio("Confirme los totales para habilitar la descarga")
        return self.salidas[clave]

    def carpeta_salida(self):
        return self._carpeta_salida

    def _tiempo_total(self):
        """Corre solo mientras hay trabajo; en las pausas de revisión queda fijo (la pantalla no se repinta)."""
        if not self.inicio:
            return None
        if self.fin:
            fin = self.fin
        elif self.ocupado:
            fin = datetime.now()
        else:
            fin = (self.etapas[-1]["fin"] if self.etapas else None) or datetime.now()
        return round((fin - self.inicio).total_seconds())

    # ---- consulta ----
    def inicio_datos(self):
        return {"max_bytes": MAX_BYTES, "avisos": self.avisos, "usuario": self.registro.usuario if self.registro
                else (self.usuario or __import__("getpass").getuser())}

    def estado(self):
        with self.candado:
            e = {"estado": self.estado_, "mensaje": self.mensaje, "avance": dict(self.avance), "ocupado": self.ocupado,
                 "etapas": [{"nombre": x["nombre"], "inicio": _hora(x["inicio"]), "fin": _hora(x["fin"])} for x in self.etapas],
                 "tiempo_total_s": self._tiempo_total(),
                 "archivos": {t: {"nombre": a["nombre"], "bytes": a["bytes"]} for t, a in self.archivos.items()},
                 "periodo": self.periodo and {"inicial": f"{self.periodo.fecha_inicial:%d/%m/%Y}",
                                              "final": f"{self.periodo.fecha_final:%d/%m/%Y}", "dias": self.periodo.dias,
                                              "consecutivo": self.periodo.consecutivo, "proceso": self.periodo.proceso, "etiqueta": self.periodo.etiqueta, "archivo": self.periodo.nombre_archivo},
                 "c01": self.c01, "c03": self.c03, "descargas": {}}
            if self.validacion and self.carga:
                v = self.validacion
                bloqueadas = [{"llave": t.llave, "motivo": t.bloqueada} for t in self.carga.tablas.values() if t.bloqueada]
                e["revision"] = {
                    "leidas": v.leidas, "validas": len(v.cuentas), "rechazadas": v.filas_rechazadas,
                    "avisos": len(v.avisos) + len(self.carga.avisos), "tablas": len(self.carga.tablas),
                    "tablas_bloqueadas": bloqueadas,
                    "rechazos": [[x.fila, x.campo, str(x.valor), x.codigo, x.que_hacer] for x in v.rechazos[:MAX_LISTADO]],
                    "avisos_lista": [[getattr(x, "fila", None), getattr(x, "hoja", ""), x.texto]
                                     for x in (self.carga.avisos + v.avisos)[:MAX_LISTADO]]}
            if self.sin_tasa:
                por_llave = {}
                for s in self.sin_tasa:
                    d = por_llave.setdefault(s.llave, {"llave": s.llave, "cuentas": 0, "motivo": s.motivo})
                    d["cuentas"] += 1
                e["sin_tasa"] = {"total": len(self.sin_tasa), "por_llave": list(por_llave.values())}
            if self.resumen:
                r, t = self.resumen, self.resumen.totales
                e["resumen"] = {
                    "leidas": r.leidas, "validas": r.validas, "rechazadas": r.rechazadas, "sin_tasa": r.sin_tasa,
                    "en_archivo": r.en_archivo, "saldo_c": t.saldo_c, "previo_c": t.previo_c, "periodo_c": t.periodo_c,
                    "acumulada_c": t.acumulada_c, "diferencia_c": r.diferencia_c, "tasa_ponderada": str(round(r.tasa_ponderada, 6)),
                    "por_mes": r.por_mes,
                    "por_llave": [{"llave": ll, "cuentas": x.cuentas, "saldo_c": x.saldo_c, "periodo_c": x.periodo_c,
                                   "acumulada_c": x.acumulada_c} for ll, x in r.por_llave.items()]}
            if self.estado_ == k.CORRIDA_TERMINADA and self.c03:
                e["descargas"] = {c: p.name for c, p in self.salidas.items()}
            return e
