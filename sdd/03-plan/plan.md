---
fase: plan
estado: aprobado          # David, 2026-12-15
version: 0.1
spec_version: 00_apoyo 0.6 · E1 0.6 · E2 0.6 · E3 0.6 (aprobadas por David, 2026-12-15)
---

# Plan — Reliquidador de cuentas abandonadas ICETEX

## 1. Resumen

Se reemplaza el libro Excel con la macro `Causacion` por una **pantalla web local**
(`http.server` en `127.0.0.1`, token por sesión, Edge modo app), con la misma arquitectura y
estilo del Prevalidador OPS. Detrás hay un motor Python de la biblioteca estándar más
`openpyxl` (y `pyxlsb` si el insumo llega en `.xlsb`): lee el Excel de cuentas en streaming,
lee las tasas ya calculadas del archivo de tasas, calcula cada cuenta con `Decimal` y el
redondeo de Excel, y escribe el archivo VA, el reporte de control y el insumo del mes
siguiente. El cálculo corre en un hilo con avance consultable. Sin dependencias nuevas frente
a OPS (y **sin pandas ni numpy**). Entrega: ZIP portable offline con wheels, igual que OPS.

## 2. Arquitectura

```
 Edge (modo app) ⇄ servidor local 127.0.0.1:<puerto>?t=<token>     ui/servidor.py + static/
   mes · consecutivo     │ POST /api/subir (cuerpo crudo, copia local + SHA-256)
   2 archivos · botones  │ POST /api/accion · GET /api/estado · GET /api/descarga/<salida>
                         ▼
                   ejecucion.py  (Motor: hilo de trabajo, estado, avance; sin lógica de negocio)
   ┌────────────┬──────────┴──────────┬───────────────────┬────────────────┐
   ▼            ▼                     ▼                   ▼                ▼
 e1_carga/    e1_carga/            e2_calculo/         e3_salidas/      e3_salidas/
 insumo.py    tasas.py             busqueda.py         plano_va.py      resumen.py
 (Excel de    (archivo de tasas,   calculo.py          (líneas, registro reporte.py
  cuentas,     vigencias, tramos,  (días, interés,      de control,      siguiente_mes.py
  validar.py)  tablas bloqueadas)  acumulado)           archivo)        registro.py (RG-005)
 periodo.py
   └──────────────── comun/ (config, constantes, excel_round, mensajes) ────────────────┘

 Equipo del analista: C:\Reliquidador_ICETEX\  entrada\ · salida\<AAAA-MM>_<consec>\ · logs\
```

Flujo en un solo sentido: entrada → validación → cálculo → salidas. `ejecucion.py` y el
servidor solo encadenan. Cada regla lleva su ID de spec y su celda o línea legacy en el
docstring. La lógica no usa `input`, `print` ni `exit`.

## 3. Componentes por módulo

Raíz del proyecto; paquete propio `reliquidador_icetex/`.

| Etapa · Módulo | Componente | Perfil | Quién lo ejecuta |
|---|---|---|---|
| E1 · M1 Insumo de cuentas | `ui/static/` (elegir o arrastrar), `ui/servidor.py` (`/api/subir`), `e1_carga/insumo.py` (lee el Excel por streaming, ubica la fila de encabezados por `Fecha Traslado`, R-1.1.1, R-1.1.2), `e1_carga/validar.py` (V-01 … V-10, R-1.1.3 a R-1.1.6) | `perfil-python-batch` (adaptado: navegador en vez de `tkinter`) | Analista carga; motor lee y valida |
| E1 · M2 Tablas de tasas | `e1_carga/tasas.py` (hojas `<prod>-<subp>`, valores calculados de `Tasa EA` y `Tasa NDV`, bloqueo de tablas, R-1.2.1 … R-1.2.7) | `perfil-python-batch` | Analista carga; motor lee |
| E1 · M3 Periodo y consecutivo | `e1_carga/periodo.py` (mes calendario, R-1.3.1 … R-1.3.3), campos de la pantalla; **C-01** en la pantalla | `perfil-python-batch` | Analista elige; motor deriva |
| E2 · M1 Ejecución de la corrida | `ejecucion.py` (hilo, avance, etapas con hora, R-2.1.1 … R-2.1.4) | `perfil-python-batch` | Motor |
| E2 · M2 Días que causan | `e2_calculo/calculo.py::dias_periodo` (R-2.2.1, R-2.2.2) | `perfil-python-batch` | Motor |
| E2 · M3 Tasa del día | `e2_calculo/busqueda.py` (vigencia y tramo, R-2.3.1 … R-2.3.6) | `perfil-python-batch` | Motor |
| E2 · M4 Interés y acumulado | `e2_calculo/calculo.py` (R-2.4.1 … R-2.4.6), `comun/excel_round.py`; **C-02** en la pantalla | `perfil-python-batch` | Motor; analista revisa sin tasa |
| E3 · M1 Líneas de detalle | `e3_salidas/plano_va.py::linea_detalle` (R-3.1.1 … R-3.1.5) | `perfil-python-batch` | Motor |
| E3 · M2 Registro de control y archivo VA | `e3_salidas/plano_va.py::escribir` (R-3.2.1 … R-3.2.6) | `perfil-python-batch` | Motor |
| E3 · M3 Resumen, reporte y registro | `e3_salidas/resumen.py`, `reporte.py` (`openpyxl` write_only), `siguiente_mes.py` (R-3.3.6), `registro.py` (RG-005); **C-03** en la pantalla | `perfil-excel-reporting`, `perfil-python-batch` | Motor; analista confirma totales |

