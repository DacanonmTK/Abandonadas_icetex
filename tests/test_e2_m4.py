from datetime import date
from decimal import Decimal

from reliquidador_icetex.comun.dinero import a_centavos
from reliquidador_icetex.comun.excel_round import excel_round
from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e1_carga.validar import Cuenta
from reliquidador_icetex.e2_calculo.busqueda import Buscador
from reliquidador_icetex.e2_calculo.calculo import reliquidar_cuenta
from tests.datos import NDV_REF, resultado_ref
from tests.test_e2_m3 import D, SALDO_MIN, tabla

NOV = crear_periodo("2026-11", 1)


def cuenta(saldo="7404", previo="63.36", llave="2-19"):
    return Cuenta(2, 268, "200009000", 2, 19, D(saldo), D(previo), llave)


def calcular(c, t):
    segs, _ = Buscador({t.llave: t}, NOV).tasas(t.llave, c.saldo)
    return reliquidar_cuenta(c, segs)


def test_ESC_2_4_1_caso_de_referencia():
    r = calcular(cuenta(), tabla((date(2026, 1, 1), [(SALDO_MIN, 0.8, NDV_REF)])))
    esp = resultado_ref()
    assert (r.dias, r.saldo_c, r.periodo_c, r.acumulada_c, r.interes_ea_c) == (
        esp["dias"], esp["saldo"], esp["periodo"], esp["acumulada"], esp["interes_ea"])
    assert r.tasa_ea == D("0.8")


def test_ESC_2_4_2_interes_del_dia_mitad_hacia_afuera():
    # NDV% × saldo = 0,125 exacto → 0,13 (no 0,12). 30 días → 3,90
    r = calcular(cuenta(saldo="12.5", previo="0"), tabla((date(2026, 1, 1), [(SALDO_MIN, 1, 1)])))
    assert r.periodo_c == 13 * 30


def test_ESC_2_4_3_la_suma_se_redondea_a_centavos():
    r = calcular(cuenta(previo="0.004"), tabla((date(2026, 1, 1), [(SALDO_MIN, 0.8, NDV_REF)])))
    assert r.periodo_c == 480 and r.acumulada_c == 480   # ROUND(0,004 + 4,80; 2) = 4,80


def test_ESC_2_4_4_saldo_cero():
    r = calcular(cuenta(saldo="0"), tabla((date(2026, 1, 1), [(SALDO_MIN, 0.8, NDV_REF)])))
    assert (r.saldo_c, r.periodo_c, r.interes_ea_c, r.dias) == (0, 0, 0, 30)
    assert r.acumulada_c == 6336 and r.tasa_ea == D("0.8")


def test_R_2_4_4_tasa_ea_es_la_del_ultimo_dia():
    t = tabla((date(2026, 10, 1), [(SALDO_MIN, 1, 0.01)]), (date(2026, 11, 15), [(SALDO_MIN, 2, 0.02)]))
    assert calcular(cuenta(), t).tasa_ea == D("2")


def test_segmentos_equivalen_al_dia_por_dia():
    """El interés diario es constante dentro de una vigencia y un tramo, así que ×días equivale a sumar día a día."""
    t = tabla((date(2026, 10, 1), [(SALDO_MIN, 1, 0.0123), (1000, 1.5, 0.0171)]),
              (date(2026, 11, 9), [(SALDO_MIN, 2, 0.0299), (50000, 2.2, 0.0311)]),
              (date(2026, 11, 22), [(SALDO_MIN, 3, 0.0413), (50000, 3.3, 0.0377)]))
    for saldo in ("0", "999.99", "1000", "7404.55", "49999.99", "50000", "123456.78"):
        c = cuenta(saldo=saldo)
        total = Decimal(0)
        for d in range(NOV.dias):
            dia = date(2026, 11, 1 + d)
            v = [x for x in t.vigencias if x.fecha <= dia][-1]
            i = max(j for j, s in enumerate(v.saldos) if s <= c.saldo)
            total += excel_round(v.ndvs[i] / 100 * c.saldo, 2)
        assert calcular(c, t).periodo_c == a_centavos(total), saldo
