"""Edge en modo aplicación por preferencia; si no está, el navegador predeterminado."""
import os
import shutil
import subprocess
import webbrowser
from pathlib import Path


def buscar_edge():
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(variable)
        if base:
            ruta = Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
            if ruta.is_file():
                return str(ruta)
    return shutil.which("msedge")


def abrir(url):
    edge = buscar_edge()
    if edge:
        try:
            subprocess.Popen([edge, f"--app={url}"])
            return
        except OSError:
            pass
    webbrowser.open(url)
