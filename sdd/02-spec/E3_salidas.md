---
etapa: E3 — Salidas y control
estado: aprobado
version: 0.8
cubre: [T-07, T-08, M-06, M-07]
---

# E3 — Salidas y control

## Contrato de la etapa

| | Qué | Desde / hacia | ¿Etapa adyacente? |
|---|---|---|---|
| Entra | Cuentas `CALCULADA` con sus valores | E2 | Sí |
| Entra | Cuentas `SIN_TASA` | E2 | Sí |
| Entra | Cuentas `RECHAZADA`, avisos de tablas, periodo, consecutivo, huellas | E1 | No |
| Sale | Archivo plano `VA01013<consecutivo 5>.TXT` (abandonadas) o `VI01013<consecutivo 5>.TXT` (inactivas) | → analista, que lo entrega (la entrega queda fuera de la solución) | — |
| Sale | Insumo para el mes siguiente `.xlsx` | → analista | — |
| Sale | Reporte de control `.xlsx` | → analista | — |
| Sale | Resumen en pantalla | → analista | — |
| Sale | Registro de la corrida (RG-005) | → carpeta de registros | — |

## Módulo 1 — Líneas de detalle del archivo VA

**Alcance:** arma una línea de 75 caracteres (73 en inactivas) por cuenta `CALCULADA`.

**Entrada:** E2 · Módulo 4.

### Variables

| Campo (`Formulas!AW1:BB1`) | Long. | Regla |
|---|---|---|
| `Numero_Cuenta (20)` | 20 (18 en inactivas) | R-3.1.1; R-3.1.6 |
| `Tipo_Cuenta (1)` | 1 | R-3.1.2 |
| `Saldo_Ini. (12+3)` | 15 | R-3.1.3 con `saldo_trasladado` |
| `Remun_Per. (12+3)` | 15 | R-3.1.3 con `remuneracion_periodo` |
| `Remun_Acum. (12+3)` | 15 | R-3.1.3 con `remuneracion_acumulada` |
| `Tasa EA (2+7)` | 9 | R-3.1.4 con `tasa_ea` |

### Reglas

Las reglas de E3 · Módulos 1 y 2 describen el proceso ABANDONADAS. El proceso INACTIVAS usa los mismos
valores y solo cambia lo que dicen R-3.1.6 y R-3.2.7 (RG-012, ACLARAR-27).

- **R-3.1.1** — `"0013"` + `MAE-CENTRO-ALTA` con 4 dígitos (ceros a la izquierda) +
  `"000"` + `MAE-CUENTA` tal cual (`AW3 = "0013"&TEXT(U2,"0000")&"000"&V2`).
- **R-3.1.2** — `1` si `MAE-PRODUCTO` = 1 (corriente); `3` en otro caso, es decir las de
  ahorros, producto 2 (`AX3 = IF(W2=1,1,3)`). `MAE-PRODUCTO` según R-1.1.6 (ACLARAR-14).
- **R-3.1.3** — Importe: parte entera con 12 dígitos (ceros a la izquierda) + `","` +
  los 2 centavos (`TEXT(INT(x),"000000000000")&","&TEXT(RIGHT(x*100,2),"00")`, `AY3`–`BA3`).
  Ejemplo: 4,8 → `000000000004,80`.
- **R-3.1.4** — Tasa EA: 2 enteros + `","` + 6 decimales (`00,800000` para 0,8), como pide
  el layout (`Datos!AN`, `Formulas!BB3`; ACLARAR-4). El formato defectuoso de la corrida de
  producción (`00,00,001`, H-04) no se replica. La solución nunca depende de la
  configuración regional del equipo. Una tasa EA de 100 o más no cabe en 2 enteros: la corrida se
  detiene con un mensaje que dice la llave y que se corrija el archivo de tasas; no se escribe el
  archivo VA (ACLARAR-23).
- **R-3.1.5** — Las líneas van en el orden de las cuentas en el insumo. Solo entran
  cuentas `CALCULADA`.
