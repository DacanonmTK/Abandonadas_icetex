---
etapa: E1 — Carga y validación
estado: aprobado
version: 0.9
cubre: [T-01, T-02, T-03, M-01, M-02, M-08]
---

# E1 — Carga y validación

## Contrato de la etapa

| | Qué | Desde / hacia | ¿Etapa adyacente? |
|---|---|---|---|
| Entra | Libro Excel de cuentas con las 25 columnas de `Datos!A12:Y12`, que el analista arma a mano a partir del Excel que recibe | Analista (ACLARAR-15) | — |
| Entra | Archivo de tasas `.xlsx`: una hoja por llave con el formato de las hojas actuales | Analista (ACLARAR-6) | — |
| Entra | Proceso (abandonadas o inactivas), fecha inicial del periodo y consecutivo | Analista | — |
| Sale | Cuentas `VALIDA` + tablas y periodo validados | → E2 | Sí |
| Sale | Cuentas `RECHAZADA` con su motivo | → E3 (reporte de control) y pantalla | No |
| Sale | Proceso, periodo, consecutivo y huella de insumos | → E3 (registro de control, nombre del archivo, registro de corrida) | No |

## Módulo 1 — Insumo de cuentas

**Alcance:** recibe el archivo de cuentas, comprueba su estructura y cada fila, y
separa las cuentas válidas de las rechazadas. Termina cuando cada fila tiene estado.

**Entrada:** el analista.

### Variables

| Variable | Qué es (columna de `Datos` / legacy) |
|---|---|
| `Fecha Traslado` · `Fecha Reintegro` · `CONTRATO` · `ID_TITULAR` · `GRUPO` · `SUBGRUPO` | `A` … `F`; no intervienen en el cálculo (H-09) salvo `CONTRATO` como marca de fin hoy (H-13) |
| `MAE-CENTRO-ALTA` | `G`; 4 dígitos en la cuenta de 20 (`TEXT(U2,"0000")`) |
| `MAE-CUENTA` | `H`; se concatena tal cual en la cuenta de 20 (`Formulas!AW3`) |
| `MAE-PRODUCTO` · `MAE-SUBPRODU` | `I` · `J`; forman la llave. El producto sale de `MAE-CUENTA` (R-1.1.6) |
| `MAE-CENTRO-CONTAB` … `MAE-INDINMOV`, `DIAS_INMOV`, `INTERES_EA`, `TASA_EA` | `K` … `W`; no intervienen en el cálculo (H-09, H-10) |
| `MAE-SALDO-DISPUE` | `R`; saldo de la cuenta |
| `Fecha Activación Cliente (Mae/Fecha/Ultopi)` | `X`; no corta días (H-08, ACLARAR-12) |
| `Interes Acumulado` | `Y`; remuneración acumulada hasta el periodo anterior, tomada del resultado del mes anterior (ACLARAR-16) |

### Reglas

- **R-1.1.1** — El insumo debe traer las 25 columnas con los nombres literales de
  `Datos!A12:Y12`, en ese orden. Si falta o sobra una columna o cambia un nombre, el
  insumo queda `INSUMO_BLOQUEADO` y no se valida fila por fila.
- **R-1.1.2** — Cada fila con datos es una cuenta. Una fila con `CONTRATO` vacío queda
  `RECHAZADA` (V-10) y se sigue con las demás (ACLARAR-19). Hoy el recorrido termina en la
  primera de esas filas (`macro.txt:17-19`, H-13).
