---
titulo: Reliquidador de cuentas abandonadas ICETEX
subtitulo: Arquitectura, reglas y mantenimiento
tipo: Documentación técnica
proyecto: Reliquidador de cuentas abandonadas ICETEX
propietario: David Cañon
version: Versión 1.1.0
fecha: Diciembre 2026
clasificacion: Uso interno
---

# Reliquidador de cuentas abandonadas ICETEX

## 1. Resumen

El Reliquidador reemplaza el libro de Excel con la macro `Causacion` ("Reliquidador", grabada el 10/08/2015) que calculaba la remuneración mensual de las cuentas abandonadas trasladadas a ICETEX. Es una herramienta de back-office para analistas de Captaciones (BBVA Colombia): pantalla web local (`http.server` en `127.0.0.1` con token, abierta en Edge modo aplicación) y un motor en Python de la biblioteca estándar más `openpyxl` (y `pyxlsb` solo para `.xlsb`). Lee el Excel de cuentas en streaming (≈425 000 filas), lee las tasas ya calculadas del archivo de tasas, calcula con `Decimal` y el redondeo de Excel, y escribe el archivo VA, el reporte de control y el insumo del mes siguiente.

Se basa en la spec 0.8 (`00_apoyo`, `E1`, `E3`; `E2` en 0.6), el plan 0.1, el TO-BE 0.1 y las tareas 1.0 (más TAR-042 a TAR-049). Desde la 0.8 atiende dos procesos, abandonadas e inactivas, con el mismo cálculo y una salida distinta (RG-012). La regla de oro del proyecto: se migra la lógica de negocio, no se rediseña; una prueba contra las 988 cuentas de la muestra da 0 diferencias frente al libro.

## 2. Arquitectura

![TO-BE](../sdd/03-plan/to-be/diagramas/Reliquidador_ICETEX_TOBE.png)

*Figura 1: TO-BE aprobado. Ninguna etapa queda 100 % automática: E1 termina en C-01, E2 en C-02 y E3 en C-03.*

Flujo en un solo sentido: entrada → validación → cálculo → salidas. `main.py` y `ejecucion.py` solo encadenan etapas; las reglas viven en `e1_carga/`, `e2_calculo/` y `e3_salidas/`, sin `input`, `print` ni `exit`.

| Componente | Responsabilidad | Etapa · Módulo |
|---|---|---|
| `main.py` | Punto de entrada: config → motor → servidor → navegador | — |
| `ui/servidor.py`, `ui/navegador.py`, `ui/static/` | Pantalla local, token por sesión, Host/Origin, subida y descarga; vigilante que no cierra a mitad de un cálculo | E1 · M1/M3, controles C-01 a C-03 |
| `ejecucion.py` (`Motor`) | Hilo de trabajo, estados de la corrida, avance consultable, etapas con hora | E2 · M1 |
| `e1_carga/libro.py` | Abre `.xlsx`/`.xlsm` (openpyxl) y `.xlsb` (pyxlsb) con la misma interfaz | E1 · M1/M2 |
| `e1_carga/insumo.py`, `validar.py` | Lector en streaming del Excel de cuentas; validaciones V-01 a V-10, avisos | E1 · M1 |
| `e1_carga/tasas.py` | Tablas de tasas por llave; vigencias, tramos, bloqueo de tablas | E1 · M2 |
| `e1_carga/periodo.py` | Mes calendario completo y consecutivo | E1 · M3 |
| `e2_calculo/busqueda.py` | Vigencia y tramo por saldo (`bisect`), segmentos de vigencia | E2 · M3 |
| `e2_calculo/calculo.py` | Interés diario, remuneración del periodo, acumulada, tasa e interés EA | E2 · M2/M4 |
| `e3_salidas/plano_va.py` | Línea de detalle (75), registro de control (113), archivo VA | E3 · M1/M2 |
| `e3_salidas/resumen.py`, `reporte.py`, `registro.py`, `siguiente_mes.py` | Totales y cuadre, reporte `.xlsx` (write_only), registro de la corrida, insumo del mes siguiente | E3 · M3 |
| `comun/` | Configuración de rutas, constantes, redondeo de Excel, importes, mensajes, errores | transversal |

## 3. Estructura del proyecto

```
abandonadas_icetex/
├── main.py                      punto de entrada (python -B main.py)
├── Ejecutar_Reliquidador.bat    abre la herramienta
├── Preparar_Entorno.bat         prepara el equipo (una vez) → preparar_entorno.py
├── empaquetar.py                arma el ZIP portable offline
├── plantillas/                  plantilla_cuentas.xlsx (vacía) y plantilla_tasas.xlsx (hojas de tasas); ambas con el formato del libro original; van en el paquete
├── requirements.txt             versiones exactas (openpyxl, et_xmlfile, pyxlsb)
├── config.ini.ejemplo           solo rutas (config.ini no se versiona)
├── LEEME_INSTALACION.txt · PRUEBAS_EN_CLIENTE.txt
├── reliquidador_icetex/
│   ├── ejecucion.py             Motor
│   ├── comun/                   config, constantes, errores, excel_round, dinero, mensajes
│   ├── e1_carga/                libro, insumo, validar, tasas, periodo
│   ├── e2_calculo/              busqueda, calculo
│   ├── e3_salidas/              plano_va, resumen, reporte, registro, siguiente_mes
│   └── ui/                      servidor, navegador, static/ (index.html, app.js, estilos.css, logo)
├── tests/                       pruebas (datos sintéticos hechos a mano en datos.py, archivos/*.xlsb)
├── sdd/                         AS-IS, spec, plan, TO-BE, tareas, verificación
├── docs/                        este documento, el manual, capturas (img/) y PDF (pdf/)
├── macro.txt · muestra_icetex.xlsx   legacy, solo lectura, no se versionan
```

## 4. Reglas implementadas

Cada regla lleva su ID en el docstring del código; la columna *Dónde* sale de buscar ese ID.

