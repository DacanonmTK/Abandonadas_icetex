---
fase: tareas
version: 1.0
estado: aprobado
plan_version: 0.1
---

# Tareas — Reliquidador de cuentas abandonadas ICETEX

Formato: `- [x] **TAR-nnn** [P] <qué> · cubre: <IDs> · archivos: <rutas> · prueba: <test o manual>`.
`[P]` = puede hacerse en paralelo con la anterior. Paquete: `reliquidador_icetex/`.

Reglas para todas las tareas:
- Cada regla del código lleva en el docstring el ID de la spec y la celda, fórmula o línea de la macro de la que viene.
- Las pruebas usan datos sintéticos hechos a mano (`tests/datos.py`). Solo las pruebas de equivalencia (ESC-2.4.6, ESC-3.1.7) leen la muestra, en streaming y solo lectura; si no está, se omiten con aviso.
- Las pruebas de volumen (ESC-1.1.10, ESC-2.1.3, ESC-3.3.3) generan las filas por programa y llevan la marca `lenta`; los tiempos reales se miden en el cliente.
- Una tarea de pruebas se escribe antes que la de implementación y debe fallar al inicio.

## 1. Preparación

- [x] **TAR-001** Crear la estructura del proyecto (`reliquidador_icetex/` con `comun/`, `e1_carga/`, `e2_calculo/`, `e3_salidas/`, `ui/static/`, `tests/`), `requirements.txt` con versiones exactas, `config.ini.ejemplo`, `.gitignore` (excluye `config.ini`, `*.xlsx`, `salida/`, `logs/`) · cubre: preparación · archivos: `requirements.txt`, `config.ini.ejemplo`, `.gitignore`, `reliquidador_icetex/**/__init__.py` · prueba: —
- [x] **TAR-002** Crear `comun/config.py`: lee `config.ini` solo con rutas; ausente, parcial o dañado → defaults y aviso (RG-002 del plan §5) · cubre: RG-011 · archivos: `reliquidador_icetex/comun/config.py`, `tests/test_config.py` · prueba: `test_RG_011_config_ausente_usa_defaults`, `test_RG_011_config_danada_avisa`
- [x] **TAR-003** [P] Crear `comun/excel_round.py` (`ROUND` de Excel con `Decimal` y `ROUND_HALF_UP`, 15 cifras significativas) y `comun/dinero.py` (centavos enteros ↔ texto) · cubre: RG-002, R-2.4.1, R-2.4.2, ESC-2.4.2, ESC-2.4.3 · archivos: `reliquidador_icetex/comun/excel_round.py`, `reliquidador_icetex/comun/dinero.py`, `tests/test_excel_round.py` · prueba: `test_ESC_2_4_2_mitad_hacia_afuera`, `test_ESC_2_4_3_suma_binaria_da_4_80`
- [x] **TAR-004** [P] Crear `comun/constantes.py` (`MAE-…` literales, las 25 columnas de `Datos!A12:Y12`, estados, constantes `01`, `013`, `0013`, `VA`) y `comun/mensajes.py` (textos en español con "qué hacer") · cubre: RG-001, RG-007, RG-011 · archivos: `reliquidador_icetex/comun/constantes.py`, `reliquidador_icetex/comun/mensajes.py` · prueba: —
- [x] **TAR-005** Crear el generador de datos sintéticos de prueba (Excel de cuentas, archivo de tasas con hojas `<prod>-<subp>`, casos de referencia) · cubre: preparación · archivos: `tests/datos.py`, `tests/conftest.py` · prueba: —

## 2. E1 — Carga y validación

### Módulo 1 — Insumo de cuentas

