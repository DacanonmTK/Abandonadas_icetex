from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e2_calculo.calculo import dias_periodo


def test_ESC_2_2_1_noviembre_30_dias():
    assert dias_periodo(crear_periodo("2026-11", 1)) == 30


def test_ESC_2_2_2_la_fecha_de_activacion_no_corta_dias():
    # R-2.2.1/R-2.2.2: la firma no recibe fechas de la cuenta; todos los días causan.
    import inspect
    assert list(inspect.signature(dias_periodo).parameters) == ["periodo"]
    assert dias_periodo(crear_periodo("2026-11", 1)) == 30


def test_ESC_2_2_3_diciembre_31_dias():
    assert dias_periodo(crear_periodo("2026-12", 1)) == 31