| ID | Regla | Dónde |
|---|---|---|
| R-1.1.1 | El insumo debe traer las 25 columnas con los nombres literales de `Datos!A12:Y12`, en ese orden. | `comun/constantes.py`, `e1_carga/insumo.py` |
| R-1.1.2 | Cada fila con datos es una cuenta. | `e1_carga/insumo.py` |
| R-1.1.3 | Validaciones por cuenta (la cuenta que falle una queda `RECHAZADA`; lista aprobada en ACLARAR-19): | `e1_carga/validar.py` |
| R-1.1.4 | Las cuentas son únicas (ACLARAR-20). | `e1_carga/validar.py` |
| R-1.1.5 | Cada rechazo se informa con: fila del insumo, campo, valor, código de validación y qué debe hacer el analista (RG-003, RG-007). | `comun/mensajes.py` |
| R-1.1.6 | `MAE-PRODUCTO` es el primer dígito de la izquierda de `MAE-CUENTA`: `1` cuenta corriente, `2` cuenta de ahorros (ACLARAR-14). | `e1_carga/validar.py` |
| R-1.1.7 | El Excel de cuentas y el archivo de tasas pueden llegar en `.xlsx`, `.xlsm` o `.xlsb`; se leen igual (ACLARAR-24). | `e1_carga/libro.py` |
| R-1.2.1 | Una tabla de tasas es un conjunto de vigencias; cada vigencia es un conjunto de tramos ordenados por `Desde` (saldo) ascendente. | `e1_carga/tasas.py` |
| R-1.2.2 | Una vigencia cuya fecha no es una fecha válida (hoy `1-2` filas 278-281 `1/092022` y `2-5` filas 128-133 `31/06/2026`) deja la tabla de esa llave `INSUMO_BLOQUEADO`: sus cuentas quedan `SIN_TASA` hasta corregir el archivo de tasas | `e1_carga/tasas.py` |
| R-1.2.3 | Vigencias antiguas desordenadas o repetidas y rangos escritos a mano (hoja `1-2`, 2017, H-11) se aceptan con un aviso: la búsqueda de R-2.3.1 toma la vigencia más reciente con fecha menor o igual al día, así que no afectan los per | `e1_carga/tasas.py` |
| R-1.2.4 | Filas de una tabla con `Prod`/`Subp` de otra llave se aplican igual que hoy (el cálculo no mira esas columnas) y se informan como aviso (ACLARAR-17). | `e1_carga/tasas.py` |
| R-1.2.5 | Si la tabla de una llave no tiene vigencia con fecha menor o igual al primer día del periodo, las cuentas de esa llave quedan `SIN_TASA` en E2. | `e2_calculo/busqueda.py` |
| R-1.2.6 | En cada fila de una tabla, `Desde` (saldo), `Tasa EA` y `Tasa NDV` deben ser números ya calculados (en `2-23` no hay `Tasa NDV`, R-2.3.5). | `e1_carga/tasas.py` |
| R-1.2.7 | La solución no pide la DTF diaria (ACLARAR-3): la hoja `DTF` y `Formulas!J:L` no cambian ningún resultado, porque la DTF fija de `2-20` ya está dentro de sus tasas. | `e1_carga/tasas.py` |
| R-1.2.8 | Si ninguna fila de ninguna tabla trae `Tasa EA` ni `Tasa NDV` calculadas (el archivo no se guardó con Excel), se bloquea todo el archivo (ESC-1.2.5). | `e1_carga/tasas.py` |
| R-1.3.1 | La fecha inicial se ingresa una sola vez; los días, la fecha final del registro de control y la tabla de días del cálculo se derivan de ella (M-02). | `e1_carga/periodo.py` |
| R-1.3.2 | El periodo es un mes calendario completo: el analista elige mes y año; `fecha_inicial` es el día 1, `fecha_final` el último día y `dias_periodo` es 28, 29, 30 o 31 (ACLARAR-8). | `e1_carga/periodo.py` |
| R-1.3.3 | El consecutivo es obligatorio, entero entre 1 y 99 999; cada proceso lleva el suyo y lo digita el analista. | `e1_carga/periodo.py` |
| R-1.1.8 | Aviso (no rechazo) si `CONTRATO` no mide 20 (abandonadas) o 18 (inactivas) y solo dígitos; un solo aviso con conteo y primera fila. | `e1_carga/validar.py`, `comun/constantes.py::LARGO_CONTRATO` |
| R-1.3.4 | El proceso (`ABANDONADAS` o `INACTIVAS`) es obligatorio y sin valor por defecto en la pantalla. | `e1_carga/periodo.py`, `ejecucion.py`, `ui/servidor.py` |
| R-2.1.1 | Se calculan todas las cuentas `VALIDA`, cada una de forma independiente: el resultado de una cuenta no depende de otra ni del orden (hoy la tabla diaria se recalcula por cuenta, `macro.txt:21-28`). | `e2_calculo/calculo.py`, `ejecucion.py` |
| R-2.1.2 | No hay fecha de caducidad: se calcula en cualquier fecha. | `ejecucion.py` |
| R-2.1.3 | La corrida informa el avance: etapa, hora de inicio de cada etapa, cuentas procesadas sobre el total y tiempo total (RG-008). | `ejecucion.py` |
| R-2.1.4 | El guardado cada 10 000 filas y la marca en `Formulas!W3:W4` (`macro.txt:31-37`) no se replican: no cambian ningún valor de salida salvo por la colisión de `W3`, que se trata en R-2.3.4 (ACLARAR-2). | `ejecucion.py` |
| R-2.2.1 | Todos los días del periodo causan para toda cuenta `VALIDA` (ACLARAR-12). | `e2_calculo/calculo.py` |
| R-2.2.2 | Ni `Fecha Activación…`, ni `Fecha Traslado`, ni `Fecha Reintegro`, ni las fechas MAE limitan los días (ACLARAR-12). | `e2_calculo/calculo.py` |
| R-2.2.3 | `días` = número de días que causan (`Formulas!AO3 = COUNT(A:A)`). | `e2_calculo/calculo.py` |
| R-2.3.1 | Búsqueda (`Formulas!H2`, `F2`, `K2`): en la tabla de la `llave`, la vigencia es la de mayor fecha `Desde` menor o igual a `dia_k`; dentro de ella, el tramo es el de mayor `Desde` (saldo) menor o igual a `saldo`. | `e2_calculo/busqueda.py`, `e2_calculo/calculo.py` |
| R-2.3.2 | `EA` es la `Tasa EA` del tramo (`Formulas!F2`, columna 4 del rango). | `e2_calculo/busqueda.py` |
| R-2.3.3 | `NDV` es la `Tasa NDV` del tramo (`Formulas!H2`, columna 5 del rango), sin redondear. | `e2_calculo/busqueda.py` |
| R-2.3.4 | Llave `2-20`: se replica lo que hace hoy el libro (ACLARAR-2): como en las demás llaves, se usan `Tasa EA` y `Tasa NDV` de la tabla `2-20`, que ya incluyen la DTF fija `2-20!P1`. | `e2_calculo/busqueda.py` |
| R-2.3.5 | Llave `2-23`. Hoy la búsqueda pide una columna que su tabla no tiene y da `#REF!` (H-05). | `comun/constantes.py`, `e1_carga/tasas.py`, `e2_calculo/busqueda.py` |
| R-2.3.6 | La tasa no depende de `MAE-TARIFA` (ACLARAR-13, H-10). | `e2_calculo/busqueda.py` |
| R-2.4.1 | `interes_dia_k = ROUND(NDV% × saldo, 2)` si el día causa; 0 si no (`Formulas!E2`, `G2 = ROUND(E2%*D2,2)`). | `comun/excel_round.py`, `e2_calculo/calculo.py` |
| R-2.4.2 | `remuneracion_periodo = ROUND(Σ interes_dia_k, 2)` (`AR3`). | `comun/excel_round.py`, `e2_calculo/calculo.py` |
| R-2.4.3 | `remuneracion_acumulada = ROUND(Interes Acumulado + remuneracion_periodo, 2)` (`AM3`); `Interes Acumulado` vacío vale 0. | `e2_calculo/calculo.py` |
| R-2.4.4 | `tasa_ea` = `EA` del último día que causa; 0 si ningún día causa (`AP3`). | `e2_calculo/calculo.py` |
| R-2.4.5 | `saldo_trasladado = ROUND(saldo, 2)` (`AQ3`). | `e2_calculo/calculo.py` |
| R-2.4.6 | `interes_ea = ROUND(saldo_trasladado × tasa_ea%, 2)` (`AS3`). | `e2_calculo/calculo.py` |
| R-3.1.1 | `"0013"` + `MAE-CENTRO-ALTA` con 4 dígitos (ceros a la izquierda) + `"000"` + `MAE-CUENTA` tal cual (`AW3 = "0013"&TEXT(U2,"0000")&"000"&V2`). | `e3_salidas/plano_va.py` |
| R-3.1.2 | `1` si `MAE-PRODUCTO` = 1 (corriente); `3` en otro caso, es decir las de ahorros, producto 2 (`AX3 = IF(W2=1,1,3)`). | `e3_salidas/plano_va.py` |
| R-3.1.3 | Importe: parte entera con 12 dígitos (ceros a la izquierda) + `","` + los 2 centavos (`TEXT(INT(x),"000000000000")&","&TEXT(RIGHT(x*100,2),"00")`, `AY3`–`BA3`). | `comun/dinero.py` |
| R-3.1.4 | Tasa EA: 2 enteros + `","` + 6 decimales (`00,800000` para 0,8), como pide el layout (`Datos!AN`, `Formulas!BB3`; ACLARAR-4). | `comun/dinero.py`, `e3_salidas/plano_va.py` |
| R-3.1.5 | Las líneas van en el orden de las cuentas en el insumo. | `e3_salidas/plano_va.py` |
| R-3.2.1 | El archivo VA es el registro de control seguido de las líneas de detalle. | `e3_salidas/plano_va.py` |
| R-3.2.2 | Las fechas van como día, mes y año de 4 dígitos (`01112026`), según la nota `ddmmaaaa` (`Datos!AN3:AN4`; ACLARAR-4). | `e1_carga/periodo.py` |
| R-3.2.3 | Tasa ponderada = Σ `interes_ea` / Σ `saldo_trasladado` × 100 (`Datos!AB11 = AE11/AC11*100`), con el formato de R-3.1.4. | `e3_salidas/plano_va.py` |
| R-3.2.4 | Totales: 20 enteros + `","` + 2 centavos (`TEXT(SUM(…),"00000000000000000000,00")`), con coma decimal y sin separador de miles en cualquier equipo (ACLARAR-4). | `comun/dinero.py` |
| R-3.2.5 | Los totales se calculan sobre las mismas cuentas que tienen línea de detalle. | `e3_salidas/plano_va.py`, `e3_salidas/resumen.py` |
| R-3.2.6 | El archivo se escribe completo o no se escribe (RG-004). | `e3_salidas/plano_va.py` |
| R-3.1.6 | Inactivas: el detalle no lleva los 2 primeros caracteres (`00`), mide 73 y lleva punto decimal. La cuenta sigue armándose de `MAE-CENTRO-ALTA` y `MAE-CUENTA`. | `e3_salidas/plano_va.py::detalle_de` |
| R-3.2.7 | Variante por proceso: prefijo `VA`/`VI`, coma/punto, fechas `ddmmaaaa`/`aaaammdd`, cuenta de 20/18, detalle de 75/73; el registro de control mide 113 en ambos. | `e1_carga/periodo.py`, `e3_salidas/plano_va.py` |
| R-3.3.1 | El resumen muestra: cuentas leídas, `VALIDA`, `RECHAZADA`, `SIN_TASA` y en el archivo; Σ saldo trasladado, Σ remuneración del periodo, Σ acumulado previo y Σ remuneración acumulada; tasa ponderada; desglose por llave. | `e2_calculo/calculo.py`, `e3_salidas/resumen.py` |
| R-3.3.2 | Control automático (reemplaza `Datos!Y4 = Y5 + AD11`; los valores tecleados `Y1`, `Y2`, `Y5` no se piden, ACLARAR-18): Σ acumulado previo + Σ remuneración del periodo = Σ remuneración acumulada, sobre las cuentas del archivo. | `e3_salidas/resumen.py`, `ejecucion.py` |
| R-3.3.3 | Por mes: el resumen y el reporte muestran la remuneración del mes calculado (`AD`) y la acumulada total (`Y`), en general y por llave (ACLARAR-5). | `e3_salidas/resumen.py` |
| R-3.3.4 | El reporte de control trae por cuenta los campos de entrada que usa el cálculo y las salidas (`Dias`, `Tasa EA`, `Saldo Trasladado`, `Total Intereses`, `Interes EA`, `Interes Acumulado`) y la línea VA; los rechazados con fila, cam | `e3_salidas/reporte.py` |
| R-3.3.5 | El registro de la corrida cumple RG-005. | `e3_salidas/registro.py` |
| R-3.3.6 | La solución entrega el insumo del mes siguiente: todas las filas del insumo con sus 25 columnas, en el mismo orden (ACLARAR-16; reemplaza a `Datos!A:Y` después de la macro). | `e3_salidas/siguiente_mes.py` |
| RG-001 | Mismos insumos → mismos resultados que el libro actual en remuneración del periodo, acumulada, tasa EA, interés EA y archivo VA, salvo lo que el dueño decida distinto en un `[ACLARAR-n]` | `e2_calculo/calculo.py` |
| RG-002 | Todo redondeo es el de Excel: a la cifra indicada, mitad hacia afuera (0,005 → 0,01), sobre el mismo valor intermedio que calcula Excel, en el mismo orden | `comun/excel_round.py` |
| RG-003 | Una cuenta inválida no detiene la corrida: se marca `RECHAZADA` o `SIN_TASA`, se lista con fila, campo, valor, regla y qué hacer, y la corrida sigue | `e1_carga/validar.py` |
| RG-004 | Una falla de sistema (archivo inaccesible, sin espacio, archivo abierto por otro) detiene la corrida con un mensaje en español que dice qué hacer; nunca deja un archivo VA a medias con nombre final | `e3_salidas/plano_va.py`, `ejecucion.py` |
| RG-005 | Cada corrida deja un registro con fecha y hora de inicio y fin, usuario del equipo, periodo, consecutivo, nombre y huella de cada insumo, conteos por estado, totales y salidas generadas. | `e3_salidas/registro.py`, `ejecucion.py` |
| RG-006 | La solución nunca modifica los insumos: el resultado se escribe en salidas nuevas. | `e1_carga/insumo.py`, `ejecucion.py` |
| RG-007 | Mensajes al analista en español, orientados a qué hacer; el detalle técnico va al registro | `comun/mensajes.py` |
| RG-008 | La solución procesa ≈425 000 cuentas en una corrida y muestra señales de vida: etapa en curso, hora de inicio de cada etapa, cuentas procesadas y tiempo total | `ejecucion.py` |
| RG-009 | Los datos no salen del equipo del analista | `ui/servidor.py` |
| RG-010 | Los nombres de campo del banco se usan literalmente (`MAE-PRODUCTO`, `MAE-SALDO-DISPUE`, …) en mensajes, reportes y documentos | `ui/servidor.py` |
| RG-011 | Los valores que definen el cálculo (tasas, vigencias, tramos, bases, constantes del archivo VA) nunca van en la configuración de rutas | `comun/config.py`, `comun/constantes.py` |