- **R-3.1.6** — Proceso INACTIVAS: la línea de detalle es la de R-3.1.1 a R-3.1.5 sin los dos primeros
  caracteres de `Numero_Cuenta` (`00`): `"13"` + `MAE-CENTRO-ALTA` con 4 dígitos + `"000"` + `MAE-CUENTA`,
  18 caracteres, y una línea de 73. Importes y tasa llevan punto (R-3.2.7). La cuenta se sigue armando
  de `MAE-CENTRO-ALTA` y `MAE-CUENTA`, no se lee de `CONTRATO`; que `CONTRATO` traiga la misma cuenta
  (20 posiciones en abandonadas, 18 en inactivas) lo garantiza el analista; la solución solo avisa si no coincide (E1 · R-1.1.8).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-3.1.1 | Caso de referencia: centro 268, cuenta 200009000, producto 2, saldo 7 404, periodo 4,80, acumulada 68,16, EA 0,8 | `CALCULADA` | No | `00130268000200009000` `3` `000000007404,00` `000000000004,80` `000000000068,16` `00,800000` (75 caracteres) |
| ESC-3.1.2 | Producto 1 | `CALCULADA` | No | `Tipo_Cuenta` = `1` |
| ESC-3.1.3 | Importe 0,05 | `CALCULADA` | No | `000000000000,05` |
| ESC-3.1.4 | Importe 0 | `CALCULADA` | No | `000000000000,00` |
| ESC-3.1.5 | Centro 9 | `CALCULADA` | No | Cuenta empieza `00130009000` |
| ESC-3.1.6 | Equipo con configuración regional inglesa y otro con española | `CALCULADA` | No | El mismo archivo, byte a byte |
| ESC-3.1.8 | Una tasa EA de 100 | `CORRIDA_FALLIDA` | Sí | "La tasa EA … de la llave … no cabe en el archivo VA: corrija el archivo de tasas"; no queda archivo VA |
| ESC-3.1.9 | Caso de ESC-3.1.1 en el proceso INACTIVAS | `CALCULADA` | No | `130268000200009000` `3` `000000007404.00` `000000000004.80` `000000000068.16` `00.800000` (73 caracteres) |
| ESC-3.1.10 | Las 988 cuentas de la muestra procesadas como INACTIVAS | `CALCULADA` | No | Cada línea es la de ABANDONADAS sin sus 2 primeros caracteres y con `.` en lugar de `,`; mismos importes y misma tasa. No hay legacy de inactivas: la equivalencia con el libro es la de ESC-3.1.7 (ACLARAR-27) |
| ESC-3.1.7 | 988 cuentas de la muestra | `CALCULADA` | No | 0 diferencias contra `Datos!AF` en los caracteres no enmascarados de las posiciones 1–66 (cuenta, tipo e importes); la tasa (posiciones 67–75) se compara contra el valor `Datos!AB` con R-3.1.4, porque `Datos!AF` tiene el formato defectuoso (ACLARAR-14) |

### La solución debe / no debe

- Debe producir siempre líneas de 75 caracteres (73 en inactivas).
- No debe incluir cuentas `RECHAZADA` ni `SIN_TASA`.

### El usuario puede / no puede

- No puede editar una línea del archivo.

### Salidas

- **Normal → Módulo 2:** líneas de detalle.

## Módulo 2 — Registro de control y archivo VA

**Alcance:** arma la primera línea (113 caracteres) y escribe el archivo con su nombre, según el proceso (R-3.2.7).

**Entrada:** Módulo 1; periodo y consecutivo de E1 · Módulo 3.

### Variables

| Campo (`Datos!AL1:AL10` → `AM1:AM10`) | Long. | Valor |
|---|---|---|
| `Tipo_Entidad (2)` | 2 | `01` |
| `Entidad_Finan (3)` | 3 | `013` |
| `Fecha_Ini. (8)` | 8 | fecha inicial `ddmmaaaa` (R-3.2.2) |
| `Fecha_Trasl. (8)` | 8 | fecha final `ddmmaaaa` (R-3.2.2) |
| `Tasa_Pond. EA (2+7)` | 9 | R-3.2.3 |
| `Total_Saldo_Ini. (20+3)` | 23 | Σ `saldo_trasladado` (`AN6`) |
| `Total_Remun. (20+3)` | 23 | Σ `remuneracion_periodo` (`AN7`) |
| `Total_Remun_Acum (20+3)` | 23 | Σ `remuneracion_acumulada` (`AN8`) |
| `Total_Cuentas (9)` | 9 | número de líneas de detalle (`AM9 = COUNT(AG)`) |
| `Consec. (5)` | 5 | consecutivo con 5 dígitos (`AM10`) |

