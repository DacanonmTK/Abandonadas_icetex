import openpyxl

import main as principal
from reliquidador_icetex.ui import servidor
from tests.datos import fila_cuenta
from tests.test_e2_m1 import correr, motor_listo


def test_main_arranca_sin_navegador(tmp_path, monkeypatch, capsys):
    ini = tmp_path / "config.ini"
    ini.write_text(f"[rutas]\ncarpeta_local = {tmp_path / 'local'}\n", encoding="utf-8")
    monkeypatch.setattr(servidor, "servir", lambda s: None)
    principal.main(["--config", str(ini), "--sin-navegador"])
    salida = capsys.readouterr().out
    assert "http://127.0.0.1:" in salida and "?t=" in salida
    assert (tmp_path / "local" / "salida").is_dir()


def test_ESC_2_4_1_de_punta_a_punta(tmp_path):
    """Excel de cuentas y de tasas sintéticos → validar → confirmar → calcular → VA, reporte e insumo siguiente."""
    filas = [fila_cuenta(centro=268, cuenta="200009000"), fila_cuenta(centro=9, cuenta="300000001")]
    m = correr(motor_listo(tmp_path, filas))
    m.confirmar_totales(True)
    e = m.estado()
    assert e["estado"] == "CORRIDA_TERMINADA" and e["resumen"]["rechazadas"] == 1
    lineas = m.salida_de("va").read_bytes().decode("ascii").split("\r\n")
    assert lineas[1] == "00130268000200009000" "3" "000000007404,00" "000000000004,80" "000000000068,16" "00,800000"   # ESC-3.1.1
    assert len(lineas[0]) == 113 and lineas[0].endswith("000000001" "00041") and lineas[2] == ""                         # ESC-3.2.1
    assert m.salida_de("va").name == "VA0101300041.TXT"
    wb = openpyxl.load_workbook(m.salida_de("reporte"), read_only=True)
    assert [r[3] for r in wb["Rechazadas"].iter_rows(min_row=2, values_only=True)] == ["V-01"]       # ESC-3.3.2
    sig = list(openpyxl.load_workbook(m.salida_de("siguiente"), read_only=True).active.iter_rows(min_row=2, values_only=True))
    assert sig[0][24] == 68.16 and sig[0][8] == 2 and sig[1][24] == 63.36                              # ESC-3.3.5
    registro = next((tmp_path / "local" / "logs").glob("corrida_*.json")).read_text(encoding="utf-8")
    assert "C-01" in registro and "C-03" in registro and "sha256" in registro                          # ESC-3.3.4


def test_RG_006_los_insumos_no_se_modifican(tmp_path):
    m = motor_listo(tmp_path)
    antes = {n: (tmp_path / n).read_bytes() for n in ("cuentas.xlsx", "tasas.xlsx")}
    copias = {t: a["ruta"].read_bytes() for t, a in m.archivos.items()}
    correr(m)
    assert {n: (tmp_path / n).read_bytes() for n in antes} == antes
    assert {t: a["ruta"].read_bytes() for t, a in m.archivos.items()} == copias


def test_ESC_1_1_13_corrida_completa_con_xlsb(tmp_path):
    from pathlib import Path
    from reliquidador_icetex.comun.config import Config
    from reliquidador_icetex.ejecucion import Motor
    a = Path(__file__).parent / "archivos"
    m = Motor(Config(tmp_path / "local"))
    for tipo, n in (("cuentas", "cuentas_sintetica.xlsb"), ("tasas", "tasas_sintetica.xlsb")):
        with open(a / n, "rb") as f:
            m.recibir(tipo, n, f, (a / n).stat().st_size)
    m.fijar_periodo("2026-11", 41, "ABANDONADAS")
    m.validar()
    m.esperar()
    e = correr_motor(m)
    assert e["estado"] == "CORRIDA_TERMINADA" and (e["resumen"]["en_archivo"], e["resumen"]["rechazadas"]) == (2, 1)
    m.confirmar_totales(True)
    sig = list(openpyxl.load_workbook(m.salida_de("siguiente"), read_only=True).active.iter_rows(min_row=2, values_only=True))
    assert len(sig) == 3 and sig[0][8] == 2 and sig[0][0].isoformat()[:10] == "2026-01-05"   # la fecha sigue siendo fecha


def correr_motor(m):
    return correr(m).estado()
