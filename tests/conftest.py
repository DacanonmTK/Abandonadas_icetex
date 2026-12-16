import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
MUESTRA = RAIZ / "muestra_icetex.xlsx"


@pytest.fixture
def carpeta(tmp_path):
    return tmp_path


@pytest.fixture
def muestra():
    """Solo lectura y en streaming; se omite si no está o está abierta en Excel."""
    try:
        with open(MUESTRA, "rb") as f:
            f.read(4)
    except OSError as e:
        pytest.skip(f"muestra_icetex.xlsx no disponible ({e.strerror}); la equivalencia se prueba en cuanto se pueda leer")
    return MUESTRA
