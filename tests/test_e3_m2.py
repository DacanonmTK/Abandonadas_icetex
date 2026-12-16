import pytest

from reliquidador_icetex.comun.errores import ErrorNegocio, ErrorSistema
from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e3_salidas import plano_va
from reliquidador_icetex.e3_salidas.plano_va import ArchivoExiste, escribir_va, linea_control
from tests.test_e3_m1 import res

NOV41 = crear_periodo("2026-11", 41)


def test_ESC_3_2_1_archivo_con_control_y_dos_lineas(tmp_path):
    ruta = escribir_va(tmp_path, NOV41, [res(), res(cuenta="200009001", saldo=100, periodo=0, acum=0, iea=1)])
    assert ruta.name == "VA0101300041.TXT"
    datos = ruta.read_bytes()
    assert datos.endswith(b"\r\n") and datos.count(b"\r\n") == 3 and b"\n" not in datos.replace(b"\r\n", b"")
    lineas = datos.decode("ascii").split("\r\n")[:-1]
    assert [len(x) for x in lineas] == [113, 75, 75]
    assert lineas[0].startswith("01013" "01112026" "30112026")
    assert lineas[0][-14:] == "000000002" "00041"           # Total_Cuentas y consecutivo
    assert not (tmp_path / "VA0101300041.TXT.tmp").exists()


def test_R_3_2_4_totales_de_20_mas_2():
    l = linea_control(NOV41, [res(saldo=740400, periodo=480, acum=6816), res(saldo=100, periodo=5, acum=7)])
    assert l[30:53] == "00000000000000007405,00"           # Σ saldo trasladado
    assert l[53:76] == "00000000000000000004,85"
    assert l[76:99] == "00000000000000000068,23"


def test_ESC_3_2_2_tasa_ponderada():
    # saldos 100 y 300 (centavos 10000 y 30000), interés EA 1 y 2 → 3/400 × 100 = 0,75
    l = linea_control(NOV41, [res(saldo=10000, iea=100), res(saldo=30000, iea=200)])
    assert l[21:30] == "00,750000"


def test_tasa_ponderada_con_saldos_en_cero_es_cero():
    assert linea_control(NOV41, [res(saldo=0, periodo=0, acum=0, iea=0)])[21:30] == "00,000000"


def test_ESC_3_2_3_sin_cuentas_no_hay_archivo(tmp_path):
    with pytest.raises(ErrorNegocio, match="No hay cuentas para el archivo"):
        escribir_va(tmp_path, NOV41, [])
    assert list(tmp_path.iterdir()) == []


def test_ESC_3_2_4_ya_existe_pregunta_y_conserva_el_anterior(tmp_path):
    escribir_va(tmp_path, NOV41, [res()])
    with pytest.raises(ArchivoExiste):
        escribir_va(tmp_path, NOV41, [res()])
    nuevo = escribir_va(tmp_path, NOV41, [res(), res()], reemplazar=True)
    assert nuevo.read_bytes().count(b"\r\n") == 3
    anteriores = [p for p in tmp_path.iterdir() if p.name != nuevo.name]
    assert len(anteriores) == 1 and "anterior" in anteriores[0].name and anteriores[0].read_bytes().count(b"\r\n") == 2


def test_ESC_3_2_4_no_reemplazar_deja_todo_igual(tmp_path):
    escribir_va(tmp_path, NOV41, [res()])
    with pytest.raises(ErrorNegocio, match="No se reemplazó"):
        escribir_va(tmp_path, NOV41, [res()], reemplazar=False)
    assert len(list(tmp_path.iterdir())) == 1


def test_ESC_3_2_5_falla_a_mitad_no_deja_archivo_final(tmp_path, monkeypatch):
    llamadas = []
    original = plano_va.linea_detalle

    def falla(r):
        llamadas.append(1)
        if len(llamadas) == 3:
            raise OSError("disco lleno")
        return original(r)
    monkeypatch.setattr(plano_va, "linea_detalle", falla)
    with pytest.raises(ErrorSistema, match="No se pudo"):
        escribir_va(tmp_path, NOV41, [res(), res(), res(), res()])
    assert list(tmp_path.iterdir()) == []


def test_ESC_3_2_5_si_ya_habia_archivo_el_anterior_sigue_intacto(tmp_path, monkeypatch):
    escribir_va(tmp_path, NOV41, [res()])
    antes = (tmp_path / "VA0101300041.TXT").read_bytes()
    monkeypatch.setattr(plano_va, "linea_detalle", lambda r: (_ for _ in ()).throw(OSError("sin espacio")))
    with pytest.raises(ErrorSistema):
        escribir_va(tmp_path, NOV41, [res()], reemplazar=True)
    assert (tmp_path / "VA0101300041.TXT").read_bytes() == antes


def test_ESC_3_1_8_tasa_100_detiene_y_no_deja_archivo(tmp_path):
    with pytest.raises(ErrorNegocio, match="no cabe"):
        escribir_va(tmp_path, NOV41, [res(), res(ea="100")])
    assert list(tmp_path.iterdir()) == []


def test_ESC_3_2_6_saldos_en_cero_tasa_ponderada_cero(tmp_path):
    ruta = escribir_va(tmp_path, NOV41, [res(saldo=0, periodo=0, acum=0, iea=0)])
    assert ruta.read_text(encoding="ascii").split("\r\n")[0][21:30] == "00,000000"

def test_ESC_3_2_7_inactivas_archivo_vi(tmp_path):
    nov40 = crear_periodo("2026-11", 40, "INACTIVAS")
    ruta = escribir_va(tmp_path, nov40, [res(saldo=740400, periodo=480, acum=6816), res(cuenta="200009001", saldo=100, periodo=0, acum=0, iea=1)])
    assert ruta.name == "VI0101300040.TXT"
    lineas = ruta.read_bytes().decode("ascii").split("\r\n")[:-1]
    assert [len(x) for x in lineas] == [113, 73, 73] and all("," not in x for x in lineas)
    assert lineas[0].startswith("01013" "20261101" "20261130")
    assert lineas[0][-14:] == "000000002" "00040"
    assert lineas[0][30:53] == "00000000000000007405.00"           # totales con punto
    assert lineas[1].startswith("130268000200009000" "3")           # sin el "00" inicial


def test_ESC_3_2_8_mismo_consecutivo_en_otro_proceso_no_pide_reemplazo(tmp_path):
    escribir_va(tmp_path, crear_periodo("2026-11", 40), [res()])
    ruta = escribir_va(tmp_path, crear_periodo("2026-11", 40, "INACTIVAS"), [res()])
    assert ruta.name == "VI0101300040.TXT" and (tmp_path / "VA0101300040.TXT").exists()