- [x] **TAR-006** Escribir pruebas del lector del insumo y de las validaciones (deben fallar) · cubre: ESC-1.1.1, ESC-1.1.2, ESC-1.1.3, ESC-1.1.4, ESC-1.1.5, ESC-1.1.6, ESC-1.1.7, ESC-1.1.8, ESC-1.1.9, ESC-1.1.11, ESC-1.1.12 · archivos: `tests/test_e1_m1.py` · prueba: `test_ESC_1_1_1_*` … `test_ESC_1_1_12_*`
- [x] **TAR-007** Implementar el lector en streaming: ubicar la fila de encabezados, comprobar las 25 columnas, leer filas sin cargar el libro entero · cubre: R-1.1.1, R-1.1.2, ESC-1.1.1, ESC-1.1.2, ESC-1.1.11 · archivos: `reliquidador_icetex/e1_carga/insumo.py` · prueba: `tests/test_e1_m1.py`
- [x] **TAR-008** Implementar V-01 a V-10, aviso de cuenta repetida y producto desde `MAE-CUENTA` con aviso de discrepancia · cubre: R-1.1.3, R-1.1.4, R-1.1.5, R-1.1.6, ESC-1.1.3, ESC-1.1.4, ESC-1.1.5, ESC-1.1.6, ESC-1.1.7, ESC-1.1.8, ESC-1.1.9, ESC-1.1.12 · archivos: `reliquidador_icetex/e1_carga/validar.py` · prueba: `tests/test_e1_m1.py`
- [x] **TAR-009** Escribir y pasar la prueba de volumen del insumo (≈425 000 filas generadas por programa, memoria y avance) · cubre: ESC-1.1.10 · archivos: `tests/test_volumen.py` · prueba: `test_ESC_1_1_10_425000_cuentas` (marca `lenta`) — ⚠ avance y tiempos medidos; la memoria máxima no se midió aquí (queda en `PRUEBAS_EN_CLIENTE.txt`)

### Módulo 2 — Tablas de tasas

- [x] **TAR-010** Escribir pruebas del lector de tasas (deben fallar) · cubre: ESC-1.2.1, ESC-1.2.2, ESC-1.2.3, ESC-1.2.4, ESC-1.2.5, ESC-1.2.6 · archivos: `tests/test_e1_m2.py` · prueba: `test_ESC_1_2_1_*` … `test_ESC_1_2_6_*`
- [x] **TAR-011** Implementar `e1_carga/tasas.py`: una hoja por llave, vigencias ordenadas, tramos por saldo, `Tasa EA` y `Tasa NDV` leídas como valores calculados, bloqueo de la tabla por fecha inválida o celda sin valor, avisos de `2-23`, `1-2` antigua y filas de otra llave · cubre: R-1.2.1, R-1.2.2, R-1.2.3, R-1.2.4, R-1.2.5, R-1.2.6, R-1.2.7, ESC-1.2.1, ESC-1.2.2, ESC-1.2.3, ESC-1.2.4, ESC-1.2.5, ESC-1.2.6 · archivos: `reliquidador_icetex/e1_carga/tasas.py` · prueba: `tests/test_e1_m2.py`

### Módulo 3 — Periodo y consecutivo

- [x] **TAR-012** Escribir pruebas del periodo y el consecutivo (deben fallar) · cubre: ESC-1.3.1, ESC-1.3.2, ESC-1.3.3, ESC-1.3.4, ESC-1.3.5 · archivos: `tests/test_e1_m3.py` · prueba: `test_ESC_1_3_1_*` … `test_ESC_1_3_5_*`
- [x] **TAR-013** Implementar `e1_carga/periodo.py`: mes calendario completo (28 a 31 días), consecutivo 1–99999, fechas del encabezado y nombre del archivo derivados de un solo dato · cubre: R-1.3.1, R-1.3.2, R-1.3.3, ESC-1.3.1, ESC-1.3.2, ESC-1.3.3, ESC-1.3.4, ESC-1.3.5 · archivos: `reliquidador_icetex/e1_carga/periodo.py` · prueba: `tests/test_e1_m3.py`

## 3. E2 — Cálculo

### Módulo 2 — Días que causan

