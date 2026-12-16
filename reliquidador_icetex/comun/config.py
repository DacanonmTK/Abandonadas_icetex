"""Rutas por configuración externa (RG-011). Solo rutas, nunca reglas. Ausente o dañada → defaults + aviso."""
import configparser
import os
from dataclasses import dataclass
from pathlib import Path

RUTA_LOCAL = r"C:\Reliquidador_ICETEX"
AVISO_CONFIG_DANADA = "La configuración está dañada; se usan las carpetas por defecto. Avise a soporte"


@dataclass
class Config:
    carpeta_local: Path

    @property
    def entrada(self):
        return self.carpeta_local / "entrada"

    @property
    def salida(self):
        return self.carpeta_local / "salida"

    @property
    def logs(self):
        return self.carpeta_local / "logs"


def cargar_config(ruta):
    """Devuelve (Config, avisos). Nunca lanza: un config.ini ausente es normal (todo es opcional)."""
    ruta, avisos, local = Path(ruta), [], ""
    if ruta.is_file():
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read(ruta, encoding="utf-8-sig")
            local = parser.get("rutas", "carpeta_local", fallback="").strip()
        except (configparser.Error, UnicodeDecodeError, OSError):
            local = ""
            avisos.append(AVISO_CONFIG_DANADA)
    return Config(Path(local or RUTA_LOCAL)), avisos


def asegurar_local(conf, alterna=None):
    """Crea la carpeta local; si no se puede escribir usa la del usuario. Devuelve (Config, aviso o None)."""
    alterna = alterna or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Reliquidador_ICETEX"
    for destino, aviso in ((conf.carpeta_local, None),
                           (alterna, f"No se pudo escribir en {conf.carpeta_local}; se usa {alterna}")):
        try:
            for sub in ("entrada", "salida", "logs"):
                (destino / sub).mkdir(parents=True, exist_ok=True)
            probe = destino / "logs" / ".prueba"
            probe.write_text("ok")
            probe.unlink()
            return Config(destino), aviso
        except OSError:
            continue
    raise OSError("No hay una carpeta donde escribir. Avise a soporte")