- **R-1.1.3** — Validaciones por cuenta (la cuenta que falle una queda `RECHAZADA`;
  lista aprobada en ACLARAR-19):

  | Código | Campo | Condición de rechazo | Por qué (efecto en el legacy) |
  |---|---|---|---|
  | V-01 | `MAE-CUENTA` | primer dígito distinto de `1` y `2` | No es cuenta corriente ni de ahorros (`Datos!A7`); la llave no tendría tabla |
  | V-02 | `MAE-SUBPRODU` | vacío o no numérico | Llave inválida |
  | V-03 | Llave | sin tabla de tasas cargada | `INDIRECT` a una hoja inexistente → `#REF!` |
  | V-04 | `MAE-SALDO-DISPUE` | vacío o no numérico | `#VALUE!` |
  | V-05 | `MAE-SALDO-DISPUE` | negativo, o con 13 o más dígitos enteros | No cabe en el campo de 12+3 del archivo VA (`AY3`) |
  | V-06 | `MAE-CENTRO-ALTA` | no numérico o con más de 4 dígitos | La cuenta de 20 se descuadra |
  | V-07 | `MAE-CUENTA` | con caracteres que no son dígitos o con longitud distinta de 9 | La cuenta de 20 se descuadra (en producción vienen solo dígitos) |
  | V-08 | `Interes Acumulado` | no numérico | `#VALUE!`; vacío se toma como 0, como hace Excel (`ROUND(AM2+AR3,2)`) |
  | V-09 | `Interes Acumulado` | negativo o con 13 o más dígitos enteros | No cabe en el campo de 12+3 (`BA3`) |
| V-10 | `CONTRATO` | vacío en una fila con datos | Hoy la macro termina ahí y no calcula las siguientes (`macro.txt:17-19`) |
  
- **R-1.1.4** — Las cuentas son únicas (ACLARAR-20). Si aun así una viene repetida (mismo
  `MAE-CENTRO-ALTA` y `MAE-CUENTA`), se informa un aviso antes de confirmar (C-01) y ambas
  se calculan, como hoy.
- **R-1.1.6** — `MAE-PRODUCTO` es el primer dígito de la izquierda de `MAE-CUENTA`:
  `1` cuenta corriente, `2` cuenta de ahorros (ACLARAR-14). Ese valor forma la llave y el
  tipo de cuenta del archivo VA. Si la columna `MAE-PRODUCTO` del insumo trae otro valor,
  no se usa y se informa un aviso con la fila.
- **R-1.1.7** — El Excel de cuentas y el archivo de tasas pueden llegar en `.xlsx`, `.xlsm` o
  `.xlsb`; se leen igual (ACLARAR-24). Las cuentas se leen de la hoja `Datos`; si el libro no
  la tiene, de la primera hoja (ACLARAR-25).
- **R-1.1.8** — Aviso por largo de `CONTRATO` (ACLARAR-28): la cuenta del archivo plano mide 20 posiciones en
  ABANDONADAS y 18 en INACTIVAS, y `CONTRATO` trae esa cuenta solo con dígitos. Si hay filas cuyo `CONTRATO` no
  cumple, se informa **un** aviso con cuántas son, cuántas filas hay con `CONTRATO` y la primera fila; si ninguna
  cumple, el aviso pregunta si se eligió el proceso correcto. Es solo un aviso: no rechaza filas, no cambia la
  cuenta del archivo (R-3.1.1, R-3.1.6) y lo revisa el analista en C-01.
- **R-1.1.5** — Cada rechazo se informa con: fila del insumo, campo, valor, código de
  validación y qué debe hacer el analista (RG-003, RG-007).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-1.1.1 | Insumo con 25 columnas correctas y 3 cuentas válidas | `VALIDA` ×3 | No | 3 cuentas pasan a E2; 0 rechazos |