## 5. Escenarios y pruebas

Todas las pruebas usan datos sintéticos pequeños hechos a mano, salvo las de equivalencia (`tests/test_equivalencia.py`), que leen la muestra en streaming y solo lectura y se omiten si no está. Las de volumen (≈425 000 cuentas) llevan la marca `lenta`.


| Escenario | Si pasa esto… | Prueba | Tipo |
|---|---|---|---|
| ESC-1.1.1 | Insumo con 25 columnas correctas y 3 cuentas válidas | `tests/test_e1_m1.py::test_ESC_1_1_1_tres_cuentas_validas` | automática |
| ESC-1.1.2 | Falta la columna `MAE-SUBPRODU` | `tests/test_e1_m1.py::test_ESC_1_1_2_falta_columna_subprodu` | automática |
| ESC-1.1.3 | Una cuenta cuyo `MAE-CUENTA` empieza en 3 | `tests/test_e1_m1.py::test_ESC_1_1_3_cuenta_que_empieza_en_3` | automática |
| ESC-1.1.4 | Una cuenta con llave `2-99` | `tests/test_e1_m1.py::test_ESC_1_1_4_llave_sin_tabla` | automática |
| ESC-1.1.5 | `MAE-SALDO-DISPUE` = "abc" | `tests/test_e1_m1.py::test_ESC_1_1_5_saldo_abc` | automática |
| ESC-1.1.6 | `MAE-CUENTA` de 8 dígitos | `tests/test_e1_m1.py::test_ESC_1_1_6_cuenta_de_8_digitos` | automática |
| ESC-1.1.7 | `Interes Acumulado` vacío | `tests/test_e1_m1.py::test_ESC_1_1_7_acumulado_vacio_vale_cero_con_aviso` | automática |
| ESC-1.1.8 | Fila sin `CONTRATO` entre cuentas con datos | `tests/test_e1_m1.py::test_ESC_1_1_8_fila_sin_contrato_no_detiene` | automática |
| ESC-1.1.9 | Misma cuenta dos veces | `tests/test_e1_m1.py::test_ESC_1_1_9_cuenta_repetida_se_calcula_dos_veces` | automática |
| ESC-1.1.10 | Insumo con ≈425 000 cuentas | `tests/test_volumen.py::test_ESC_1_1_10_425000_cuentas` | automática |
| ESC-1.1.11 | El archivo del insumo está abierto por otro programa o no se puede leer | `tests/test_e1_m1.py::test_ESC_1_1_11_archivo_inaccesible` | automática |
| ESC-1.1.12 | `MAE-CUENTA` = 200000001 y la columna `MAE-PRODUCTO` trae 120211 | `tests/test_e1_m1.py::test_ESC_1_1_12_producto_sale_de_la_cuenta` | automática |
| ESC-1.1.13 | El mismo insumo y las mismas tasas guardados como `.xlsb` | `tests/test_e1_m1.py::test_ESC_1_1_13_xlsb_da_lo_mismo_que_xlsx`<br>`tests/test_e1_m1.py::test_ESC_1_1_13_las_fechas_del_xlsb_salen_como_fechas`<br>`tests/test_integracion.py::test_ESC_1_1_13_corrida_completa_con_xlsb` | automática |
| ESC-1.1.14 | Libro con varias hojas: una `Datos` y otra primera; o sin `Datos` | `tests/test_e1_m1.py::test_ESC_1_1_14_hoja_datos_o_la_primera` | automática |
| ESC-1.2.1 | Tablas de las 25 llaves bien formadas | `tests/test_e1_m2.py::test_ESC_1_2_1_tablas_bien_formadas_sin_avisos` | automática |
| ESC-1.2.2 | `2-5` trae una vigencia con fecha `31/06/2026` | `tests/test_e1_m2.py::test_ESC_1_2_2_fecha_invalida_bloquea_la_tabla` | automática |
| ESC-1.2.3 | Una fila de `1-8` con `Tasa NDV` en `#VALOR!` | `tests/test_e1_m2.py::test_ESC_1_2_3_celda_con_error_bloquea_solo_esa_tabla` | automática |
| ESC-1.2.4 | Tabla `2-23` sin columna de tasa diaria | `tests/test_e1_m2.py::test_ESC_1_2_4_tabla_2_23_sin_tasa_diaria` | automática |
| ESC-1.2.5 | El archivo de tasas trae fórmulas sin valor calculado (no se guardó con Excel) | `tests/test_e1_m2.py::test_ESC_1_2_5_formulas_sin_valor_calculado` | automática |
| ESC-1.2.6 | Tabla `1-6` con filas marcadas `1-1` | `tests/test_e1_m2.py::test_ESC_1_2_6_filas_de_otra_llave_se_aplican_con_aviso` | automática |
| ESC-1.3.1 | Mes noviembre 2026, consecutivo 41 | `tests/test_e1_m3.py::test_ESC_1_3_1_noviembre_consecutivo_41` | automática |
| ESC-1.3.2 | Mes diciembre 2026 (31 días) | `tests/test_e1_m3.py::test_ESC_1_3_2_diciembre_31_dias` | automática |
| ESC-1.3.3 | Consecutivo vacío o "4a" | `tests/test_e1_m3.py::test_ESC_1_3_3_consecutivo_invalido` | automática |
| ESC-1.3.4 | Mes sin elegir | `tests/test_e1_m3.py::test_ESC_1_3_4_mes_sin_elegir` | automática |
| ESC-1.3.5 | Mes febrero 2027 | `tests/test_e1_m3.py::test_ESC_1_3_5_febrero_2027_28_dias` | automática |
| ESC-2.1.1 | 3 cuentas válidas, ejecución el 14/12/2026 | `tests/test_e2_m1.py::test_ESC_2_1_1_tres_cuentas_con_avance_hasta_3_de_3` | automática |
| ESC-2.1.2 | Ejecución el 31/12/2026 o después | `tests/test_e2_m1.py::test_ESC_2_1_2_sin_caducidad_despues_del_31_12_2026` | automática |
| ESC-2.1.3 | ≈425 000 cuentas | `tests/test_e2_m1.py::test_ESC_2_1_3_425000_cuentas` | automática |
| ESC-2.1.4 | El mismo insumo se calcula dos veces | `tests/test_e2_m1.py::test_ESC_2_1_4_el_mismo_insumo_da_el_mismo_resultado` | automática |
| ESC-2.1.5 | Falla de sistema a mitad del cálculo (p. ej. sin espacio) | `tests/test_e2_m1.py::test_ESC_2_1_5_falla_de_sistema_no_deja_archivo_va` | automática |
| ESC-2.2.1 | Periodo noviembre 2026 | `tests/test_e2_m2.py::test_ESC_2_2_1_noviembre_30_dias` | automática |
| ESC-2.2.2 | `Fecha Activación…` = 15/11/2026 (texto o fecha) | `tests/test_e2_m2.py::test_ESC_2_2_2_la_fecha_de_activacion_no_corta_dias` | automática |
| ESC-2.2.3 | Periodo diciembre 2026 | `tests/test_e2_m2.py::test_ESC_2_2_3_diciembre_31_dias` | automática |
| ESC-2.3.1 | Llave `2-19`, tramo con `Tasa EA` 0,8 y `Tasa NDV` 0,0022133333333333332; saldo 7 404 | `tests/test_e2_m3.py::test_ESC_2_3_1_tramo_de_referencia` | automática |
| ESC-2.3.2 | Tabla con tramos desde −9 999 999 999 999,99 y desde 500 000; saldo 499 999,99 | `tests/test_e2_m3.py::test_ESC_2_3_2_saldo_justo_debajo_del_borde` | automática |
| ESC-2.3.3 | Mismo caso, saldo 500 000,00 | `tests/test_e2_m3.py::test_ESC_2_3_3_saldo_justo_en_el_borde` | automática |
| ESC-2.3.4 | Tramos `Desde` 50 000 001 tras `Hasta` 50 000 000 (`2-5`); saldo 50 000 000,50 | `tests/test_e2_m3.py::test_ESC_2_3_4_el_hasta_no_se_usa` | automática |
| ESC-2.3.5 | Vigencias 01/10/2026 y 15/11/2026; periodo de noviembre | `tests/test_e2_m3.py::test_ESC_2_3_5_cambio_de_vigencia_a_mitad_del_periodo`<br>`tests/test_e2_m3.py::test_ESC_2_3_5_vigencia_posterior_al_periodo_no_se_usa` | automática |
| ESC-2.3.6 | La primera vigencia de la tabla es posterior al periodo | `tests/test_e2_m3.py::test_ESC_2_3_6_primera_vigencia_posterior_al_periodo` | automática |
| ESC-2.3.7 | Llave `2-20`, tramo con `Tasa EA` 5,67 | `tests/test_e2_m3.py::test_ESC_2_3_7_llave_2_20_usa_su_propia_tabla` | automática |
| ESC-2.3.8 | Cuenta `2-23` | `tests/test_e2_m3.py::test_ESC_2_3_8_la_2_23_no_tiene_tasa_diaria` | automática |
| ESC-2.3.9 | Dos cuentas `2-19` con igual saldo y `MAE-TARIFA` 9000 y 9015 | `tests/test_e2_m3.py::test_ESC_2_3_9_la_tarifa_no_interviene` | automática |
| ESC-2.4.1 | Caso de referencia (`Formulas` fila 2 de la muestra): `2-19`, saldo 7 404, 30 días, `EA` 0 | `tests/test_e2_m4.py::test_ESC_2_4_1_caso_de_referencia`<br>`tests/test_integracion.py::test_ESC_2_4_1_de_punta_a_punta` | automática |
| ESC-2.4.2 | `NDV% × saldo` = 0,125 exacto | `tests/test_e2_m4.py::test_ESC_2_4_2_interes_del_dia_mitad_hacia_afuera`<br>`tests/test_excel_round.py::test_ESC_2_4_2_mitad_hacia_afuera` | automática |
| ESC-2.4.3 | Suma de 30 intereses diarios con resultado binario 4,799999… | `tests/test_e2_m4.py::test_ESC_2_4_3_la_suma_se_redondea_a_centavos`<br>`tests/test_excel_round.py::test_ESC_2_4_3_suma_binaria_da_4_80` | automática |
| ESC-2.4.4 | `MAE-SALDO-DISPUE` = 0 | `tests/test_e2_m4.py::test_ESC_2_4_4_saldo_cero` | automática |
| ESC-2.4.6 | 988 cuentas de la muestra, con acumulado previo = `Y − AD` y producto = primer dígito de ` | `tests/test_equivalencia.py::test_ESC_2_4_6_988_cuentas_muestra` | automática |
| ESC-3.1.1 | Caso de referencia: centro 268, cuenta 200009000, producto 2, saldo 7 404, periodo 4,80, a | `tests/test_e3_m1.py::test_ESC_3_1_1_caso_de_referencia` | automática |
| ESC-3.1.2 | Producto 1 | `tests/test_e3_m1.py::test_ESC_3_1_2_producto_1_es_tipo_1` | automática |
| ESC-3.1.3 | Importe 0,05 | `tests/test_e3_m1.py::test_ESC_3_1_3_importe_0_05` | automática |
| ESC-3.1.4 | Importe 0 | `tests/test_e3_m1.py::test_ESC_3_1_4_importe_cero` | automática |
| ESC-3.1.5 | Centro 9 | `tests/test_e3_m1.py::test_ESC_3_1_5_centro_9` | automática |
| ESC-3.1.6 | Equipo con configuración regional inglesa y otro con española | `tests/test_e3_m1.py::test_ESC_3_1_6_no_depende_de_la_configuracion_regional` | automática |
| ESC-3.1.7 | 988 cuentas de la muestra | `tests/test_equivalencia.py::test_ESC_3_1_7_lineas_contra_la_muestra` | automática |
| ESC-3.1.8 | Una tasa EA de 100 | `tests/test_e3_m1.py::test_ESC_3_1_8_tasa_que_no_cabe_se_rechaza_a_la_vista`<br>`tests/test_e3_m2.py::test_ESC_3_1_8_tasa_100_detiene_y_no_deja_archivo` | automática |
| ESC-3.2.1 | Periodo 01/11–30/11/2026, consecutivo 41, 2 cuentas | `tests/test_e3_m2.py::test_ESC_3_2_1_archivo_con_control_y_dos_lineas` | automática |
| ESC-3.2.2 | Saldos 100 y 300, interés EA 1 y 2 | `tests/test_e3_m2.py::test_ESC_3_2_2_tasa_ponderada` | automática |
| ESC-3.2.3 | Ninguna cuenta `CALCULADA` | `tests/test_e3_m2.py::test_ESC_3_2_3_sin_cuentas_no_hay_archivo` | automática |
| ESC-3.1.9 | Caso de referencia en inactivas | `tests/test_e3_m1.py::test_ESC_3_1_9_inactivas_caso_de_referencia` | automática |
| ESC-3.1.10 | Las 988 cuentas de la muestra como inactivas | `tests/test_equivalencia.py::test_ESC_3_1_10_inactivas_con_las_cuentas_de_la_muestra` | automática (se omite si la muestra está abierta en Excel) |
| ESC-3.2.7 | Archivo `VI0101300040.TXT` de 2 cuentas | `tests/test_e3_m2.py::test_ESC_3_2_7_inactivas_archivo_vi` | automática |
| ESC-3.2.8 | Mismo consecutivo en el otro proceso | `tests/test_e3_m2.py::test_ESC_3_2_8_mismo_consecutivo_en_otro_proceso_no_pide_reemplazo` | automática |
| ESC-1.3.6 · ESC-1.3.7 | Inactivas con su nombre; proceso sin elegir | `tests/test_e1_m3.py`, `tests/test_controles.py` | automática |
| ESC-1.1.15 · 1.1.16 · 1.1.17 | Aviso por largo de `CONTRATO` | `tests/test_e1_m1.py::test_ESC_1_1_15_…`, `…1_1_16_…`, `…1_1_17_…` | automática |
| ESC-3.2.4 | Ya existe un `VA0101300041.TXT` en la carpeta de salida | `tests/test_e3_m2.py::test_ESC_3_2_4_ya_existe_pregunta_y_conserva_el_anterior`<br>`tests/test_e3_m2.py::test_ESC_3_2_4_no_reemplazar_deja_todo_igual` | automática |
| ESC-3.2.5 | Falla de escritura a mitad del archivo | `tests/test_e3_m2.py::test_ESC_3_2_5_falla_a_mitad_no_deja_archivo_final`<br>`tests/test_e3_m2.py::test_ESC_3_2_5_si_ya_habia_archivo_el_anterior_sigue_intacto` | automática |
| ESC-3.2.6 | Todas las cuentas del archivo con saldo 0 | `tests/test_e3_m2.py::test_ESC_3_2_6_saldos_en_cero_tasa_ponderada_cero` | automática |
| ESC-3.3.1 | 3 cuentas de 2 llaves | `tests/test_e3_m3.py::test_ESC_3_3_1_resumen_por_llave_y_cuadre` | automática |
| ESC-3.3.2 | 1 rechazada y 1 sin tasa | `tests/test_e3_m3.py::test_ESC_3_3_2_rechazadas_y_sin_tasa_en_el_reporte` | automática |
| ESC-3.3.3 | Corrida de ≈425 000 cuentas | `tests/test_volumen.py::test_ESC_3_3_3_el_reporte_de_425000_cuentas_cabe_en_un_xlsx` | automática |
| ESC-3.3.4 | Cualquier corrida | `tests/test_e3_m3.py::test_ESC_3_3_4_registro_de_la_corrida` | automática |
| ESC-3.3.5 | Cuenta calculada con previo 63,36 y periodo 4,80; otra `SIN_TASA` con previo 10,00 | `tests/test_e3_m3.py::test_ESC_3_3_5_insumo_del_mes_siguiente` | automática |
| ESC-3.3.6 | El cuadre no cierra (diferencia de 0,01) | `tests/test_controles.py::test_ESC_3_3_6_C_03_con_diferencia_se_confirma_y_queda_en_el_registro` | automática |

### Casos manuales

Se comprueban a mano en el equipo del cliente; los pasos están en `PRUEBAS_EN_CLIENTE.txt`.

| ID | Caso (manual) | Pasos | Resultado esperado |
|---|---|---|---|
| TAR-032 (RG-007, RG-009) | Pantalla en Edge — manual | `Ejecutar_Reliquidador.bat`; elegir mes, año y consecutivo; cargar los dos archivos; Validar; marcar la revisión; Calcular; decidir las cuentas sin tasa si aparecen; confirmar los totales | La pantalla guía los 4 pasos en español, sin recursos externos; las descargas solo aparecen tras confirmar los totales. En desarrollo se comprobó en el navegador integrado y con capturas en Edge |
| TAR-038 — manual | Preparación del equipo | `Preparar_Entorno.bat` en un equipo sin nada instalado | Termina con "Equipo listo", sin administrador ni internet |
| TAR-040 — manual | Pruebas en el equipo del cliente | `PRUEBAS_EN_CLIENTE.txt` | Cada punto en OK o con observación |
| ESC-1.1.10, ESC-2.1.3, ESC-3.3.3 (tiempos y memoria) — manual | Volumen real | Corrida con ≈425 000 cuentas en el equipo del cliente | Tiempos, memoria y tamaño de salidas anotados; Sentinel no bloquea |

### Cómo correr las pruebas

```
python -m pytest                      # todo, incluida la equivalencia y las pruebas lentas (≈5 min)
python -m pytest -m "not lenta"       # sin las de 425 000 cuentas
python -m pyflakes reliquidador_icetex main.py tests
```

Resultado de la última verificación (2026-12-15): 149 pruebas en verde, `pyflakes` limpio, trazabilidad sin huecos.

## 6. Configuración

| Parámetro | Dónde | Valor por defecto | Para qué |
|---|---|---|---|
| `carpeta_local` | `config.ini` › `[rutas]` (opcional) | `C:\Reliquidador_ICETEX` | Carpeta de trabajo con `entrada\`, `salida\` y `logs\`. Si no se puede escribir, usa `%LOCALAPPDATA%\Reliquidador_ICETEX` con un aviso |
| Librerías | `%LOCALAPPDATA%\Reliquidador_ICETEX\libs` | las instala `Preparar_Entorno.bat` desde `libs\` | `main.py` las agrega al `sys.path` |

La configuración solo lleva rutas (RG-011). Las tasas, vigencias, tramos, bases y las constantes del archivo VA (`01`, `013`, `0013`, `VA`) están en el código o llegan en el archivo de tasas que carga el analista. Un `config.ini` ausente, parcial o dañado se reemplaza por los valores por defecto con un aviso; nunca cae.

## 7. Manejo de errores

| Situación | Tipo | Qué hace la herramienta | Log |
|---|---|---|---|
| Cuenta con un dato inválido (V-01 a V-10) | Negocio | `RECHAZADA`: se lista con fila, campo, valor y qué hacer; la corrida sigue | reporte `Rechazadas`; conteos en `logs\corrida_*.json` |
| Llave sin vigencia o tramo; tabla `2-23`; tabla bloqueada | Negocio | `SIN_TASA`: se lista con el motivo; C-02 decide | reporte `SinTasa` |
| Falta una columna, archivo sin valores calculados, mes o consecutivo inválido | Negocio (insumo) | `INSUMO_BLOQUEADO` con mensaje en español | estado de la corrida |
| Tabla de tasas con fecha o celda inválida | Negocio (tabla) | Bloquea solo esa tabla; sus cuentas quedan `SIN_TASA` | reporte `Avisos` |
| Tasa o importe que no cabe en el archivo VA | Negocio | `CORRIDA_FALLIDA` con mensaje; no se escribe el archivo VA | estado de la corrida |
| Archivo abierto por otro programa, sin espacio, carpeta sin permisos | Sistema | `CORRIDA_FALLIDA` con mensaje; el archivo VA se escribe con nombre temporal y se renombra al final (RG-004); el servidor sigue vivo | estado de la corrida |
| Excepción no prevista | Sistema (inesperado) | `CORRIDA_FALLIDA` con mensaje genérico | traza en `logs\error_*.log` |

El registro de cada corrida (`logs\corrida_AAAAMMDD_HHMMSS_nnnnn.json`) lleva inicio y fin, usuario, periodo, consecutivo, insumos con huella SHA-256, conteos, totales, decisiones C-01/C-02/C-03 y salidas. No incluye registros de cuentas.

## 8. Decisiones con el dueño del proceso

| Fecha | Decisión | Quién |
|---|---|---|
| 2026-12-11 | Regla de oro: se migra la lógica de negocio, no se rediseña; anomalías como `[ACLARAR-n]` | David (encargo) |
| 2026-12-14 | AS-IS aprobado. Volumen real ≈425 000 cuentas; la muestra es enmascarada o ficticia; en producción las cuentas vienen solo con dígitos (sin `*`) | David |
| 2026-12-11 | Arquitectura y estilo de referencia: Prevalidador OPS (interfaz web local, entrega offline) salvo decisión distinta en Planear | David (encargo) |
| 2026-12-14 | ACLARAR-1: se quita la caducidad del 31/12/2026 | David |
| 2026-12-14 | ACLARAR-2: `2-20` se replica como hoy (DTF fija `2-20!P1`); la rama de DTF diaria no se implementa | David |
| 2026-12-14 | ACLARAR-4: el archivo VA sigue el layout (tasa `00,800000`, fechas `ddmmaaaa`, totales 20+3), sin depender de la configuración regional | David |
| 2026-12-14 | ACLARAR-6: las tasas vienen en un `.xlsx` que carga el analista, con el formato de las hojas actuales | David |
| 2026-12-14 | ACLARAR-8: el periodo es el mes calendario completo (28 a 31 días) | David |
| 2026-12-14 | ACLARAR-12: todos los días causan; ninguna fecha (activación, traslado, reintegro) corta | David |
| 2026-12-14 | ACLARAR-10: una vigencia con fecha inválida bloquea la tabla de esa llave | David |
| 2026-12-14 | ACLARAR-9: las cuentas `2-23` quedan `SIN_TASA` | David |
| 2026-12-14 | ACLARAR-14: `MAE-PRODUCTO` es el primer dígito de `MAE-CUENTA` (1 corriente, 2 ahorros); en el TXT las de ahorros salen como `3`. La equivalencia se reconstruye desde la muestra (previo = `Y − AD`) | David |
| 2026-12-14 | ACLARAR-15: el insumo es un Excel que el analista arma a mano; el TXT sale de pegar en el Bloc de notas (CRLF, ANSI) | David |
| 2026-12-14 | ACLARAR-16: el acumulado previo es el resultado del mes anterior | David |
| 2026-12-14 | Corrección de lectura en AS-IS y spec: el registro de control mide 113 caracteres y no lleva `VA` (`Datos!AF12`) | Claude |
| 2026-12-14 | ACLARAR-19: validaciones V-01 a V-10; una fila sin `CONTRATO` se rechaza y no detiene el recorrido | David |
| 2026-12-14 | ACLARAR-20: las cuentas son siempre únicas; si llega una repetida se avisa y se calcula como hoy | David (únicas) · Claude (el aviso, a confirmar al aprobar la spec) |
| 2026-12-14 | ACLARAR-5: por mes se muestra la remuneración del mes calculado y la acumulada total | David |
| 2026-12-14 | ACLARAR-3, 11, 13, 17, 18: como hoy (sin DTF diaria; `1-2` antigua con aviso; sin tarifa; filas de otra llave se aplican; ponderada sobre todas las cuentas y cuadre automático) | David |
| 2026-12-14 | ACLARAR-7: documentación técnica en español | David |
| 2026-12-14 | Corrección: `Tasa EA` y `Tasa NDV` se leen del archivo de tasas como las calculó Excel; no se recalculan (la capitalización varía por fila, H-16) | Claude, a confirmar al aprobar la spec |
| 2026-12-15 | Spec aprobada (`00_apoyo`, `E1`, `E2`, `E3`, versión 0.6), incluidas las decisiones de Claude: tasas leídas del archivo, aviso por cuenta repetida, producto desde `MAE-CUENTA`, insumo del mes siguiente. Se pasa a Planear | David |
| 2026-12-15 | Plan, TO-BE y boceto de pantalla aprobados. Pila: Python + `openpyxl`/`pyxlsb` (sin pandas), pantalla web local como OPS. Se pasa a Tareas | David |
| 2026-12-15 | Tareas aprobadas (41 tareas, versión 1.0). Se pasa a Implementar | David |
| 2026-12-15 | ACLARAR-21: si el cuadre no cierra se puede confirmar C-03; la diferencia queda en el registro | David |
| 2026-12-15 | ACLARAR-22: con Σ saldo 0 la tasa ponderada es `00,000000` | David |
| 2026-12-15 | ACLARAR-23: una tasa EA ≥ 100 detiene la corrida con mensaje (llave y qué corregir); no queda archivo VA | David |
| 2026-12-15 | ACLARAR-24: el insumo y las tasas también pueden llegar en `.xlsb` (se agrega `pyxlsb 1.0.10`, "requiere solicitud a TI" si el equipo no la tiene) | David |
| 2026-12-15 | ACLARAR-25: las cuentas se leen de la hoja `Datos`, o de la primera si no existe | David |
| 2026-12-15 | ACLARAR-26: si ninguna fila de las tasas trae valores calculados se bloquea todo el archivo; si faltan en una tabla, solo esa | David |
| 2026-12-15 | ACLARAR-27: proceso INACTIVAS con el mismo insumo y cálculo; nombre `VI`, punto decimal, fechas `aaaammdd`, detalle sin los 2 ceros iniciales; consecutivo propio por proceso, digitado por el analista; la cuenta se arma de `MAE-CENTRO-ALTA` y `MAE-CUENTA` y la coincidencia con `CONTRATO` la garantiza el analista | David |
| 2026-12-15 | ACLARAR-28: aviso (no bloqueo) si `CONTRATO` no mide 20 en abandonadas o 18 en inactivas, para notar un proceso equivocado | David |
| 2026-12-15 | ACLARAR-27 (a confirmar): proceso obligatorio sin valor por defecto; carpeta de salida de inactivas con sufijo `_inactivas` para que no choque con abandonadas | Claude |
| 2026-12-15 | Spec aprobada con ACLARAR-21 a 26 (`00_apoyo`, `E1`, `E3` versión 0.7; `E2` sin cambios en 0.6) | David |

## 9. Reemplazo del proceso anterior

| Legacy (libro Excel + macro `Causacion`) | Componente nuevo |
|---|---|
| Hoja `Datos` (insumo pegado a mano, `A12:Y12`) | Excel de cuentas cargado en la pantalla; `e1_carga/insumo.py`, `validar.py` |
| 26 hojas de tasas `<prod>-<subp>` y hoja `DTF` | Archivo de tasas cargado por el analista; `e1_carga/tasas.py`. La DTF diaria ya no se pide (ACLARAR-3) |
| `Formulas!C2`, `Datos!AJ4:AJ6` (periodo y consecutivo tecleados por separado) | `e1_carga/periodo.py`: un solo dato (mes) y el consecutivo |
| Macro `Causacion` (copia fila a fila, ≈77 h) | `ejecucion.py` + `e2_calculo/`: en memoria, por segmentos de vigencia |
| `Formulas!A:AU` (días, búsqueda de tasa, interés, acumulado) | `e2_calculo/calculo.py`, `busqueda.py` |
| `Datos!AF12:AF<n>` pegado en el Bloc de notas | `e3_salidas/plano_va.py` (ASCII, CRLF, nombre `VA0101300nnn.TXT`) |
| Controles tecleados `Datos!Y1`, `Y2`, `Y5` | Cuadre automático y C-03 (`resumen.py`) |
| Libro del mes siguiente (`Datos` pisado por la macro) | `siguiente_mes.py`: salida nueva, sin sobrescribir insumos (RG-006) |

Discrepancias del legacy resueltas con el dueño (detalle en `sdd/01-as-is/AS-IS.md` y en la tabla de decisiones):

| Hallazgo | Qué hacía el libro | Qué hace la herramienta |
|---|---|---|
| H-01 caducidad 31/12/2026 | Detenía el cálculo | Eliminada (ACLARAR-1) |
| H-03 colisión de `W3` | `2-20` usaba la DTF fija de 2019; `MAE-PRODUCTO` se perdía | `2-20` usa su propia tabla; producto = primer dígito de `MAE-CUENTA` (ACLARAR-2, 14) |
| H-04 formato defectuoso del TXT | Tasa `00,00,001` y fechas `0111yyyy` | Formato del layout: `00,800000` y `ddmmaaaa` (ACLARAR-4) |
| H-05 `2-23` | `#REF!` para toda cuenta | `SIN_TASA` con motivo (ACLARAR-9) |
| H-06 fechas inválidas en `1-2` y `2-5` | Excel ignoraba esas filas | Bloquean la tabla hasta corregir (ACLARAR-10) |
| H-07 periodo de 30 días fijos | Mes de 31 días dejaba un día sin causar | Mes calendario completo (ACLARAR-8) |
| H-12 reproceso | Sumaba el acumulado dos veces | Insumos intactos; mismo insumo, mismo resultado (RG-006) |
| H-13 fin en la primera fila sin `CONTRATO` | No calculaba las siguientes | Se rechaza esa fila y se sigue (ACLARAR-19) |

