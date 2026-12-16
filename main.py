"""Punto de entrada: `python -B main.py`. Solo encadena (config → motor → servidor → navegador); sin lógica de negocio."""
import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
LIBRERIAS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Reliquidador_ICETEX" / "libs"
if LIBRERIAS.is_dir():  # las instala Preparar_Entorno.bat, sin tocar el resto del Python del equipo
    sys.path.insert(0, str(LIBRERIAS))

try:
    from reliquidador_icetex.comun.config import asegurar_local, cargar_config
    from reliquidador_icetex.ejecucion import Motor
    from reliquidador_icetex.ui import navegador, servidor
except ImportError as e:
    sys.exit(f"El equipo no está preparado (falta {e.name}). Ejecute primero Preparar_Entorno.bat")


def main(argv=None):
    p = argparse.ArgumentParser(description="Reliquidador de cuentas abandonadas ICETEX")
    p.add_argument("--config", default=str(RAIZ / "config.ini"))
    p.add_argument("--sin-navegador", action="store_true")
    args = p.parse_args(argv)
    config, avisos = cargar_config(args.config)
    config, aviso = asegurar_local(config)
    motor = Motor(config, avisos + ([aviso] if aviso else []))
    s = servidor.crear_servidor(servidor.Aplicacion(motor))
    url = servidor.url_de(s)
    print("Reliquidador ICETEX en ejecución. No cierre esta ventana mientras trabaja.")
    print(f"Si la pantalla no se abre sola, copie esta dirección en Edge: {url}", flush=True)
    if not args.sin_navegador:
        navegador.abrir(url)
    servidor.servir(s)
    print("Reliquidador ICETEX cerrado.")


if __name__ == "__main__":
    main()