- [x] **TAR-014** Escribir pruebas de los días del periodo (deben fallar) · cubre: ESC-2.2.1, ESC-2.2.2, ESC-2.2.3 · archivos: `tests/test_e2_m2.py` · prueba: `test_ESC_2_2_1_*`, `test_ESC_2_2_2_*`, `test_ESC_2_2_3_*`
- [x] **TAR-015** Implementar `dias_periodo`: todos los días causan; ninguna fecha corta · cubre: R-2.2.1, R-2.2.2, R-2.2.3, ESC-2.2.1, ESC-2.2.2, ESC-2.2.3 · archivos: `reliquidador_icetex/e2_calculo/calculo.py` · prueba: `tests/test_e2_m2.py`

### Módulo 3 — Tasa del día

- [x] **TAR-016** Escribir pruebas de la búsqueda de vigencia y tramo (deben fallar) · cubre: ESC-2.3.1, ESC-2.3.2, ESC-2.3.3, ESC-2.3.4, ESC-2.3.5, ESC-2.3.6, ESC-2.3.7, ESC-2.3.8, ESC-2.3.9 · archivos: `tests/test_e2_m3.py` · prueba: `test_ESC_2_3_1_*` … `test_ESC_2_3_9_*`
- [x] **TAR-017** Implementar `e2_calculo/busqueda.py`: mayor vigencia ≤ día, mayor `Desde` ≤ saldo con `bisect`, `Hasta` sin uso, `2-20` con su tabla y DTF fija, `2-23` → `SIN_TASA`, tarifa ignorada · cubre: R-2.3.1, R-2.3.2, R-2.3.3, R-2.3.4, R-2.3.5, R-2.3.6, ESC-2.3.1, ESC-2.3.2, ESC-2.3.3, ESC-2.3.4, ESC-2.3.5, ESC-2.3.6, ESC-2.3.7, ESC-2.3.8, ESC-2.3.9 · archivos: `reliquidador_icetex/e2_calculo/busqueda.py` · prueba: `tests/test_e2_m3.py`

### Módulo 4 — Interés y acumulado

- [x] **TAR-018** Escribir pruebas del interés, acumulado y equivalencia (deben fallar); incluir la prueba que compara el cálculo por segmentos con el día por día · cubre: ESC-2.4.1, ESC-2.4.2, ESC-2.4.3, ESC-2.4.4, ESC-2.4.6 · archivos: `tests/test_e2_m4.py`, `tests/test_equivalencia.py` · prueba: `test_ESC_2_4_1_*`, `test_ESC_2_4_2_*`, `test_ESC_2_4_3_*`, `test_ESC_2_4_4_*`, `test_ESC_2_4_6_988_cuentas_muestra` (se omite sin muestra)
- [x] **TAR-019** Implementar `e2_calculo/calculo.py::reliquidar_cuenta`: interés diario `ROUND(NDV%×saldo,2)` por segmento, `remuneracion_periodo`, `acumulada`, `tasa_ea` del último día, `saldo_trasladado`, `interes_ea` · cubre: R-2.4.1, R-2.4.2, R-2.4.3, R-2.4.4, R-2.4.5, R-2.4.6, ESC-2.4.1, ESC-2.4.2, ESC-2.4.3, ESC-2.4.4, ESC-2.4.6 · archivos: `reliquidador_icetex/e2_calculo/calculo.py` · prueba: `tests/test_e2_m4.py`, `tests/test_equivalencia.py`

### Módulo 1 — Ejecución de la corrida

- [x] **TAR-020** Escribir pruebas de la corrida (deben fallar) · cubre: ESC-2.1.1, ESC-2.1.2, ESC-2.1.3, ESC-2.1.4, ESC-2.1.5 · archivos: `tests/test_e2_m1.py` · prueba: `test_ESC_2_1_1_*` … `test_ESC_2_1_5_*` (ESC-2.1.3 con marca `lenta`)
- [x] **TAR-021** Implementar `ejecucion.py::Motor`: hilo de trabajo, estados de la corrida, avance consultable, hora de inicio de cada etapa y tiempo total, falla de sistema → `CORRIDA_FALLIDA` con mensaje · cubre: R-2.1.1, R-2.1.2, R-2.1.3, R-2.1.4, RG-004, RG-006, RG-008, ESC-2.1.1, ESC-2.1.2, ESC-2.1.3, ESC-2.1.4, ESC-2.1.5 · archivos: `reliquidador_icetex/ejecucion.py` · prueba: `tests/test_e2_m1.py`