| ESC-1.1.2 | Falta la columna `MAE-SUBPRODU` | `INSUMO_BLOQUEADO` | Sí | Mensaje: falta la columna `MAE-SUBPRODU`; no se valida ninguna fila ni se calcula |
| ESC-1.1.3 | Una cuenta cuyo `MAE-CUENTA` empieza en 3 | `RECHAZADA` (V-01) | No | Se lista con fila, campo, valor y "solo se reliquidan cuentas corrientes (1) y de ahorros (2)"; las demás siguen |
| ESC-1.1.4 | Una cuenta con llave `2-99` | `RECHAZADA` (V-03) | No | "No hay tabla de tasas para la llave 2-99: cárguela o excluya la cuenta" |
| ESC-1.1.5 | `MAE-SALDO-DISPUE` = "abc" | `RECHAZADA` (V-04) | No | Se lista; las demás siguen |
| ESC-1.1.6 | `MAE-CUENTA` de 8 dígitos | `RECHAZADA` (V-07) | No | Se lista: "la cuenta debe tener 9 dígitos" |
| ESC-1.1.7 | `Interes Acumulado` vacío | `VALIDA` | No | Se toma 0, como Excel; se anota aviso en el reporte |
| ESC-1.1.8 | Fila sin `CONTRATO` entre cuentas con datos | `RECHAZADA` (V-10) | No | Se lista; las filas siguientes se validan y calculan |
| ESC-1.1.9 | Misma cuenta dos veces | `VALIDA` ×2 | Sí | Aviso "cuenta repetida" con las dos filas; se calculan ambas |
| ESC-1.1.10 | Insumo con ≈425 000 cuentas | `VALIDA`/`RECHAZADA` | No | Todas validadas en una sola corrida con avance visible (RG-008) |
| ESC-1.1.11 | El archivo del insumo está abierto por otro programa o no se puede leer | `CORRIDA_FALLIDA` | Sí | Mensaje: "cierre el archivo o verifique la ruta"; nada se calcula (RG-004) |
| ESC-1.1.13 | El mismo insumo y las mismas tasas guardados como `.xlsb` | `VALIDA` | No | Mismas cuentas, rechazos y avisos que en `.xlsx`; las fechas de `Fecha Traslado`, `Fecha Reintegro` y `Fecha Activación…` salen como fechas |
| ESC-1.1.14 | Libro con varias hojas: una `Datos` y otra primera; o sin `Datos` | `VALIDA` | No | Se leen las cuentas de `Datos`; sin `Datos`, de la primera hoja |
| ESC-1.1.15 | Proceso INACTIVAS y todas las filas con `CONTRATO` de 20 dígitos | `VALIDA` | Sí | Un aviso: ninguna fila trae `CONTRATO` de 18 dígitos; pregunta si se eligió el proceso correcto. Las cuentas se calculan igual |
| ESC-1.1.16 | Proceso INACTIVAS con `CONTRATO` de 18 dígitos, o ABANDONADAS con 20 | `VALIDA` | No | Sin aviso de `CONTRATO` |
| ESC-1.1.17 | Proceso ABANDONADAS, 3 filas de 20 dígitos y 1 de 18 | `VALIDA` | No | Un aviso: 1 de 4 filas no mide 20; indica la primera fila |
| ESC-1.1.12 | `MAE-CUENTA` = 200000001 y la columna `MAE-PRODUCTO` trae 120211 | `VALIDA` | No | Producto 2; aviso "MAE-PRODUCTO no coincide con MAE-CUENTA" |

### La solución debe

- Validar todas las filas y entregar la lista completa de rechazos de una vez, no el primer error.
- Conservar el número de fila del insumo en cada cuenta para los mensajes.

### La solución no debe

- Corregir, completar o recortar un valor del insumo (p. ej. rellenar ceros en `MAE-CUENTA`).
- Modificar el archivo del insumo (RG-006).

### El usuario puede

- Volver a cargar el insumo corregido y validar de nuevo cuantas veces quiera.
- Seguir al cálculo con cuentas rechazadas, que quedan fuera del archivo VA y listadas (C-01).

### El usuario no puede

- Forzar el cálculo de una cuenta `RECHAZADA`.

### Salidas

- **Normal → Módulo 3 / E2:** cuentas `VALIDA`.
- **Excepción → reporte de control (E3) y pantalla:** cuentas `RECHAZADA`.

## Módulo 2 — Tablas de tasas

**Alcance:** recibe las tablas de tasas de cada llave, comprueba que se
puedan usar y prepara lo que E2 consulta. Termina con cada tabla aceptada o marcada.

**Entrada:** el analista carga el archivo de tasas (`.xlsx`, una hoja por llave con las
columnas de las hojas actuales); agrega vigencias en ese archivo como hoy (ACLARAR-6).

### Variables

| Variable | Qué es (columna de la hoja `<llave>` / legacy) |
|---|---|
| `Desde` (fecha) | `A`; inicio de la vigencia |
| `Desde` (saldo) | `E`; saldo mínimo del tramo |
| `Hasta` | `F`; informativo, no interviene en la búsqueda |
| `Tasa EA` | `H`; tasa efectiva anual del tramo, calculada en el archivo |
| `Tasa NDV` | `I`; tasa nominal diaria del tramo, calculada en el archivo (`2-23` no la tiene) |
| `Tasa Nom` · `Base` | `G` · `J`; insumos de las fórmulas del archivo, la solución no los usa |