### Reglas

- **R-3.2.1** — El archivo VA es el registro de control seguido de las líneas de detalle.
  Nombre: `VA` + `01` + `013` + consecutivo con 5 dígitos + `.TXT` (`Datos!AJ7`). `VA` va
  solo en el nombre (`VI` en inactivas, R-3.2.7); el registro de control empieza en `01013` (`Datos!AF12`). Cada línea,
  incluida la última, termina en CRLF y el texto es ANSI (todo ASCII): es lo que resulta de
  copiar `AF12:AF<n>` y pegar en el Bloc de notas (ACLARAR-15).
- **R-3.2.2** — Las fechas van como día, mes y año de 4 dígitos (`01112026`), según la nota
  `ddmmaaaa` (`Datos!AN3:AN4`; ACLARAR-4); en inactivas `aaaammdd` (R-3.2.7). El texto literal `0111yyyy` (H-04) no se replica.
- **R-3.2.3** — Tasa ponderada = Σ `interes_ea` / Σ `saldo_trasladado` × 100
  (`Datos!AB11 = AE11/AC11*100`), con el formato de R-3.1.4. Si Σ saldo trasladado es 0, la
  tasa ponderada es `00,000000` (ACLARAR-22). Hoy las sumas usan
  `SUBTOTAL`, que excluye filas filtradas; la solución suma todas las cuentas del archivo
  (ACLARAR-18).
- **R-3.2.4** — Totales: 20 enteros + `","` + 2 centavos (`TEXT(SUM(…),"00000000000000000000,00")`),
  con coma decimal y sin separador de miles en cualquier equipo (ACLARAR-4).
- **R-3.2.5** — Los totales se calculan sobre las mismas cuentas que tienen línea de
  detalle.
- **R-3.2.6** — El archivo se escribe completo o no se escribe (RG-004).
- **R-3.2.7** — Variante por proceso (RG-012, ACLARAR-27). Lo que no está en la tabla es igual en los dos procesos,
  incluido el valor de todos los campos y el `Consec. (5)` del registro de control, que coincide con los 5 dígitos
  del nombre.

  | | ABANDONADAS | INACTIVAS |
  |---|---|---|
  | Nombre | `VA01013` + consecutivo de 5 dígitos + `.TXT` | `VI01013` + consecutivo de 5 dígitos + `.TXT` |
  | Separador decimal (tasa e importes, detalle y registro de control) | `,` | `.` |
  | `Fecha_Ini.` y `Fecha_Trasl.` | `ddmmaaaa` (`01112026`) | `aaaammdd` (`20261101`) |
  | `Numero_Cuenta` | 20 posiciones | 18 posiciones (R-3.1.6) |
  | Largo del detalle · del registro de control | 75 · 113 | 73 · 113 |

  El consecutivo es propio de cada proceso y lo digita el analista (E1 · R-1.3.3, R-1.3.4).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-3.2.1 | Periodo 01/11–30/11/2026, consecutivo 41, 2 cuentas | `CORRIDA_TERMINADA` | No | Archivo `VA0101300041.TXT`: registro de control de 113 caracteres + 2 líneas; `Total_Cuentas` = `000000002` |
| ESC-3.2.2 | Saldos 100 y 300, interés EA 1 y 2 | `CORRIDA_TERMINADA` | No | Tasa ponderada = 3/400×100 = 0,75 |
| ESC-3.2.6 | Todas las cuentas del archivo con saldo 0 | `CORRIDA_TERMINADA` | No | Tasa ponderada `00,000000`; archivo generado |
| ESC-3.2.3 | Ninguna cuenta `CALCULADA` | `CORRIDA_FALLIDA` | Sí | No se genera archivo VA; "no hay cuentas para el archivo" |
| ESC-3.2.7 | INACTIVAS, periodo 01/11–30/11/2026, consecutivo 40, 2 cuentas | `CORRIDA_TERMINADA` | No | Archivo `VI0101300040.TXT`: registro de control de 113 caracteres que empieza en `0101320261101` `20261130`, con la tasa y los 3 totales con punto, `Total_Cuentas` = `000000002` y `Consec.` = `00040`; seguido de 2 líneas de 73 caracteres |
| ESC-3.2.8 | Existe `VA0101300040.TXT` y se genera `VI0101300040.TXT` | `CORRIDA_TERMINADA` | No | No se pregunta ni se reemplaza: son archivos distintos. ESC-3.2.4 solo aplica al mismo nombre |
| ESC-3.2.4 | Ya existe un `VA0101300041.TXT` en la carpeta de salida | — | Sí | La solución pregunta antes de reemplazarlo y conserva el anterior con otro nombre |
| ESC-3.2.5 | Falla de escritura a mitad del archivo | `CORRIDA_FALLIDA` | Sí | No queda archivo con nombre final; mensaje con qué hacer |

