"""Prepara el equipo del analista (plan §8.1). Sin administrador, sin internet y repetible.

No instala Python, no descarga, no cambia el registro ni variables del sistema. Las librerías van a
%LOCALAPPDATA%\\Reliquidador_ICETEX\\libs desde la carpeta libs\\ del paquete (pip --no-index).
"""
import importlib
import os
import socket
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from reliquidador_icetex.comun.config import asegurar_local, cargar_config
from reliquidador_icetex.ui import navegador as navegador_edge

OK, AVISO, FALTA = "OK", "AVISO", "FALTA"
RAIZ = Path(__file__).resolve().parent
LIBRERIAS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Reliquidador_ICETEX" / "libs"


def version_valida(version=sys.version_info, maximo=sys.maxsize):
    return tuple(version[:2]) in ((3, 13), (3, 15)) and maximo > 2**32


class Informe:
    def __init__(self):
        self.lineas, self.detalle = [], []

    def anotar(self, nivel, punto, texto):
        self.lineas.append((nivel, punto, texto))
        print(f"[{nivel}] {punto}: {texto}", flush=True)

    @property
    def listo(self):
        return not any(n == FALTA for n, _, _ in self.lineas)


def _paquete(raiz):
    """Devuelve el problema encontrado o None."""
    for nombre in ("libs", "requirements.txt", "config.ini.ejemplo"):
        if not (raiz / nombre).exists():
            return f"falta {nombre}"
    return None


def _librerias(raiz, destino, ejecutar, informe):
    orden = [sys.executable, "-m", "pip", "install", "--no-index", f"--find-links={raiz / 'libs'}",
             "--upgrade", "--target", str(destino), "-r", str(raiz / "requirements.txt")]
    print("Instalando librerías (puede tardar un momento)…", flush=True)
    try:
        r = ejecutar(orden, capture_output=True, text=True, errors="replace")
    except OSError as e:
        informe.detalle.append(str(e))
        return informe.anotar(FALTA, "Librerías", "no se pudo ejecutar pip. Envíe el archivo de registro a soporte")
    informe.detalle += [r.stdout, r.stderr]
    if r.returncode:
        return informe.anotar(FALTA, "Librerías", "no se pudieron instalar. Envíe el archivo de registro a soporte")
    informe.anotar(OK, "Librerías", f"instaladas en {destino}")


def _carpetas(conf, informe):
    conf, aviso = asegurar_local(conf)
    try:
        with tempfile.TemporaryFile(dir=conf.salida):
            pass
    except OSError as e:
        informe.anotar(FALTA, "Carpetas locales", f"no se puede escribir en {conf.carpeta_local}: {e}")
        return conf
    informe.anotar(AVISO if aviso else OK, "Carpetas locales", aviso or str(conf.carpeta_local))
    return conf


def _arranque(raiz, destino, informe):
    sys.path[:0] = [str(destino), str(raiz)]
    importlib.invalidate_caches()
    try:
        importlib.import_module("reliquidador_icetex.ejecucion")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
    except Exception as e:  # noqa: BLE001 — cualquier motivo se informa
        informe.detalle.append(repr(e))
        return informe.anotar(FALTA, "Arranque", f"{type(e).__name__}. Si lo bloquea el antivirus, no lo "
                                                 "desactive: avise a soporte y envíe el archivo de registro")
    informe.anotar(OK, "Arranque", "las librerías cargan y el puerto local abre")


def _guardar(informe, carpeta):
    nombre = f"preparacion_{datetime.now():%Y%m%d-%H%M%S}.txt"
    texto = "\n".join([f"[{n}] {p}: {t}" for n, p, t in informe.lineas] + ["", f"Python {sys.version}"]
                      + [d for d in informe.detalle if d])
    for destino in (carpeta / "logs" if carpeta else RAIZ, RAIZ):
        try:
            (destino / nombre).write_text(texto, encoding="utf-8")
            return destino / nombre
        except OSError:
            continue
    return None


def preparar(raiz, destino, ejecutar=subprocess.run, local=None):
    """`local` reemplaza la carpeta local (solo pruebas)."""
    informe = Informe()
    informe.anotar(OK, "Python", sys.version.split()[0])
    problema = _paquete(raiz)
    if problema:
        informe.anotar(FALTA, "Paquete", f"{problema}. Pida a soporte el paquete completo")
        return informe
    informe.anotar(OK, "Paquete", "completo")
    _librerias(raiz, destino, ejecutar, informe)
    conf, avisos = cargar_config(raiz / "config.ini")
    for a in avisos:
        informe.anotar(AVISO, "Configuración", a)
    if local:
        conf = type(conf)(Path(local))
    conf = _carpetas(conf, informe)
    if navegador_edge.buscar_edge():
        informe.anotar(OK, "Navegador", "Microsoft Edge")
    else:
        informe.anotar(AVISO, "Navegador", "no se encontró Edge; se usa el navegador predeterminado")
    if informe.listo:
        _arranque(raiz, destino, informe)
    registro = _guardar(informe, conf.carpeta_local)
    print(f"Detalle: {registro}")
    return informe


def main():
    if not version_valida():
        print("[FALTA] Python: se necesita Python 3.15 o 3.13 de 64 bits. Avise a soporte")
        return 1
    informe = preparar(RAIZ, LIBRERIAS)
    print()
    print("Equipo listo. Ya puede usar Ejecutar_Reliquidador.bat" if informe.listo
          else "El equipo todavía no está listo. Revise las líneas [FALTA]")
    return 0 if informe.listo else 1


if __name__ == "__main__":
    sys.exit(main())