### Reglas

- **R-1.2.1** — Una tabla de tasas es un conjunto de vigencias; cada vigencia es un
  conjunto de tramos ordenados por `Desde` (saldo) ascendente. `Tasa EA` y `Tasa NDV` se
  toman del archivo con el valor que calculó Excel, como hoy las lee la búsqueda de
  `Formulas!F2` y `H2`: la solución no las recalcula ni las redondea (la capitalización
  cambia por hoja y por fila: 4, 12, 24 o 365 períodos, H-16).
- **R-1.2.2** — Una vigencia cuya fecha no es una fecha válida (hoy `1-2` filas 278-281
  `1/092022` y `2-5` filas 128-133 `31/06/2026`) deja la tabla de esa llave
  `INSUMO_BLOQUEADO`: sus cuentas quedan `SIN_TASA` hasta corregir el archivo de tasas
  (ACLARAR-10). Hoy Excel ignora esas filas (H-06), así que la primera corrida exige
  corregirlas.
- **R-1.2.3** — Vigencias antiguas desordenadas o repetidas y rangos escritos a mano (hoja
  `1-2`, 2017, H-11) se aceptan con un aviso: la búsqueda de R-2.3.1 toma la vigencia más
  reciente con fecha menor o igual al día, así que no afectan los periodos actuales
  (ACLARAR-11).
- **R-1.2.4** — Filas de una tabla con `Prod`/`Subp` de otra llave se aplican igual que
  hoy (el cálculo no mira esas columnas) y se informan como aviso (ACLARAR-17).
- **R-1.2.5** — Si la tabla de una llave no tiene vigencia con fecha menor o igual al
  primer día del periodo, las cuentas de esa llave quedan `SIN_TASA` en E2.
- **R-1.2.6** — En cada fila de una tabla, `Desde` (saldo), `Tasa EA` y `Tasa NDV` deben
  ser números ya calculados (en `2-23` no hay `Tasa NDV`, R-2.3.5). Una celda vacía, con
  error o con una fórmula sin valor calculado deja la tabla de esa llave
  `INSUMO_BLOQUEADO` y sus cuentas `SIN_TASA`, con mensaje.
- **R-1.2.8** — Si ninguna fila de ninguna tabla trae `Tasa EA` ni `Tasa NDV` calculadas (el archivo no
  se guardó con Excel), se bloquea todo el archivo (ESC-1.2.5). Si solo faltan en una tabla, se
  bloquea solo esa tabla (R-1.2.6, ACLARAR-26).
- **R-1.2.7** — La solución no pide la DTF diaria (ACLARAR-3): la hoja `DTF` y
  `Formulas!J:L` no cambian ningún resultado, porque la DTF fija de `2-20` ya está dentro
  de sus tasas.

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-1.2.1 | Tablas de las 25 llaves bien formadas | `INSUMO_LISTO` | No | Pasan a E2 sin avisos |
| ESC-1.2.2 | `2-5` trae una vigencia con fecha `31/06/2026` | `INSUMO_BLOQUEADO` (tabla `2-5`) | Sí | Mensaje con hoja, fila y valor: "corrija la fecha"; cuentas `2-5` quedan `SIN_TASA`; las demás llaves siguen |
| ESC-1.2.3 | Una fila de `1-8` con `Tasa NDV` en `#VALOR!` | `INSUMO_BLOQUEADO` (tabla `1-8`) | Sí | Mensaje con fila y columna; cuentas `1-8` quedan `SIN_TASA` |
| ESC-1.2.4 | Tabla `2-23` sin columna de tasa diaria | aviso | No | Aviso; sus cuentas quedan `SIN_TASA` (R-2.3.5) |
| ESC-1.2.5 | El archivo de tasas trae fórmulas sin valor calculado (no se guardó con Excel) | `INSUMO_BLOQUEADO` | Sí | "Abra el archivo de tasas en Excel, guárdelo y vuelva a cargarlo" |
| ESC-1.2.6 | Tabla `1-6` con filas marcadas `1-1` | aviso | No | Se aplican como hoy; aviso informativo |

