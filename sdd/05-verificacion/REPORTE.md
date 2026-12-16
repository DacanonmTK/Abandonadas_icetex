---
fase: verificacion
fecha: 2026-12-15
spec: 00_apoyo 0.7 · E1 0.7 · E2 0.6 · E3 0.7
plan: 0.1 · tareas 1.0 (+TAR-042 a 044)
conclusion: conforme
---

# Reporte de verificación — Reliquidador de cuentas abandonadas ICETEX

## Conclusión: **conforme** (segunda verificación, 2026-12-15)

Lo construido cumple la spec 0.7 y el TO-BE, y reproduce el libro actual en las 988 cuentas de la muestra.
La brecha B-1 (decisiones D-1 a D-6) se cerró con ACLARAR-21 a 26: spec 0.7 aprobada por David, código y pruebas
actualizados. Lo único que queda es B-2, que no es un hueco de spec ni de código: son mediciones que solo se
pueden hacer en el equipo del cliente (`PRUEBAS_EN_CLIENTE.txt`) y no se declaran verificadas aquí.

## Resultados

| Comprobación | Resultado |
|---|---|
| `python -m pytest` (suite completa, incluidas las pruebas `lenta` de 425 000 cuentas y la equivalencia) | **149 pruebas en verde**, 0 omitidas (5 min) |
| `python -m pyflakes reliquidador_icetex main.py tests` | limpio |
| `trazabilidad.py` | **0 huecos**, 0 preguntas abiertas, 3 avisos (la spec nombra "macro", que es el legacy; se dejan) |
| Cada `R-…` de la spec tiene su ID en el código | Sí (incluidas R-1.1.7 y R-1.2.8) (los 9 que faltaban se anotaron en esta fase: R-1.2.2, R-1.2.6, R-2.1.2, R-2.1.3, R-2.2.2, R-2.3.4, R-3.1.2, R-3.1.5, R-3.2.6) |
| Equivalencia con el libro (ESC-2.4.6, ESC-3.1.7) | 988 cuentas: 0 diferencias en `AD`, `Y`, `AB`, `AE` y en las líneas de `Datos!AF` (posiciones 1–66 sin enmascarar; tasa contra `AB`) |
| Volumen (ESC-1.1.10, ESC-2.1.3, ESC-3.3.3) | 425 000 cuentas: lectura y validación con avance; reporte de 55 s y 24 MB en una sola hoja. Memoria y tiempos reales: equipo del cliente |
| Pantalla (TAR-032) | recorrido completo comprobado en el navegador integrado; no en Edge del cliente |

## Revisión de consistencia

- **Spec ↔ código:** cada regla tiene su ID; no encontré comportamiento sin escenario. Lo que añadía la implementación (D-1 a D-6) ya está en la spec 0.7.
- **Plan/TO-BE ↔ código:** los carriles coinciden con componentes reales (`ui/`, `ejecucion.py`, `e1_carga/`, `e2_calculo/`, `e3_salidas/`); T-09 = `e1_carga`, T-10 = descarga tras C-03, C-01/C-02/C-03 son acciones del servidor con registro. "Corregir tasas y recalcular" vuelve a cargar tasas conservando el insumo, como dice el TO-BE.
- **Decisiones del README ↔ código:** ACLARAR-1…20 reflejadas (sin caducidad; `2-20` con su tabla; `2-23` y tablas bloqueadas → `SIN_TASA`; mes completo; todos los días causan; producto desde `MAE-CUENTA`; acumulado previo y insumo del mes siguiente; ponderada sobre todas las cuentas; VA con el layout, CRLF/ASCII).
- **Casos manuales:** descritos en `docs/DOCUMENTACION_TECNICA.md` y `PRUEBAS_EN_CLIENTE.txt` con pasos y resultado esperado.
- **Hallazgo menor corregido en la fase:** la tabla de tasas `2-23` de la muestra trae `Base` donde las demás traen `Tasa NDV`; el lector ya la omite (R-2.3.5).

## Brechas

| # | Brecha | Vuelve a | Qué cierra |
|---|---|---|---|
| B-1 | **Cerrada 2026-12-15** (ACLARAR-21 a 26; spec 0.7; código y pruebas ajustados; falta repetir `/sdd:verificar`). Era: decisiones D-1 a D-6 de `sdd/README.md` sin confirmar por David: C-03 bloqueado si el cuadre no cierra; ponderada `00,000000` con saldo 0; tasa EA ≥ 100 detiene con mensaje; `.xlsb` fuera; hoja `Datos` o primera hoja; archivo de tasas sin ningún valor calculado bloquea todo | `/sdd:aclarar` (entran a la spec) | David decide y se anota en la spec y en `sdd/README.md` |
| B-2 | Mediciones del equipo del cliente (EDR, Edge, tiempos y memoria de 425 000 cuentas, tamaño del insumo del mes siguiente, preparación en equipo limpio) | `PRUEBAS_EN_CLIENTE.txt` | Equipo del cliente; no verificable aquí |

## Siguiente paso

`/sdd:documentar`. B-2 se ejecuta en paralelo en el equipo del cliente y se cierra antes de la entrega.