## 4. E3 — Salidas

### Módulo 1 — Líneas de detalle

- [x] **TAR-022** Escribir pruebas de la línea de detalle (deben fallar) · cubre: ESC-3.1.1, ESC-3.1.2, ESC-3.1.3, ESC-3.1.4, ESC-3.1.5, ESC-3.1.6, ESC-3.1.7 · archivos: `tests/test_e3_m1.py` · prueba: `test_ESC_3_1_1_*` … `test_ESC_3_1_7_*` (ESC-3.1.7 se omite sin muestra)
- [x] **TAR-023** Implementar `e3_salidas/plano_va.py::linea_detalle`: 75 caracteres, cuenta de 20, tipo 1 o 3, importes 12+3, tasa 2+7, sin depender de la configuración regional · cubre: R-3.1.1, R-3.1.2, R-3.1.3, R-3.1.4, R-3.1.5, ESC-3.1.1, ESC-3.1.2, ESC-3.1.3, ESC-3.1.4, ESC-3.1.5, ESC-3.1.6, ESC-3.1.7 · archivos: `reliquidador_icetex/e3_salidas/plano_va.py` · prueba: `tests/test_e3_m1.py`

### Módulo 2 — Registro de control y archivo VA

- [x] **TAR-024** Escribir pruebas del registro de control y del archivo (deben fallar) · cubre: ESC-3.2.1, ESC-3.2.2, ESC-3.2.3, ESC-3.2.4, ESC-3.2.5 · archivos: `tests/test_e3_m2.py` · prueba: `test_ESC_3_2_1_*` … `test_ESC_3_2_5_*`
- [x] **TAR-025** Implementar el registro de 113 caracteres, la tasa ponderada, el nombre `VA0101300nnn.TXT`, CRLF, nombre temporal y renombre al final, confirmación antes de reemplazar · cubre: R-3.2.1, R-3.2.2, R-3.2.3, R-3.2.4, R-3.2.5, R-3.2.6, ESC-3.2.1, ESC-3.2.2, ESC-3.2.3, ESC-3.2.4, ESC-3.2.5 · archivos: `reliquidador_icetex/e3_salidas/plano_va.py` · prueba: `tests/test_e3_m2.py`

### Módulo 3 — Resumen, reporte y registro

- [x] **TAR-026** Escribir pruebas del resumen, el reporte, el registro y el insumo del mes siguiente (deben fallar) · cubre: ESC-3.3.1, ESC-3.3.2, ESC-3.3.3, ESC-3.3.4, ESC-3.3.5 · archivos: `tests/test_e3_m3.py` · prueba: `test_ESC_3_3_1_*` … `test_ESC_3_3_5_*` (ESC-3.3.3 con marca `lenta`)
- [x] **TAR-027** [P] Implementar `e3_salidas/resumen.py`: totales por llave y por mes, cuadre previo + periodo = acumulada · cubre: R-3.3.1, R-3.3.2, ESC-3.3.1 · archivos: `reliquidador_icetex/e3_salidas/resumen.py` · prueba: `tests/test_e3_m3.py`
- [x] **TAR-028** [P] Implementar `e3_salidas/reporte.py` con `openpyxl` en modo `write_only` (hojas de resumen, calculadas, rechazadas, sin tasa, avisos; partición si pasa de 1 048 576 filas) · cubre: R-3.3.3, ESC-3.3.2, ESC-3.3.3 · archivos: `reliquidador_icetex/e3_salidas/reporte.py` · prueba: `tests/test_e3_m3.py`
- [x] **TAR-029** [P] Implementar `e3_salidas/registro.py`: registro de la corrida con fecha y hora, usuario, insumos con SHA-256, conteos, totales, decisiones de control y salidas · cubre: R-3.3.4, RG-005, ESC-3.3.4 · archivos: `reliquidador_icetex/e3_salidas/registro.py` · prueba: `tests/test_e3_m3.py`
- [x] **TAR-030** Implementar `e3_salidas/siguiente_mes.py`: segunda pasada sobre el Excel de cuentas con `Interes Acumulado` y `MAE-PRODUCTO` actualizados; filas `RECHAZADA` y `SIN_TASA` quedan como llegaron · cubre: R-3.3.5, R-3.3.6, ESC-3.3.5 · archivos: `reliquidador_icetex/e3_salidas/siguiente_mes.py` · prueba: `tests/test_e3_m3.py`

