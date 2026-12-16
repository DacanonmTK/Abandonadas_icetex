from decimal import Decimal

from reliquidador_icetex.comun.dinero import a_centavos, texto_importe, texto_tasa, texto_dinero
from reliquidador_icetex.comun.excel_round import excel_round


def test_ESC_2_4_2_mitad_hacia_afuera():
    assert excel_round(0.125, 2) == Decimal("0.13")
    assert excel_round(Decimal("0.125"), 2) == Decimal("0.13")
    assert excel_round(-0.125, 2) == Decimal("-0.13")
    assert excel_round(2.675, 2) == Decimal("2.68")   # round() de Python da 2.67


def test_ESC_2_4_3_suma_binaria_da_4_80():
    suma = 4.799999999999999   # lo que da una suma binaria de 30 intereses diarios
    assert suma != 4.8
    assert excel_round(suma, 2) == Decimal("4.80")
    assert a_centavos(suma) == 480


def test_importe_de_ancho_fijo():
    assert texto_importe(480) == "000000000004,80"
    assert texto_importe(5) == "000000000000,05"
    assert texto_importe(0) == "000000000000,00"
    assert texto_importe(123456, 20) == "00000000000000001234,56"


def test_tasa_2_mas_6():
    assert texto_tasa(0.8) == "00,800000"
    assert texto_tasa(12.3456789) == "12,345679"
    assert texto_tasa(0) == "00,000000"


def test_texto_dinero_sin_regional():
    assert texto_dinero(123456789) == "1.234.567,89"
    assert texto_dinero(-5) == "-0,05"