### La solución debe

- Informar cada aviso de tabla con hoja (llave), fila, columna y valor.

### La solución no debe

- Reordenar, corregir o completar una tabla sin decisión del dueño.
- Tomar tasas, tramos o bases de la configuración de rutas (RG-011).

### El usuario puede

- Cargar el archivo de tasas actualizado con una vigencia nueva.

### El usuario no puede

- Editar una tasa dentro de la solución durante una corrida.

### Salidas

- **Normal → E2:** tablas aceptadas.
- **Excepción → pantalla y reporte de control:** avisos y tablas bloqueadas.

## Módulo 3 — Periodo y consecutivo

**Alcance:** el analista indica el proceso, un solo dato de periodo y el consecutivo; de ahí salen
los días, las fechas del registro de control y el nombre del archivo.

**Entrada:** el analista.

### Variables

| Variable | Qué es |
|---|---|
| `fecha_inicial` | Día 1 del mes elegido (hoy `Formulas!C2` = `Datos!AJ4`, se teclean por separado, H-07) |
| `dias_periodo` | Días del mes elegido (hoy 30 fijos, `Formulas!A2:A31`) |
| `fecha_final` | Último día del mes (hoy `Datos!AJ5` tecleado) |
| `proceso` | `ABANDONADAS` o `INACTIVAS`; solo decide la forma del archivo plano (E3 · R-3.2.7) |
| `consecutivo` | Secuencia de valoración, entero de 1 a 99 999 (`Datos!AJ6`); lo digita el analista (ACLARAR-15); cada proceso lleva el suyo (ACLARAR-27) |

### Reglas

- **R-1.3.1** — La fecha inicial se ingresa una sola vez; los días, la fecha final del
  registro de control y la tabla de días del cálculo se derivan de ella (M-02).
- **R-1.3.2** — El periodo es un mes calendario completo: el analista elige mes y año;
  `fecha_inicial` es el día 1, `fecha_final` el último día y `dias_periodo` es 28, 29, 30
  o 31 (ACLARAR-8). Hoy la hoja tiene 30 filas fijas (H-07); el dueño decide que se causan
  todos los días del mes.
- **R-1.3.3** — El consecutivo es obligatorio, entero entre 1 y 99 999. Lo decide el analista: la solución no lo
  guarda, no lo propone ni lo incrementa, y no lo cruza entre procesos (abandonadas y inactivas llevan cada una el suyo).
- **R-1.3.4** — El proceso es obligatorio y no tiene valor por defecto: el analista lo elige y la pantalla muestra el
  nombre de archivo resultante. El proceso no cambia el insumo, las validaciones, las tasas ni el cálculo (RG-012).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-1.3.1 | Mes noviembre 2026, consecutivo 41 | `INSUMO_LISTO` | No | Periodo 01/11/2026–30/11/2026; archivo `VA0101300041.TXT` |
| ESC-1.3.2 | Mes diciembre 2026 (31 días) | `INSUMO_LISTO` | No | Periodo 01/12–31/12/2026; 31 días |
| ESC-1.3.5 | Mes febrero 2027 | `INSUMO_LISTO` | No | Periodo 01/02–28/02/2027; 28 días |
| ESC-1.3.3 | Consecutivo vacío o "4a" | `INSUMO_BLOQUEADO` | No | "Ingrese el consecutivo (número entre 1 y 99999)" |
| ESC-1.3.6 | INACTIVAS, noviembre 2026, consecutivo 40 | `INSUMO_LISTO` | No | Periodo 01/11/2026–30/11/2026; archivo `VI0101300040.TXT` |
| ESC-1.3.7 | Proceso sin elegir | `INSUMO_BLOQUEADO` | No | "Elija el proceso: Abandonadas o Inactivas" |
| ESC-1.3.4 | Mes sin elegir | `INSUMO_BLOQUEADO` | No | "Elija el mes del periodo" |

### La solución debe

- Mostrar el periodo resultante (fecha inicial, final y días) antes de calcular.

### La solución no debe

- Elegir el mes sin que el analista lo confirme, aunque lo proponga a partir de la fecha del equipo.

### El usuario puede