## 5. Controles humanos y pantalla

- [x] **TAR-031** Implementar el servidor local: `127.0.0.1` con puerto libre, token por sesión, comprobación de Host y Origin, `/api/subir`, `/api/accion`, `/api/estado`, `/api/descarga`, vigilante que no cierra a mitad de un cálculo · cubre: RG-009, RG-010 · archivos: `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/navegador.py`, `tests/test_servidor.py` · prueba: `test_RG_009_rechaza_sin_token`, `test_RG_009_rechaza_host_ajeno`, `test_RG_010_no_cierra_calculando`
- [x] **TAR-032** Implementar la pantalla (`index.html`, `app.js`, `estilos.css`, `logo-teknei.png`) con los 4 pasos del boceto, sin CDN ni recursos externos · cubre: RG-007, RG-009 · archivos: `reliquidador_icetex/ui/static/*` · prueba: manual (caso en `PRUEBAS_EN_CLIENTE.txt` y `docs/DOCUMENTACION_TECNICA.md`) — manual: recorrido completo comprobado en el navegador integrado del equipo de desarrollo; falta Edge en el equipo del cliente
- [x] **TAR-033** Implementar C-01 Confirmación del insumo: panel de revisión, casilla y botón Calcular, deshabilitado con `INSUMO_BLOQUEADO` · cubre: C-01, ESC-1.1.2, ESC-1.1.3, ESC-1.1.9, ESC-1.2.2 · archivos: `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/static/app.js`, `tests/test_controles.py` · prueba: `test_C_01_no_calcula_sin_confirmar`, `test_C_01_no_calcula_con_insumo_bloqueado`
- [x] **TAR-034** Implementar C-02 Revisión de cuentas sin tasa: tabla por llave, "Continuar sin estas cuentas" o "Corregir tasas y recalcular"; se omite y se anota si no hay `SIN_TASA` · cubre: C-02, ESC-2.3.6, ESC-2.3.8 · archivos: `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/static/app.js`, `tests/test_controles.py` · prueba: `test_C_02_sin_tasa_exige_decision`, `test_C_02_se_omite_sin_cuentas_sin_tasa`
- [x] **TAR-035** Implementar C-03 Revisión de totales: cuadre visible, casilla de confirmación que habilita las descargas · cubre: C-03, ESC-3.3.1 · archivos: `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/static/app.js`, `tests/test_controles.py` · prueba: `test_C_03_descarga_exige_confirmar`, `test_C_03_diferencia_bloquea_descarga`

## 6. Integración

- [x] **TAR-036** Crear `main.py` que solo encadena (config → motor → servidor → navegador, con `LIBRERIAS` en `%LOCALAPPDATA%`) · cubre: RG-001, RG-009 · archivos: `main.py` · prueba: `tests/test_integracion.py::test_main_arranca_sin_navegador`
- [x] **TAR-037** Escribir la prueba de punta a punta: Excel de cuentas y archivo de tasas sintéticos → validar → confirmar → calcular → archivo VA, reporte e insumo del mes siguiente, con el caso de referencia 68,16 · cubre: ESC-2.4.1, ESC-3.1.1, ESC-3.2.1, ESC-3.3.4, ESC-3.3.5 · archivos: `tests/test_integracion.py` · prueba: `test_ESC_2_4_1_de_punta_a_punta`

## 7. Entrega

