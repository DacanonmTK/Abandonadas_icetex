"""Genera las capturas del manual (docs/img/) con la herramienta real y datos sintéticos.

Uso (desde la raíz del proyecto):  python -X utf8 -B docs/generar_imagenes.py

Trabaja en una carpeta temporal; el usuario que se ve es "analista". Usa Microsoft Edge sin ventana vía
playwright: herramienta de documentación, no va al paquete.
"""
import os
import sys
import tempfile
import threading
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ)]

from playwright.sync_api import sync_playwright  # noqa: E402

from reliquidador_icetex.comun.config import Config  # noqa: E402
from reliquidador_icetex.ejecucion import Motor  # noqa: E402
from reliquidador_icetex.ui import servidor  # noqa: E402
from tests.datos import escribir_insumo, escribir_tasas, fila_cuenta, tablas_ok  # noqa: E402

SALIDA = RAIZ / "docs" / "img"


def main():
    SALIDA.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        tmp = Path(tmp)
        filas = ([fila_cuenta(cuenta=f"2000{i:05d}", saldo=1000 + 37 * i) for i in range(1, 9)]
                 + [fila_cuenta(cuenta="300000001"), fila_cuenta(cuenta="200009999", subprod=23)])
        tablas = tablas_ok(("2-19",))
        tablas["2-23"] = [(date(2026, 1, 1), [(-9999999999999.99, 4.0, None)])]
        cuentas = escribir_insumo(tmp / "cuentas_noviembre.xlsx", filas)
        tasas = escribir_tasas(tmp / "tasas_2026.xlsx", tablas)
        motor = Motor(Config(tmp / "local"), [], usuario="analista")
        for tipo, ruta in (("cuentas", cuentas), ("tasas", tasas)):
            with open(ruta, "rb") as f:
                motor.recibir(tipo, ruta.name, f, ruta.stat().st_size)
        motor.fijar_periodo("2026-11", 41)
        s = servidor.crear_servidor(servidor.Aplicacion(motor))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        navegador = p.chromium.launch(channel="msedge")
        pagina = navegador.new_page(viewport={"width": 1280, "height": 900})
        pagina.goto(servidor.url_de(s))
        os.environ["PYTHONIOENCODING"] = "utf-8"

        def foto(nombre, espera):
            pagina.wait_for_selector(espera, timeout=15000)
            pagina.wait_for_timeout(1300)
            pagina.screenshot(path=str(SALIDA / f"{nombre}.png"), full_page=True)

        pagina.wait_for_selector("#validar:not([disabled])")
        pagina.select_option("#mes", "11")
        pagina.fill("#consecutivo", "41")
        pagina.click("#validar")
        foto("01_revision", "text=Revisé los rechazos")
        pagina.check("input[type=checkbox]")
        pagina.get_by_role("button", name="Calcular", exact=True).click()
        foto("02_sin_tasa", "text=Continuar sin estas cuentas")
        pagina.get_by_role("button", name="Continuar sin estas cuentas").click()
        foto("03_totales", "text=Confirmo los totales")
        pagina.check("#paso4 input[type=checkbox]")
        pagina.get_by_role("button", name="Habilitar descargas").click()
        foto("04_descargas", "text=Descargar Archivo VA")
        navegador.close()
        s.shutdown()
        s.server_close()
    print("Capturas en", SALIDA)


if __name__ == "__main__":
    main()