## 4. Datos

| Estructura | Campos clave | Origen | Formato |
|---|---|---|---|
| `Cuenta` (una por fila válida) | fila, `MAE-CENTRO-ALTA`, `MAE-CUENTA`, producto (R-1.1.6), `MAE-SUBPRODU`, saldo, acumulado previo | E1 · M1 | tupla con `Decimal`; las 25 columnas **no** se conservan en memoria |
| `Rechazo` / `Aviso` | fila, campo, valor, código (V-nn), qué hacer | E1 | lista de tuplas; listas completas al reporte, las primeras 200 a la pantalla |
| `TablaTasas` por llave | vigencias ordenadas → tramos (`saldo_desde`, `ea`, `ndv`) | E1 · M2 | listas ordenadas + `bisect` |
| `Periodo` | `fecha_inicial`, `fecha_final`, `dias`, `consecutivo` | E1 · M3 | dataclass |
| `Resultado` por cuenta | días, `tasa_ea`, saldo, periodo, acumulada, interés EA, línea VA | E2 | **enteros en centavos**; el `Decimal` solo dentro de la fórmula |
| Estado de la corrida | etapa, hora de inicio de cada etapa, avance, estado (`INSUMO_LISTO` …) | `ejecucion.py` | dataclass + `/api/estado` |

Insumo del mes siguiente (R-3.3.6): se hace una **segunda pasada** de lectura del Excel de
cuentas y se escribe fila a fila con `Interes Acumulado` y `MAE-PRODUCTO` actualizados, en vez
de guardar 425 000 × 25 celdas en memoria.

## 5. Configuración

- `config.ini` (no versionado) y `config.ini.ejemplo` (versionado): solo rutas — `carpeta_local`
  (por defecto `C:\Reliquidador_ICETEX`; si no se puede escribir, `%LOCALAPPDATA%\Reliquidador_ICETEX`
  con aviso). Ausente, parcial o dañado → valores por defecto y aviso; nunca caída.
- Tasas, vigencias, bases, formatos del archivo VA y constantes (`01`, `013`, `0013`, `VA`) van en
  el código (RG-011); las tasas llegan en el archivo de tasas que carga el analista.

## 6. Errores

