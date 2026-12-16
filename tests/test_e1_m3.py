import pytest

from reliquidador_icetex.comun.errores import ErrorNegocio
from reliquidador_icetex.e1_carga.periodo import crear_periodo


def test_ESC_1_3_1_noviembre_consecutivo_41():
    p = crear_periodo("2026-11", "41")
    assert (p.fecha_inicial.isoformat(), p.fecha_final.isoformat(), p.dias) == ("2026-11-01", "2026-11-30", 30)
    assert p.nombre_archivo == "VA0101300041.TXT"
    assert (p.texto_fecha_inicial, p.texto_fecha_final) == ("01112026", "30112026")


def test_ESC_1_3_2_diciembre_31_dias():
    p = crear_periodo("2026-12", 7)
    assert p.dias == 31 and p.fecha_final.isoformat() == "2026-12-31"


def test_ESC_1_3_5_febrero_2027_28_dias():
    assert crear_periodo("2027-02", 1).dias == 28
    assert crear_periodo("2028-02", 1).dias == 29


@pytest.mark.parametrize("consec", ["", None, "4a", "0", "100000", "-3", "4.5"])
def test_ESC_1_3_3_consecutivo_invalido(consec):
    with pytest.raises(ErrorNegocio, match="consecutivo"):
        crear_periodo("2026-11", consec)


@pytest.mark.parametrize("mes", ["", None, "2026-13", "noviembre", "2026-00"])
def test_ESC_1_3_4_mes_sin_elegir(mes):
    with pytest.raises(ErrorNegocio, match="Elija el mes"):
        crear_periodo(mes, 41)


def test_R_1_3_3_consecutivo_maximo():
    assert crear_periodo("2026-11", 99999).nombre_archivo == "VA0101399999.TXT"

def test_ESC_1_3_6_inactivas_nombre_y_fechas():
    p = crear_periodo("2026-11", 40, "INACTIVAS")
    assert p.nombre_archivo == "VI0101300040.TXT"
    assert (p.texto_fecha_inicial, p.texto_fecha_final) == ("20261101", "20261130")       # R-3.2.7: aaaammdd
    assert p.carpeta_salida == "2026-11_00040_inactivas"


def test_abandonadas_sigue_igual_y_su_carpeta_no_choca_con_inactivas():
    a, i = crear_periodo("2026-11", 40), crear_periodo("2026-11", 40, "INACTIVAS")
    assert a.carpeta_salida == "2026-11_00040" and a.carpeta_salida != i.carpeta_salida


@pytest.mark.parametrize("proceso", ["", None, "OTRO", "inactivas"])
def test_ESC_1_3_7_proceso_sin_elegir(proceso):
    with pytest.raises(ErrorNegocio, match="Elija el proceso"):
        crear_periodo("2026-11", 41, proceso)
