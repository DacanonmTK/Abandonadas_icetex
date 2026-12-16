from decimal import Decimal

import pytest

from reliquidador_icetex.comun.errores import ErrorNegocio
from reliquidador_icetex.e2_calculo.calculo import Resultado
from reliquidador_icetex.e3_salidas.plano_va import detalle_de, linea_detalle

D = Decimal


def res(centro=268, cuenta="200009000", producto=2, saldo=740400, periodo=480, acum=6816, ea="0.8", iea=5923):
    return Resultado(2, centro, cuenta, producto, f"{producto}-19", 30, D(ea), saldo, periodo, acum, iea, 0)


def test_ESC_3_1_1_caso_de_referencia():
    linea = linea_detalle(res())
    assert linea == "00130268000200009000" "3" "000000007404,00" "000000000004,80" "000000000068,16" "00,800000"
    assert len(linea) == 75


def test_ESC_3_1_2_producto_1_es_tipo_1():
    assert linea_detalle(res(producto=1, cuenta="100009000"))[20] == "1"


def test_ESC_3_1_3_importe_0_05():
    assert linea_detalle(res(periodo=5))[36:51] == "000000000000,05"


def test_ESC_3_1_4_importe_cero():
    assert linea_detalle(res(saldo=0, periodo=0, acum=0))[21:66] == "000000000000,00" * 3


def test_ESC_3_1_5_centro_9():
    assert linea_detalle(res(centro=9)).startswith("00130009000")


def test_ESC_3_1_6_no_depende_de_la_configuracion_regional(monkeypatch):
    import locale
    esperado = linea_detalle(res())
    for nombre in ("Spanish_Colombia.1252", "English_United States.1252"):
        try:
            locale.setlocale(locale.LC_ALL, nombre)
        except locale.Error:
            continue
        assert linea_detalle(res()) == esperado
    locale.setlocale(locale.LC_ALL, "C")


def test_ESC_3_1_8_tasa_que_no_cabe_se_rechaza_a_la_vista():
    with pytest.raises(ErrorNegocio, match="2-19"):
        linea_detalle(res(ea="100"))

def test_ESC_3_1_9_inactivas_caso_de_referencia():
    linea = detalle_de(res(), "INACTIVAS")
    assert linea == "130268000200009000" "3" "000000007404.00" "000000000004.80" "000000000068.16" "00.800000"
    assert len(linea) == 73


def test_R_3_1_6_abandonadas_no_cambia_y_inactivas_es_la_misma_linea_ajustada():
    for r in (res(), res(centro=9, producto=1, cuenta="100009000", periodo=5, saldo=0, acum=0)):
        base = detalle_de(r, "ABANDONADAS")
        assert base == linea_detalle(r) and len(base) == 75 and "," in base
        assert detalle_de(r, "INACTIVAS") == base[2:].replace(",", ".")
