"""Arma dist/Reliquidador_ICETEX_v<version>.zip (perfil-packaging-offline).

Las librerías (openpyxl, et_xmlfile) son Python puro: un solo juego de .whl sirve para 3.13 y 3.15.

  python -m pip download -r requirements.txt -d <carpeta> --only-binary=:all: --no-deps

Uso (desde la raíz del proyecto): python empaquetar.py <carpeta con los .whl>
El paquete NO incluye la muestra, config.ini, logs ni salidas; los únicos .xlsx son los de plantillas/ (cuentas vacía y tasas, ambas con el formato del libro original y sin cuentas).
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from reliquidador_icetex.comun.constantes import VERSION

RAIZ = Path(__file__).resolve().parent
ARCHIVOS = ["main.py", "preparar_entorno.py", "requirements.txt", "Preparar_Entorno.bat", "Ejecutar_Reliquidador.bat",
            "config.ini.ejemplo", "LEEME_INSTALACION.txt", "PRUEBAS_EN_CLIENTE.txt"]
DOCS = RAIZ / "docs" / "pdf"
PLANTILLAS = RAIZ / "plantillas"       # plantilla de cuentas (vacía) y archivo de tasas: la pantalla los ofrece para descargar


def normalizar(nombre):
    return re.sub(r"[-_.]+", "_", nombre).lower()


def requisitos(texto=None):
    """{librería: versión} de requirements.txt."""
    texto = (RAIZ / "requirements.txt").read_text(encoding="utf-8") if texto is None else texto
    return {normalizar(n): v for n, v in re.findall(r"^([\w.-]+)==([^\s;]+)", texto, re.M)}


def revisar_wheels(nombres, texto=None):
    """Diferencias entre los .whl y requirements.txt; vacía si coinciden."""
    esperados = {(n, v) for n, v in requisitos(texto).items()}
    hay = {(normalizar(w.split("-")[0]), w.split("-")[1]): w for w in nombres}
    diferencias = []
    faltan = sorted(f"{n}=={v}" for n, v in esperados - hay.keys())
    if faltan:
        diferencias.append(f"faltan {', '.join(faltan)}")
    sobran = sorted(w for k, w in hay.items() if k not in esperados)
    if sobran:
        diferencias.append(f"sobran {', '.join(sobran)}")
    return diferencias


def armar(destino, wheels):
    destino.mkdir(parents=True)
    for nombre in ARCHIVOS:
        if (RAIZ / nombre).is_file():
            shutil.copy2(RAIZ / nombre, destino / nombre)
    if DOCS.is_dir():
        for pdf in DOCS.glob("*.pdf"):
            shutil.copy2(pdf, destino / pdf.name)
    if PLANTILLAS.is_dir():
        shutil.copytree(PLANTILLAS, destino / "plantillas", ignore=shutil.ignore_patterns("~$*"))
    shutil.copytree(RAIZ / "reliquidador_icetex", destino / "reliquidador_icetex",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.xlsx"))
    (destino / "libs").mkdir()
    for w in wheels:
        shutil.copy2(w, destino / "libs" / Path(w).name)


def main(carpeta_wheels, salida=RAIZ / "dist"):
    wheels = sorted(Path(carpeta_wheels).glob("*.whl"))
    diferencias = revisar_wheels([w.name for w in wheels])
    if diferencias:
        sys.exit("Los .whl no coinciden con requirements.txt:\n  " + "\n  ".join(diferencias))
    if subprocess.run([sys.executable, "-B", "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-m", "not lenta"],
                      cwd=RAIZ).returncode:
        sys.exit("Las pruebas fallan; no se empaqueta")
    nombre = f"Reliquidador_ICETEX_v{VERSION}"
    # Se arma en temporal: en dist/ solo queda el ZIP (OneDrive puede tomar carpetas de dist/)
    with tempfile.TemporaryDirectory() as tmp:
        armar(Path(tmp) / nombre, wheels)
        salida.mkdir(parents=True, exist_ok=True)
        zip_final = shutil.make_archive(str(salida / nombre), "zip", tmp, nombre)
    print(f"ZIP: {zip_final}")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        main(sys.argv[1])
    else:
        sys.exit(__doc__)
