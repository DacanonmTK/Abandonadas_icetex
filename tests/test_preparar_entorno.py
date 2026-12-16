import subprocess
from pathlib import Path

import preparar_entorno as pe


def falso_pip(returncode=0):
    return lambda orden, **k: subprocess.CompletedProcess(orden, returncode, "salida", "")


def test_version_valida():
    assert pe.version_valida((3, 13, 1), 2**63) and pe.version_valida((3, 15, 2), 2**63)
    assert not pe.version_valida((3, 12, 0), 2**63) and not pe.version_valida((3, 13, 0), 2**31)


def test_paquete_incompleto_pide_el_paquete_completo(tmp_path):
    informe = pe.preparar(tmp_path, tmp_path / "libs_destino", ejecutar=falso_pip(), local=tmp_path / "local")
    assert not informe.listo and "paquete completo" in informe.lineas[-1][2]


def test_preparar_ok_con_pip_falso(tmp_path):
    raiz = Path(pe.RAIZ)
    informe = pe.preparar(raiz, tmp_path / "libs", ejecutar=falso_pip(), local=tmp_path / "local")
    # en el repo no existe libs\ (solo en el paquete): se reporta, no se cae
    assert informe.lineas[0][0] == "OK"
    if (raiz / "libs").exists():
        assert informe.listo


def test_falla_de_pip_se_informa(tmp_path):
    raiz = tmp_path / "paquete"
    (raiz / "libs").mkdir(parents=True)
    for n in ("requirements.txt", "config.ini.ejemplo"):
        (raiz / n).write_text("")
    informe = pe.preparar(raiz, tmp_path / "libs", ejecutar=falso_pip(1), local=tmp_path / "local")
    assert not informe.listo and any(n == "FALTA" and p == "Librerías" for n, p, _ in informe.lineas)
