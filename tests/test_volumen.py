"""Pruebas de volumen (marca `lenta`): las filas se generan por programa, nunca se leen de la muestra.
Los tiempos reales y la memoria se miden en el equipo del cliente (PRUEBAS_EN_CLIENTE.txt)."""
import time
from decimal import Decimal

import openpyxl
import pytest

from reliquidador_icetex.e1_carga.insumo import Insumo
from reliquidador_icetex.e1_carga.periodo import crear_periodo
from reliquidador_icetex.e1_carga.validar import validar_filas
from reliquidador_icetex.e2_calculo.calculo import Resultado
from reliquidador_icetex.e3_salidas.reporte import escribir_reporte
from reliquidador_icetex.e3_salidas.resumen import resumir
from tests.datos import NOMBRES, fila_cuenta

N = 425_000


def escribir_grande(ruta, n):
    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("Datos")
    ws.append(NOMBRES)
    for i in range(n):
        ws.append(fila_cuenta(centro=i % 9000, cuenta=f"2{i % 100000000:08d}", saldo=1000 + i % 5000, previo=i % 100))
    wb.save(ruta)


@pytest.mark.lenta
def test_ESC_1_1_10_425000_cuentas(tmp_path):
    ruta = tmp_path / "grande.xlsx"
    escribir_grande(ruta, N)
    avances = []
    inicio = time.monotonic()
    with Insumo(ruta) as ins:
        r = validar_filas(ins.filas(), {"2-19"}, avances.append)
    print(f"\nvalidar {N} cuentas: {time.monotonic() - inicio:.0f} s")
    assert r.leidas == N and len(r.cuentas) + r.filas_rechazadas == N and not r.rechazos
    assert avances and avances[-1] > N - 5000                      # el avance se informa durante la lectura (RG-008)
    assert r.cuentas[-1].fila == N + 1 and r.cuentas[0].saldo == Decimal(1000)


@pytest.mark.lenta
def test_ESC_3_3_3_el_reporte_de_425000_cuentas_cabe_en_un_xlsx(tmp_path):
    p = crear_periodo("2026-11", 41)
    rs = [Resultado(i + 2, i % 9000, f"2{i:08d}", 2, "2-19", 30, Decimal("0.8"), 740400, 480, 6816, 5923, 6336)
          for i in range(N)]
    inicio = time.monotonic()
    ruta = escribir_reporte(tmp_path / "r.xlsx", p, resumir(p, rs, N, 0, 0), rs, [], [], [])
    print(f"\nreporte {N} cuentas: {time.monotonic() - inicio:.0f} s, {ruta.stat().st_size / 1e6:.0f} MB")
    wb = openpyxl.load_workbook(ruta, read_only=True)
    assert [n for n in wb.sheetnames if n.startswith("Calculadas")] == ["Calculadas"]
    filas = sum(1 for _ in wb["Calculadas"].iter_rows(values_only=True))
    assert filas == N + 1 < 1_048_576