- [x] **TAR-038** Escribir `Preparar_Entorno.bat`, `preparar_entorno.py`, `Ejecutar_Reliquidador.bat` (Python 3.13 o 3.15 de 64 bits, sin administrador ni internet) · cubre: entrega · archivos: `Preparar_Entorno.bat`, `preparar_entorno.py`, `Ejecutar_Reliquidador.bat` · prueba: manual — manual: escritos; sin ejecutar en un equipo limpio (`PRUEBAS_EN_CLIENTE.txt` 1–5)
- [x] **TAR-039** Escribir `empaquetar.py` (ZIP con `libs\` de wheels, sin la muestra, sin `config.ini`) y comprobar su contenido · cubre: entrega · archivos: `empaquetar.py`, `tests/test_empaquetar.py` · prueba: `test_empaquetar_no_incluye_muestra_ni_config`
- [x] **TAR-040** Escribir `LEEME_INSTALACION.txt` y `PRUEBAS_EN_CLIENTE.txt` (EDR, versión de Python, Edge, rutas, tiempos de 425 000 cuentas, tamaño del insumo del mes siguiente) · cubre: entrega · archivos: `LEEME_INSTALACION.txt`, `PRUEBAS_EN_CLIENTE.txt` · prueba: manual — manual: escritos
- [x] **TAR-041** Pasar `python -m pytest` y `python -m pyflakes reliquidador_icetex main.py tests` en verde · cubre: entrega · archivos: — · prueba: ambos comandos

## 8. Cambios por ACLARAR-21 a 26 (spec 0.7)

- [x] **TAR-042** C-03 confirmable con diferencia de cuadre y registrada; tasa ponderada `00,000000` con saldo 0; tasa EA ≥ 100 o importe que no cabe detiene la corrida con mensaje y sin archivo VA · cubre: R-3.1.4, R-3.2.3, R-3.3.2, ESC-3.1.8, ESC-3.2.6, ESC-3.3.6 · archivos: `reliquidador_icetex/ejecucion.py`, `reliquidador_icetex/e3_salidas/plano_va.py`, `tests/test_e3_m2.py`, `tests/test_controles.py` · prueba: `test_ESC_3_1_8_tasa_100_detiene_y_no_deja_archivo`, `test_ESC_3_2_6_saldos_en_cero_tasa_ponderada_cero`, `test_ESC_3_3_6_C_03_con_diferencia_se_confirma_y_queda_en_el_registro`
- [x] **TAR-043** Aceptar `.xlsb` en insumo y tasas (`e1_carga/libro.py`, `pyxlsb 1.0.10`) y leer la hoja `Datos` o la primera · cubre: R-1.1.7, ESC-1.1.13, ESC-1.1.14 · archivos: `reliquidador_icetex/e1_carga/libro.py`, `reliquidador_icetex/e1_carga/insumo.py`, `reliquidador_icetex/e1_carga/tasas.py`, `requirements.txt`, `tests/archivos/*.xlsb`, `tests/test_e1_m1.py`, `tests/test_integracion.py` · prueba: `test_ESC_1_1_13_xlsb_da_lo_mismo_que_xlsx`, `test_ESC_1_1_14_hoja_datos_o_la_primera`
- [x] **TAR-044** Bloqueo de todo el archivo de tasas si ninguna fila trae valores calculados (ya implementado; ahora con regla) · cubre: R-1.2.8, ESC-1.2.5 · archivos: `reliquidador_icetex/e1_carga/tasas.py` · prueba: `test_ESC_1_2_5_formulas_sin_valor_calculado`

## 9. Cambios por ACLARAR-27 — proceso INACTIVAS (spec 0.8)

- [x] **TAR-045** Agregar el proceso a E1 · Módulo 3: `Periodo.proceso`, `crear_periodo(mes, consecutivo, proceso)` con mensaje "Elija el proceso", fechas `aaaammdd`, nombre `VI…` y carpeta de salida propia en inactivas · cubre: R-1.3.3, R-1.3.4, ESC-1.3.6, ESC-1.3.7 · archivos: `reliquidador_icetex/comun/constantes.py`, `reliquidador_icetex/comun/mensajes.py`, `reliquidador_icetex/e1_carga/periodo.py`, `tests/test_e1_m3.py` · prueba: `test_ESC_1_3_6_inactivas_nombre_y_fechas`, `test_ESC_1_3_7_proceso_sin_elegir`
- [x] **TAR-046** Variante INACTIVAS del archivo plano: detalle sin los 2 ceros iniciales (73 caracteres) y punto decimal en detalle y registro de control; el reporte muestra la línea según el proceso · cubre: R-3.1.6, R-3.2.7, ESC-3.1.9, ESC-3.1.10, ESC-3.2.7, ESC-3.2.8 · archivos: `reliquidador_icetex/e3_salidas/plano_va.py`, `reliquidador_icetex/e3_salidas/reporte.py`, `reliquidador_icetex/e3_salidas/registro.py`, `tests/test_e3_m1.py`, `tests/test_e3_m2.py`, `tests/test_equivalencia.py` · prueba: `test_ESC_3_1_9_inactivas_caso_de_referencia`, `test_ESC_3_2_7_inactivas_archivo_vi`, `test_ESC_3_2_8_mismo_consecutivo_en_otro_proceso_no_pide_reemplazo`, `test_ESC_3_1_10_inactivas_con_las_cuentas_de_la_muestra`
- [x] **TAR-047** Selector de proceso en la pantalla y en la acción `validar`; el motor exige el proceso y lo informa en `estado()` · cubre: R-1.3.4, ESC-1.3.6, ESC-1.3.7 · archivos: `reliquidador_icetex/ejecucion.py`, `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/static/index.html`, `reliquidador_icetex/ui/static/app.js`, `tests/test_controles.py`, `tests/test_e2_m1.py` · prueba: `test_ESC_1_3_7_validar_exige_proceso`, `test_ESC_1_3_6_inactivas_validan_con_su_nombre`, `test_ESC_3_2_7_corrida_completa_de_inactivas_y_abandonadas_en_la_misma_carpeta_de_salida` — manual: recorrido de la pantalla con el selector pendiente en el navegador
- [x] **TAR-048** Aviso por largo de `CONTRATO` (20 en abandonadas, 18 en inactivas): un solo aviso en la revisión del insumo, sin rechazar filas ni cambiar la cuenta del archivo · cubre: R-1.1.8, ESC-1.1.15, ESC-1.1.16, ESC-1.1.17 · archivos: `reliquidador_icetex/comun/constantes.py`, `reliquidador_icetex/comun/mensajes.py`, `reliquidador_icetex/e1_carga/validar.py`, `reliquidador_icetex/ejecucion.py`, `tests/test_e1_m1.py`, `tests/test_controles.py` · prueba: `test_ESC_1_1_15_inactivas_con_contrato_de_20_avisa_que_revise_el_proceso`, `test_ESC_1_1_16_contrato_del_largo_del_proceso_no_avisa`, `test_ESC_1_1_17_algunas_filas_fuera_del_largo_un_solo_aviso_con_la_primera`, `test_aviso_de_contrato_llega_a_la_revision_con_el_proceso_elegido`

## 10. Pantalla: botón Salir e icono de la ventana

- [x] **TAR-049** Botón **Salir** en la cabecera (usa la acción `cerrar` del servidor, pide confirmación, se deshabilita mientras hay trabajo en curso y cierra la ventana) e icono de birrete `icono.png` como favicon para que Edge no muestre el globo en la barra de tareas · cubre: RG-009, RG-010 · archivos: `reliquidador_icetex/ui/servidor.py`, `reliquidador_icetex/ui/static/index.html`, `reliquidador_icetex/ui/static/app.js`, `reliquidador_icetex/ui/static/estilos.css`, `reliquidador_icetex/ui/static/icono.png`, `tests/test_servidor.py` · prueba: `test_icono_de_la_ventana_y_boton_salir_en_la_pagina`, `test_accion_cerrar_pide_apagar` — manual: comprobado en el navegador integrado (el botón apaga el servidor y cierra la pestaña); el icono en la barra de tareas de Edge falta verlo en el equipo del cliente
