import datetime as dt
from datetime import date

import pytest

from reliquidador_icetex import ejecucion
from reliquidador_icetex.comun.config import Config
from reliquidador_icetex.comun.errores import ErrorNegocio, ErrorSistema
from reliquidador_icetex.ejecucion import Motor
from tests.datos import escribir_insumo, escribir_tasas, fila_cuenta, tablas_ok


def motor_listo(tmp, filas=None, tablas=None, mes="2026-11", consecutivo=41, proceso="ABANDONADAS"):
    """Motor con cuentas y tasas sintéticas ya cargadas y validadas."""
    m = Motor(Config(tmp / "local"))
    cuentas = escribir_insumo(tmp / "cuentas.xlsx", filas if filas is not None else [fila_cuenta()])
    tasas = escribir_tasas(tmp / "tasas.xlsx", tablas or tablas_ok(("2-19", "1-1")))
    for tipo, ruta in (("cuentas", cuentas), ("tasas", tasas)):
        with open(ruta, "rb") as f:
            m.recibir(tipo, ruta.name, f, ruta.stat().st_size)
    m.fijar_periodo(mes, consecutivo, proceso)
    m.validar()
    m.esperar()
    return m


def correr(m):
    """C-01 → calcular; si hay sin tasa, continúa sin ellas (C-02)."""
    m.confirmar_insumo(True)
    m.calcular()
    m.esperar()
    if m.estado()["estado"] == "REVISION_SIN_TASA":
        m.decidir_sin_tasa("continuar")
        m.esperar()
    return m


def test_ESC_2_1_1_tres_cuentas_con_avance_hasta_3_de_3(tmp_path):
    filas = [fila_cuenta(cuenta=f"20000000{i}") for i in range(1, 4)]
    m = correr(motor_listo(tmp_path, filas))
    e = m.estado()
    assert e["estado"] == "CORRIDA_TERMINADA" and e["resumen"]["en_archivo"] == 3
    assert e["avance"] == {"procesadas": 3, "total": 3}
    assert [x["nombre"] for x in e["etapas"]][:2] == ["Leer tasas", "Leer y validar cuentas"] and e["etapas"][-1]["fin"]
    assert e["tiempo_total_s"] is not None


def test_ESC_2_1_2_sin_caducidad_despues_del_31_12_2026(tmp_path, monkeypatch):
    class Reloj(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 1, 15, 9, 0, 0)
    monkeypatch.setattr(ejecucion, "datetime", Reloj)
    assert correr(motor_listo(tmp_path)).estado()["estado"] == "CORRIDA_TERMINADA"


def test_ESC_2_1_4_el_mismo_insumo_da_el_mismo_resultado(tmp_path):
    motores = []
    for sub in ("a", "b"):
        (tmp_path / sub).mkdir()
        m = correr(motor_listo(tmp_path / sub))
        m.confirmar_totales(True)
        motores.append(m)
    a, b = motores
    assert a.salida_de("va").read_bytes() == b.salida_de("va").read_bytes()


def test_ESC_2_1_5_falla_de_sistema_no_deja_archivo_va(tmp_path, monkeypatch):
    def sin_espacio(*a, **k):
        raise ErrorSistema("No se pudo escribir el archivo VA (sin espacio). Libere espacio y vuelva a intentar")
    monkeypatch.setattr(ejecucion, "escribir_va", sin_espacio)
    m = correr(motor_listo(tmp_path))
    e = m.estado()
    assert e["estado"] == "CORRIDA_FALLIDA" and "sin espacio" in e["mensaje"]
    assert not list((tmp_path / "local" / "salida").rglob("VA*"))
    assert e["descargas"] == {}


def test_falla_inesperada_deja_mensaje_generico_y_traza(tmp_path, monkeypatch):
    monkeypatch.setattr(ejecucion, "calcular_todas", lambda *a, **k: 1 / 0)
    m = correr(motor_listo(tmp_path))
    e = m.estado()
    assert e["estado"] == "CORRIDA_FALLIDA" and "error inesperado" in e["mensaje"] and "ZeroDivision" not in e["mensaje"]
    assert list((tmp_path / "local" / "logs").glob("error_*.log"))


def test_no_se_calcula_sin_confirmar(tmp_path):
    m = motor_listo(tmp_path)
    with pytest.raises(ErrorNegocio, match="Confirme"):
        m.calcular()


def test_R_2_1_x_no_se_cambian_insumos_mientras_calcula(tmp_path):
    m = motor_listo(tmp_path)
    m.confirmar_insumo(True)
    m.estado_ = "CALCULANDO"        # una corrida en curso
    with pytest.raises(ErrorNegocio):
        m.fijar_periodo("2026-12", 5)
    with pytest.raises(ErrorNegocio):
        m.recibir("tasas", "t.xlsx", open(tmp_path / "tasas.xlsx", "rb"), 10)


@pytest.mark.lenta
def test_ESC_2_1_3_425000_cuentas():
    from decimal import Decimal
    from reliquidador_icetex.e1_carga.periodo import crear_periodo
    from reliquidador_icetex.e1_carga.validar import Cuenta
    from reliquidador_icetex.e2_calculo.busqueda import Buscador
    from reliquidador_icetex.e2_calculo.calculo import calcular_todas
    from tests.test_e2_m3 import tabla
    from tests.datos import NDV_REF, SALDO_MIN
    t = tabla((date(2026, 1, 1), [(SALDO_MIN, 0.8, NDV_REF), (500000, 1.5, 0.004)]))
    cuentas = (Cuenta(i, 268, "200009000", 2, 19, Decimal(i % 900000) + Decimal("0.37"), Decimal("63.36"), "2-19")
               for i in range(425000))
    avances = []
    res, sin = calcular_todas(cuentas, Buscador({"2-19": t}, crear_periodo("2026-11", 1)), avances.append)
    assert len(res) == 425000 and not sin and avances


def test_ESC_3_2_7_corrida_completa_de_inactivas_y_abandonadas_en_la_misma_carpeta_de_salida(tmp_path):
    """Mismo insumo, mismo consecutivo: cada proceso deja su archivo en su carpeta y con el mismo cálculo (RG-012)."""
    va, vi = (correr(motor_listo(tmp_path / s, proceso=p, consecutivo=40)) for s, p in
              (("a", "ABANDONADAS"), ("i", "INACTIVAS")) if (tmp_path / s).mkdir() is None)
    for m in (va, vi):
        m.confirmar_totales(True)
    assert va.salida_de("va").name == "VA0101300040.TXT" and vi.salida_de("va").name == "VI0101300040.TXT"
    assert vi.carpeta_salida().name == "2026-11_00040_inactivas" and va.carpeta_salida().name == "2026-11_00040"
    lv, li = (m.salida_de("va").read_bytes().decode("ascii").split("\r\n")[1] for m in (va, vi))
    assert li == lv[2:].replace(",", ".")
