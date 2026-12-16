import empaquetar
from tests.datos import PLANTILLA_TASAS

WHEELS = ["openpyxl-3.1.5-py2.py3-none-any.whl", "et_xmlfile-2.0.0-py3-none-any.whl", "pyxlsb-1.0.10-py2.py3-none-any.whl"]


def test_empaquetar_no_incluye_muestra_ni_config(tmp_path):
    destino = tmp_path / "paquete"
    empaquetar.armar(destino, [])
    todos = [p.relative_to(destino).as_posix() for p in destino.rglob("*")]
    assert not [p for p in todos if (p.endswith(".xlsx") and not p.startswith("plantillas/"))
                or "muestra" in p or p == "config.ini" or "__pycache__" in p]
    esperadas = {"plantillas/plantilla_cuentas.xlsx"} | ({"plantillas/plantilla_tasas.xlsx"} if PLANTILLA_TASAS.exists() else set())
    assert esperadas <= set(todos)
    assert "main.py" in todos and "reliquidador_icetex/ejecucion.py" in todos
    assert "reliquidador_icetex/ui/static/app.js" in todos and "libs" in todos
    assert "Ejecutar_Reliquidador.bat" in todos and "config.ini.ejemplo" in todos


def test_los_whl_deben_coincidir_con_requirements():
    assert empaquetar.revisar_wheels(WHEELS) == []
    assert "faltan " in empaquetar.revisar_wheels(WHEELS[:1])[0]
    assert "sobran pandas-3.0-cp313-win_amd64.whl" in empaquetar.revisar_wheels(WHEELS + ["pandas-3.0-cp313-win_amd64.whl"])[0]


def test_requirements_sin_pandas_ni_numpy():
    assert set(empaquetar.requisitos()) == {"openpyxl", "et_xmlfile", "pyxlsb"}