### La solución debe / no debe

- Debe verificar, antes de entregar, que el registro de control tenga 113 caracteres,
  cada detalle 75 (73 en inactivas) y que `Total_Cuentas` sea igual al número de líneas.
- No debe dejar un archivo VA incompleto con nombre final.

### El usuario puede / no puede

- Puede descargar el archivo VA al terminar la corrida.
- No puede descargar un archivo de una corrida que falló.

### Salidas

- **Normal → analista:** archivo VA.

## Módulo 3 — Resumen, reporte de control y registro de la corrida

**Alcance:** presenta los totales, genera el reporte de control y deja la traza.

**Entrada:** Módulos 1 y 2; E1 y E2 para rechazos, avisos y sin tasa.

### Variables

| Variable | Qué es |
|---|---|
| `resumen` | Cuentas, saldo, remuneración del periodo y acumulada, total y por llave |
| `por_mes` | Remuneración del periodo y acumulada por mes del periodo (ACLARAR-5) |
| `reporte_control` | Libro `.xlsx` con hojas de resumen, cuentas calculadas, rechazadas, sin tasa y avisos |

### Reglas

- **R-3.3.1** — El resumen muestra: cuentas leídas, `VALIDA`, `RECHAZADA`, `SIN_TASA` y
  en el archivo; Σ saldo trasladado, Σ remuneración del periodo, Σ acumulado previo y
  Σ remuneración acumulada; tasa ponderada; desglose por llave.
- **R-3.3.2** — Control automático (reemplaza `Datos!Y4 = Y5 + AD11`; los valores tecleados
  `Y1`, `Y2`, `Y5` no se piden, ACLARAR-18): Σ acumulado previo
  + Σ remuneración del periodo = Σ remuneración acumulada, sobre las cuentas del archivo.
  Si no cuadra se muestra la diferencia, el analista puede confirmar C-03 de todos modos y la
  diferencia queda en el registro de la corrida (ACLARAR-21).
- **R-3.3.3** — Por mes: el resumen y el reporte muestran la remuneración del mes calculado
  (`AD`) y la acumulada total (`Y`), en general y por llave (ACLARAR-5). Las columnas `AX` y
  `AY` del libro están vacías y no se reproducen.
- **R-3.3.4** — El reporte de control trae por cuenta los campos de entrada que usa el
  cálculo y las salidas (`Dias`, `Tasa EA`, `Saldo Trasladado`, `Total Intereses`,
  `Interes EA`, `Interes Acumulado`) y la línea VA; los rechazados con fila, campo,
  valor, validación y qué hacer; las `SIN_TASA` con llave y motivo; los avisos de tablas.