- Cambiar periodo y consecutivo antes de calcular.

### El usuario no puede

- Calcular sin proceso, mes y consecutivo válidos.

### Control

**C-01 — Confirmación del insumo.** Lo ejecuta el analista antes de calcular. Revisa
los rechazos, avisos de tablas y el periodo, y confirma el cálculo. La solución
registra quién confirmó, cuándo, el número de cuentas válidas y rechazadas y los
avisos vigentes. Es humano porque decidir si se entrega un archivo VA con cuentas
fuera o con avisos en las tablas es una decisión de negocio.

### Salidas

- **Normal → E2:** `INSUMO_LISTO` confirmado.
- **Excepción → pantalla:** `INSUMO_BLOQUEADO` con su motivo.

## Pendientes de aclarar

- [x] ~~ACLARAR-3~~ DTF diaria: no se pide (2026-12-14, David)
- [x] ~~ACLARAR-6~~ Tasas: archivo `.xlsx` que carga el analista (2026-12-14, David)
- [x] ~~ACLARAR-8~~ Periodo: mes calendario completo (2026-12-14, David)
- [x] ~~ACLARAR-10~~ Fecha de vigencia inválida: bloquea la tabla (2026-12-14, David)
- [x] ~~ACLARAR-11~~ Vigencias antiguas desordenadas: aviso (2026-12-14, David)
- [x] ~~ACLARAR-12~~ Ninguna fecha corta días (2026-12-14, David)
- [x] ~~ACLARAR-15~~ Insumo: Excel armado a mano por el analista; consecutivo digitado por el analista (2026-12-14, David)
- [x] ~~ACLARAR-16~~ Acumulado previo: resultado del mes anterior (2026-12-14, David)
- [x] ~~ACLARAR-17~~ Filas de otra llave: se aplican como hoy (2026-12-14, David)
- [x] ~~ACLARAR-19~~ Validaciones V-01 a V-10; la fila sin `CONTRATO` no detiene (2026-12-14, David)
- [x] ~~ACLARAR-20~~ Cuentas únicas; repetida = aviso (2026-12-14, David)
- [x] ~~ACLARAR-24, 25, 26~~ `.xlsb` aceptado; hoja `Datos` o la primera; archivo de tasas sin valores calculados bloquea todo (2026-12-15, David)
- [x] ~~ACLARAR-27~~ Proceso INACTIVAS: se elige en pantalla; consecutivo propio de cada proceso, digitado por el analista (2026-12-15, David)
- [x] ~~ACLARAR-28~~ Aviso (no bloqueo) si `CONTRATO` no mide 20 en abandonadas o 18 en inactivas (2026-12-15, David)

## Historial de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 0.1 | 2026-12-14 | Versión inicial | AS-IS aprobado |
| 0.2 | 2026-12-14 | Decisiones ACLARAR-1, 2, 4, 6 | Ronda 1 con el dueño |
| 0.3 | 2026-12-14 | Decisiones ACLARAR-8, 9, 10, 12 | Ronda 2 con el dueño |
| 0.4 | 2026-12-14 | ACLARAR-14, 15, 16; registro de control de 113 caracteres sin `VA` | Ronda 3 con el dueño y corrección de lectura |
| 0.5 | 2026-12-14 | ACLARAR-3, 5, 11, 13, 17, 18, 19, 20 | Ronda 4 con el dueño |
| 0.6 | 2026-12-14 | Las tasas EA y NDV se leen del archivo, no se recalculan; ACLARAR-7 | Comprobación contra las 25 hojas |
| 0.7 | 2026-12-15 | R-1.1.7 (formatos y hoja), R-1.2.8, ESC-1.1.13, ESC-1.1.14; ACLARAR-24, 25, 26 | Decisiones de David sobre la implementación |
| 0.8 | 2026-12-15 | `proceso` y R-1.3.4; consecutivo propio por proceso; ESC-1.3.6, 1.3.7; ACLARAR-27 | Nuevo proceso INACTIVAS |
| 0.9 | 2026-12-15 | R-1.1.8 (aviso por largo de `CONTRATO`), ESC-1.1.15 a 1.1.17; ACLARAR-28 | Evitar entregar el formato del otro proceso sin notarlo |