## 10. Mantenimiento

- **Cambia una regla de negocio:** primero la spec (`sdd/02-spec/`), luego el código y la prueba con el ID del escenario. Nunca al revés.
- **Cambia el layout del Excel de cuentas:** `COLUMNAS_INSUMO` en `comun/constantes.py` (nombres literales de `Datos!A12:Y12`) y la spec E1.
- **Cambia el layout del archivo VA:** `plano_va.py` y la spec E3; las pruebas `test_e3_m1.py` y `test_equivalencia.py` lo comprueban.
- **Nueva vigencia o tasa:** la agrega el analista en el archivo de tasas; no requiere código.
- **Dependencias:** versiones exactas en `requirements.txt`; no se agregan sin autorización. Cualquier librería nueva queda inventariada por Qualys y "requiere solicitud a TI".
- **Regenerar el paquete:** `python -m pip download -r requirements.txt -d <carpeta> --only-binary=:all: --no-deps` y luego `python empaquetar.py <carpeta>`. Corre las pruebas (sin las lentas) y arma `dist/Reliquidador_ICETEX_v<versión>.zip`.
- **Plantillas:** ninguna se genera con código: se extrajeron una vez (2026-12-15) de `muestra_icetex.xlsx` y desde entonces son archivos que se mantienen a mano. `plantilla_cuentas.xlsx` es la hoja `Datos` con el encabezado `A12:Y12` en la fila 1 (mismos estilos: fondos azul claro, amarillo y verde) y el formato de la fila 13 repetido en 1 000 filas, sin cuentas. `plantilla_tasas.xlsx` se obtuvo copiando a nivel de XML solo las 25 hojas `prod-subprod` (6 458 fórmulas idénticas, valores calculados y formato intactos), sin `Formulas`, `Datos`, `DTF`, vínculo externo ni cadena de cálculo; de las cadenas compartidas solo quedan las de esas hojas, así que no viaja ninguna cuenta. En `2-5` se recortaron las filas en blanco con formato (traía 1 048 576; quedan hasta 200 después de la última con valor). Desde entonces el analista la mantiene directamente. El AS-IS habla de 26 hojas: son 25 de tasas más `DTF`. La pantalla las sirve en `GET /api/plantilla/cuentas|tasas` (nombre fijo, con token). `tests/test_plantillas.py` las pasa por los lectores reales.
- **Tasas con fechas inválidas:** `1-2` (filas 278-281, `1/092022`) y `2-5` (filas 128-133, `31/06/2026`) vienen así del libro original; `leer_tasas` las bloquea (ACLARAR-10) hasta que se corrijan.
- **Regenerar documentación:** `python -X utf8 -B docs/generar_imagenes.py` (capturas, usa Edge con playwright; no va al paquete) y `manual.py` de la skill `documentar` para los PDF.

