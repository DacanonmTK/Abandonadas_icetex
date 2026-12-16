"""ESC-2.4.6 y ESC-3.1.7: equivalencia con la muestra (988 cuentas). Solo lectura y en streaming.
Se omite si la muestra no está o está abierta en Excel. Ver sdd/README.md (pendiente de ejecutar)."""
from decimal import Decimal

import openpyxl

from reliquidador_icetex.comun.dinero import a_centavos, texto_tasa
from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e1_carga.tasas import leer_tasas
from reliquidador_icetex.e1_carga.validar import Cuenta
from reliquidador_icetex.e2_calculo.busqueda import Buscador
from reliquidador_icetex.e2_calculo.calculo import reliquidar_cuenta
from reliquidador_icetex.e3_salidas.plano_va import detalle_de, linea_detalle

# Datos!A:AF (0-based): Y previo+periodo, AA días, AB tasa EA, AC saldo, AD periodo, AE interés EA, AF línea
Y, AA, AB, AC, AD, AE, AF = 24, 26, 27, 28, 29, 30, 31
MESES = "2026-11"


def filas_muestra(ruta):
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    try:
        for n, f in enumerate(libro["Datos"].iter_rows(min_row=13, values_only=True), start=13):
            if f[2] in (None, ""):
                break
            yield n, f
    finally:
        libro.close()


def calcular_muestra(muestra):
    """Genera (fila de Datos, Resultado) de las cuentas con tasa; las bloqueadas o sin cobertura se saltan."""
    carga = leer_tasas(muestra)
    periodo = crear_periodo(MESES, 41)
    buscador = Buscador(carga.tablas, periodo)
    for n, f in filas_muestra(muestra):
        cuenta_txt = str(int(f[7]))
        producto = int(cuenta_txt[0])                       # ACLARAR-14
        llave = f"{producto}-{int(f[9])}"
        saldo = Decimal(repr(f[17]))
        previo = Decimal(repr(f[Y])) - Decimal(repr(f[AD]))  # previo = Y − AD
        segs, _ = buscador.tasas(llave, saldo)
        if segs is None:                                      # tablas bloqueadas / sin cobertura: no se comparan
            continue
        yield f, reliquidar_cuenta(Cuenta(n, int(f[6]), cuenta_txt, producto, int(f[9]), saldo, previo, llave), segs)


def test_ESC_2_4_6_988_cuentas_muestra(muestra):
    comparadas = difs = 0
    for f, r in calcular_muestra(muestra):
        comparadas += 1
        esperado = (a_centavos(f[AD]), a_centavos(f[Y]), Decimal(repr(f[AB])), a_centavos(f[AE]))
        if (r.periodo_c, r.acumulada_c, r.tasa_ea, r.interes_ea_c) != esperado:
            difs += 1
    print(f"\nequivalencia: {comparadas} cuentas comparadas")
    assert comparadas > 0
    assert difs == 0, f"{difs} de {comparadas} cuentas difieren del libro"


def test_ESC_3_1_7_lineas_contra_la_muestra(muestra):
    """0 diferencias en los caracteres no enmascarados (posiciones 1–66); la tasa contra Datos!AB con R-3.1.4."""
    comparadas = difs = 0
    for f, r in calcular_muestra(muestra):
        real = f[AF]
        esperada = linea_detalle(r)
        assert len(real) == 75, "la línea de la muestra no mide 75"
        comparadas += 1
        if any(a != "*" and a != b for a, b in zip(real[:66], esperada[:66])) or esperada[66:] != texto_tasa(f[AB]):
            difs += 1
    assert comparadas > 0
    assert difs == 0, f"{difs} de {comparadas} líneas difieren de Datos!AF"

def test_ESC_3_1_10_inactivas_con_las_cuentas_de_la_muestra(muestra):
    """Mismos importes y tasa que abandonadas: solo sin los 2 ceros iniciales y con punto (R-3.1.6, ACLARAR-27)."""
    comparadas = 0
    for _, r in calcular_muestra(muestra):
        inactivas = detalle_de(r, "INACTIVAS")
        assert len(inactivas) == 73 and "," not in inactivas and inactivas == linea_detalle(r)[2:].replace(",", ".")
        comparadas += 1
    assert comparadas > 0