- **R-3.3.5** — El registro de la corrida cumple RG-005.
- **R-3.3.6** — La solución entrega el insumo del mes siguiente: todas las filas del insumo
  con sus 25 columnas, en el mismo orden (ACLARAR-16; reemplaza a `Datos!A:Y` después de la
  macro). En las cuentas `CALCULADA`, `Interes Acumulado` = remuneración acumulada y
  `MAE-PRODUCTO` = R-1.1.6. En las `RECHAZADA` y `SIN_TASA` la fila queda como llegó, para
  no perder su acumulado.

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-3.3.1 | 3 cuentas de 2 llaves | `CORRIDA_TERMINADA` | No | Resumen con 2 filas por llave y totales que suman lo mismo que el archivo |
| ESC-3.3.2 | 1 rechazada y 1 sin tasa | `CORRIDA_TERMINADA` | No | Aparecen en sus hojas del reporte y en el resumen; no en el archivo |
| ESC-3.3.3 | Corrida de ≈425 000 cuentas | `CORRIDA_TERMINADA` | No | El reporte cabe en un `.xlsx` (menos de 1 048 576 filas por hoja) |
| ESC-3.3.4 | Cualquier corrida | — | No | Registro con fecha y hora, usuario, insumos con huella, conteos, totales y salidas |
| ESC-3.3.6 | El cuadre no cierra (diferencia de 0,01) | `CORRIDA_TERMINADA` | Sí | Se muestra la diferencia; al confirmar C-03 se habilitan las descargas y el registro anota la diferencia |
| ESC-3.3.5 | Cuenta calculada con previo 63,36 y periodo 4,80; otra `SIN_TASA` con previo 10,00 | `CORRIDA_TERMINADA` | No | Insumo del mes siguiente: `Interes Acumulado` 68,16 en la primera y 10,00 en la segunda |

### La solución debe / no debe

- Debe mostrar el resumen antes de ofrecer la descarga.
- No debe registrar registros completos de cuentas en el registro de la corrida.

### El usuario puede / no puede

- Puede descargar el reporte de control.

### Control

**C-03 — Revisión de totales antes de entregar.** Lo ejecuta el analista al terminar
la corrida. Revisa el resumen, el cuadre de R-3.3.2 y los totales del registro de
control, y confirma que el archivo VA se puede entregar. La solución registra quién
confirmó, cuándo, los totales confirmados y la diferencia del cuadre, si la hay. Es humano porque la entrega al destino es
responsabilidad del analista y requiere comparar con lo esperado del mes.

### Salidas

- **Normal → analista:** archivo VA, reporte de control y resumen.

## Pendientes de aclarar

- [x] ~~ACLARAR-4~~ Formato del archivo VA: el del layout (2026-12-14, David)
- [x] ~~ACLARAR-5~~ Por mes: mes calculado y acumulada total (2026-12-14, David)
- [x] ~~ACLARAR-14~~ Equivalencia: se reconstruye desde la muestra (2026-12-14, David)
- [x] ~~ACLARAR-15~~ TXT como al pegar en el Bloc de notas (CRLF, ANSI); la entrega queda fuera de la solución (2026-12-14, David)
- [x] ~~ACLARAR-21, 22, 23~~ Cuadre confirmable con diferencia; ponderada `00,000000` con saldo 0; tasa ≥ 100 detiene la corrida (2026-12-15, David)
- [x] ~~ACLARAR-18~~ Tasa ponderada sobre todas las cuentas; `Y1`, `Y2`, `Y5` se reemplazan por el cuadre (2026-12-14, David)
- [x] ~~ACLARAR-27~~ Proceso INACTIVAS: nombre `VI`, punto decimal, fechas `aaaammdd`, cuenta de 18; mismo cálculo (2026-12-15, David)

## Historial de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 0.1 | 2026-12-14 | Versión inicial | AS-IS aprobado |
| 0.2 | 2026-12-14 | Decisiones ACLARAR-1, 2, 4, 6 | Ronda 1 con el dueño |
| 0.4 | 2026-12-14 | ACLARAR-14, 15, 16; registro de control de 113 caracteres sin `VA` | Ronda 3 con el dueño y corrección de lectura |
| 0.5 | 2026-12-14 | ACLARAR-3, 5, 11, 13, 17, 18, 19, 20 | Ronda 4 con el dueño |
| 0.6 | 2026-12-14 | Las tasas EA y NDV se leen del archivo, no se recalculan; ACLARAR-7 | Comprobación contra las 25 hojas |
| 0.7 | 2026-12-15 | D-1/2/3: cuadre confirmable, ponderada con saldo 0, tasa ≥ 100; ACLARAR-21, 22, 23 | Decisiones de David sobre la implementación |
| 0.8 | 2026-12-15 | Proceso INACTIVAS: R-3.1.6, R-3.2.7, ESC-3.1.9, 3.1.10, 3.2.7, 3.2.8; ACLARAR-27 | Nuevo proceso con la misma lógica y otra salida |