## 11. Puntos abiertos y riesgos

| # | Punto | Impacto | Responsable |
|---|---|---|---|
| B-2 | Mediciones en el equipo del cliente: EDR (Sentinel), Edge, tiempos y memoria de 425 000 cuentas, tamaño del insumo del mes siguiente, preparación en un equipo limpio | No se declara verificado hasta medirlo (`PRUEBAS_EN_CLIENTE.txt`) | David Cañon |
| R-1 | `pyxlsb` no está en el equipo del cliente | Sin ella solo se aceptan `.xlsx`; "requiere solicitud a TI" | David Cañon / TI |
| R-2 | La muestra solo cubre cuentas de ahorros y 11 de 25 llaves | La equivalencia no prueba corrientes ni `2-5`, `2-7`, `2-20` | David Cañon (pedir otra muestra) |
| R-3 | Lectura de ≈425 000 filas con `openpyxl` más lenta de lo tolerable | Se reemplaza por un lector propio con `zipfile` + `iterparse` (ya probado en el AS-IS) | Mantenedor |
| R-4 | El EDR frena la escritura masiva | Archivos finales en `carpeta_local`; solicitud formal de exclusión solo como opción a TI | David Cañon / TI |
| R-5 | Un archivo de tasas no guardado con Excel | La herramienta bloquea con mensaje (ESC-1.2.5) | Analista |
| R-6 | El dato `Tasa EA`/`Tasa NDV` se lee tal cual del archivo (no se recalcula) | Un error en el archivo de tasas pasa al resultado | Analista |

