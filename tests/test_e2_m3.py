from datetime import date
from decimal import Decimal

from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e1_carga.tasas import TablaTasas, Vigencia
from reliquidador_icetex.e2_calculo.busqueda import Buscador
from tests.datos import NDV_REF, SALDO_MIN

D = Decimal
NOV = crear_periodo("2026-11", 1)


def tabla(*vigencias, llave="2-19", **kw):
    t = TablaTasas(llave, **kw)
    for fecha, tramos in vigencias:
        t.vigencias.append(Vigencia(fecha, [D(repr(s)) for s, _, _ in tramos], [D(repr(e)) for _, e, _ in tramos],
                                    [D(repr(n)) for _, _, n in tramos]))
    return t


def buscar(t, saldo, periodo=NOV):
    return Buscador({t.llave: t}, periodo).tasas(t.llave, D(str(saldo)))


def test_ESC_2_3_1_tramo_de_referencia():
    segs, motivo = buscar(tabla((date(2026, 1, 1), [(SALDO_MIN, 0.8, NDV_REF)])), 7404)
    assert motivo is None and segs == [(30, D("0.8"), D(repr(NDV_REF)))]


def test_ESC_2_3_2_saldo_justo_debajo_del_borde():
    t = tabla((date(2026, 1, 1), [(SALDO_MIN, 1, 0.01), (500000, 2, 0.02)]))
    assert buscar(t, "499999.99")[0][0][1] == D("1")


def test_ESC_2_3_3_saldo_justo_en_el_borde():
    t = tabla((date(2026, 1, 1), [(SALDO_MIN, 1, 0.01), (500000, 2, 0.02)]))
    assert buscar(t, "500000.00")[0][0][1] == D("2")


def test_ESC_2_3_4_el_hasta_no_se_usa():
    t = tabla((date(2026, 1, 1), [(SALDO_MIN, 1, 0.01), (50000001, 2, 0.02)]))
    assert buscar(t, "50000000.50")[0][0][1] == D("1")


def test_ESC_2_3_5_cambio_de_vigencia_a_mitad_del_periodo():
    t = tabla((date(2026, 10, 1), [(SALDO_MIN, 1, 0.01)]), (date(2026, 11, 15), [(SALDO_MIN, 2, 0.02)]))
    segs, _ = buscar(t, 1000)
    assert [(n, int(ea)) for n, ea, _ in segs] == [(14, 1), (16, 2)]    # 01–14 y 15–30 de noviembre


def test_ESC_2_3_5_vigencia_posterior_al_periodo_no_se_usa():
    t = tabla((date(2026, 10, 1), [(SALDO_MIN, 1, 0.01)]), (date(2026, 12, 1), [(SALDO_MIN, 2, 0.02)]))
    assert buscar(t, 1000)[0] == [(30, D(1), D("0.01"))]


def test_ESC_2_3_6_primera_vigencia_posterior_al_periodo():
    segs, motivo = buscar(tabla((date(2026, 12, 1), [(SALDO_MIN, 1, 0.01)])), 1000)
    assert segs is None and "2-19" in motivo and "01/12/2026" in motivo


def test_vigencia_que_empieza_a_mitad_deja_dias_sin_tasa():
    segs, motivo = buscar(tabla((date(2026, 11, 10), [(SALDO_MIN, 1, 0.01)])), 1000)
    assert segs is None and motivo


def test_saldo_menor_al_primer_tramo_es_sin_tasa():
    segs, motivo = buscar(tabla((date(2026, 1, 1), [(100, 1, 0.01)])), 50)
    assert segs is None and "tramo" in motivo


def test_ESC_2_3_7_llave_2_20_usa_su_propia_tabla():
    segs, _ = buscar(tabla((date(2026, 1, 1), [(SALDO_MIN, 5.67, 0.015)]), llave="2-20"), 1000)
    assert segs[0][1] == D("5.67") and segs[0][2] == D("0.015")


def test_ESC_2_3_8_la_2_23_no_tiene_tasa_diaria():
    segs, motivo = buscar(tabla((date(2026, 1, 1), [(SALDO_MIN, 4, 0.01)]), llave="2-23", sin_tasa_diaria=True), 1000)
    assert segs is None and motivo == "la tabla 2-23 no tiene tasa diaria"


def test_tabla_bloqueada_deja_sin_tasa():
    t = tabla(llave="2-5", bloqueada="Hoja 2-5, fila 128: fecha inválida")
    segs, motivo = buscar(t, 1000)
    assert segs is None and "fila 128" in motivo


def test_ESC_2_3_9_la_tarifa_no_interviene():
    import inspect
    assert list(inspect.signature(Buscador.tasas).parameters) == ["self", "llave", "saldo"]