| Tipo | Ejemplo | Tratamiento |
|---|---|---|
| Negocio (cuenta) | `MAE-CUENTA` de 8 dígitos (ESC-1.1.6), llave sin tabla (ESC-1.1.4) | `RECHAZADA`/`SIN_TASA`; se lista con fila, campo, valor, regla y qué hacer; la corrida sigue (RG-003) |
| Negocio (insumo) | falta una columna (ESC-1.1.2), tabla con fecha inválida (ESC-1.2.2), fórmulas sin valor calculado (ESC-1.2.5) | `INSUMO_BLOQUEADO` para el insumo o la tabla afectada; mensaje en español |
| Sistema | Excel abierto por otro programa, sin espacio, carpeta sin permisos (ESC-1.1.11, ESC-2.1.5, ESC-3.2.5) | se detiene con mensaje y qué hacer; el archivo VA se escribe con nombre temporal y se renombra al final (RG-004); el servidor sigue vivo |
| Sistema (inesperado) | excepción no prevista en el hilo | `CORRIDA_FALLIDA`, mensaje genérico en español, traza en `logs\` |

## 7. Controles humanos

| Control | Cómo se implementa | Evidencia |
|---|---|---|
| C-01 Confirmación del insumo | Panel "Revisión del insumo" tras validar: conteos, lista de rechazos y avisos, periodo; casilla de confirmación y botón "Calcular" (deshabilitado con `INSUMO_BLOQUEADO`) | registro de corrida: usuario, hora, válidas, rechazadas, avisos |
| C-02 Revisión de cuentas sin tasa | Tras el cálculo, si hay `SIN_TASA`: tabla por llave con motivo y dos botones, "Continuar sin estas cuentas" o "Corregir tasas y recalcular". Sin `SIN_TASA`, el paso se omite y se anota | registro: decisión, usuario, hora, cuentas fuera |
| C-03 Revisión de totales | Resumen con cuadre R-3.3.2; casilla "Confirmo los totales" que habilita las descargas | registro: usuario, hora, totales confirmados |

## 8. Entrega

Paquete portable offline, igual que OPS (`perfil-packaging-offline`): ZIP con `libs\` (wheels
`openpyxl 3.1.5`, `et_xmlfile 2.0.0`, `pyxlsb 1.0.10`), `Preparar_Entorno.bat` (una vez por
equipo, sin administrador ni internet), `Ejecutar_Reliquidador.bat`, `empaquetar.py`,
`LEEME_INSTALACION.txt`, `PRUEBAS_EN_CLIENTE.txt`, `config.ini.ejemplo`, `docs\`. Python 3.13 o
3.15 de 64 bits, como OPS. **Sin `pandas` ni `numpy`:** menos binarios nativos que EDR y Qualys
inventarían. `pyxlsb` solo si el insumo puede llegar en `.xlsb`; ya lo usa OPS, pero en un equipo
sin OPS "requiere solicitud a TI".

### 8.1 Requisitos del equipo destino

Edge, Python 3.13 o 3.15 de 64 bits, escritura en `carpeta_local`, ≈2 GB libres de RAM y ≈2 GB
de disco por corrida (insumo + insumo del mes siguiente). Tiempos: por medir en el cliente.

## 9. Decisiones

| Decisión | Alternativas descartadas | Por qué |
|---|---|---|
| Interfaz web local como OPS | `tkinter`; seguir con Excel | Instrucción del encargo y del dueño; un solo estilo en todas las herramientas |
| Sin `pandas`: `openpyxl` en modo `read_only` y `write_only` | `pandas` + `numpy` | Se procesa por streaming; no hace falta una tabla en memoria. Menos binarios nativos (Sentinel, Qualys) |
| Dinero en `Decimal`, resultados guardados en centavos enteros | `float`; `Decimal` en todo | Equivalencia exacta con Excel (RG-002) y memoria acotada con 425 000 cuentas |
| Redondeo `excel_round`: `Decimal` con 15 cifras significativas y `ROUND_HALF_UP` | `round()` de Python | Es lo que hace Excel; las 988 cuentas de la muestra dieron 0 diferencias en una prueba previa |
| Interés por **segmentos de vigencia**: `ROUND(NDV% × saldo, 2) × días del segmento` | Bucle día por día | Equivale al día por día, porque el interés diario es igual dentro de una vigencia y un tramo; una prueba compara ambos caminos. Evita 425 000 × 30 cálculos |
| Tasas leídas del archivo con `data_only` | Recalcular `Tasa EA` y `Tasa NDV` | La capitalización cambia por fila (H-16); es lo que lee hoy el `VLOOKUP`. El archivo debe estar guardado con Excel |
| Dos pasadas sobre el Excel de cuentas | Guardar las 25 columnas en memoria | ≈10 millones de celdas no caben con holgura en un equipo corporativo |
| Archivo VA en ASCII con CRLF y renombre al final | `cp1252`, escribir con el nombre final | Un carácter fuera de ASCII debe fallar a la vista; y el archivo no se entrega a medias (RG-004) |
| Copia local del insumo con SHA-256 al subirlo | Leer la ruta original | Huella para el registro (RG-005); el navegador no entrega rutas |
| Proceso INACTIVAS como variante del texto final del archivo (se arma como abandonadas y se quitan los 2 ceros y se cambia la coma por punto), no como segunda ruta de cálculo | Duplicar el módulo de salidas | RG-012: el cálculo es el mismo; así abandonadas no cambia y inactivas queda demostrado con la misma muestra (ACLARAR-27) |
| Carpeta de salida de inactivas con sufijo `_inactivas` | Un solo nombre para los dos procesos | Los consecutivos son independientes y pueden coincidir en el mismo mes |
| Prueba de equivalencia con la muestra como archivo de tasas | Copiar tasas a las pruebas | La muestra ya trae las 25 hojas con el formato esperado; no se copian datos ni se versiona el xlsx |

## 10. PRE-TO-BE

No aplica: no se hizo PRE-TO-BE.

## 11. Riesgos

| Riesgo | Mitigación |
|---|---|
| Lectura de ≈425 000 filas con `openpyxl` más lenta de lo aceptable | Medir en el cliente (`PRUEBAS_EN_CLIENTE.txt`); si pasa de lo tolerable, reemplazar por lector propio con `zipfile` + `iterparse` (ya probado en el AS-IS) |
| Insumo del mes siguiente muy grande (≈10 millones de celdas) | Escritura `write_only`; medir tamaño y tiempo en el cliente |
| El archivo de tasas no se guardó con Excel (sin valores calculados) | Bloquea con mensaje (ESC-1.2.5) |
| Fechas inválidas en `1-2` y `2-5` bloquean esas tablas hasta corregirlas | Se avisa antes de calcular (C-01); corregir en el archivo de tasas |
| La muestra solo cubre ahorros y 11 de 25 llaves | La equivalencia lo dice explícitamente; pedir muestra con corrientes y `2-5`, `2-7`, `2-20` |
| Diferencia de redondeo en casos límite entre `Decimal` y el doble de Excel | Prueba con casos sintéticos en el límite (ESC-2.4.2); si aparece una diferencia, se pregunta a David |
| EDR frena la escritura masiva de archivos | Archivos finales en `carpeta_local`; medir en el cliente; solicitud formal de exclusión solo como opción a TI |
| Puerto local por equipo y un solo uso a la vez | Mismo patrón aceptado en OPS (puerto libre al azar, token, vigilante) |