## 12. Glosario

| Término | Significado |
|---|---|
| Cuenta | Una fila del insumo: una cuenta inactiva trasladada a ICETEX |
| Llave | `MAE-PRODUCTO` y `MAE-SUBPRODU` unidos con guion (por ejemplo `2-19`); identifica la tabla de tasas |
| Periodo | Mes calendario completo que se reliquida |
| Vigencia | Bloque de una tabla de tasas que aplica desde una fecha |
| Tramo | Fila de una vigencia que aplica desde un saldo |
| Tasa EA / Tasa NDV | Tasa efectiva anual del tramo / tasa nominal diaria vencida (genera el interés diario) |
| Interés del día | `ROUND(Tasa NDV % × saldo, 2)` |
| Remuneración del periodo | Suma de los intereses del día |
| Remuneración acumulada | Acumulado previo + remuneración del periodo |
| Archivo VA | Archivo plano de ancho fijo `VA0101300nnn.TXT` |
| Registro de control | Primera línea del archivo VA (113 caracteres) |
| Consecutivo | Secuencia de valoración, 5 dígitos en el nombre del archivo |
| Corrida | Una ejecución completa: carga, validación, cálculo y salidas |
| C-01 / C-02 / C-03 | Controles humanos: confirmar el insumo / revisar cuentas sin tasa / confirmar totales |
| `RECHAZADA` / `SIN_TASA` / `CALCULADA` | Estados de una cuenta |
| `INSUMO_BLOQUEADO` / `CORRIDA_FALLIDA` / `CORRIDA_TERMINADA` | Estados de la corrida |
