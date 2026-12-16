---
etapa: E2 — Cálculo de la remuneración
estado: aprobado
version: 0.6
cubre: [T-04, G-01, S-01, T-06, M-03, M-04, M-05]
---

# E2 — Cálculo de la remuneración

Toda regla de esta etapa reproduce una fórmula de la hoja `Formulas` o de una hoja de
tasas de `muestra_icetex.xlsx`; el origen va entre paréntesis. Los redondeos siguen
RG-002. `%` significa "dividido entre 100", como en Excel.

## Contrato de la etapa

| | Qué | Desde / hacia | ¿Etapa adyacente? |
|---|---|---|---|
| Entra | Cuentas `VALIDA`, tablas de tasas y periodo confirmados (C-01) | E1 | Sí |
| Sale | Por cuenta: días, tasa EA, saldo trasladado, remuneración del periodo, acumulada, interés EA | → E3 | Sí |
| Sale | Cuentas `SIN_TASA` con su motivo | → E3 (reporte de control) y pantalla | Sí |
| Sale | Avance de la corrida (etapa, hora de inicio, cuentas procesadas) | → pantalla | — |

## Módulo 1 — Ejecución de la corrida

**Alcance:** arranca el cálculo confirmado y lo lleva hasta la última cuenta,
informando el avance.

**Entrada:** E1 (C-01).

### Variables

| Variable | Qué es |
|---|---|
| `fecha_ejecucion` | Fecha del equipo al iniciar la corrida; solo se usa en el registro |

### Reglas

- **R-2.1.1** — Se calculan todas las cuentas `VALIDA`, cada una de forma independiente:
  el resultado de una cuenta no depende de otra ni del orden (hoy la tabla diaria se
  recalcula por cuenta, `macro.txt:21-28`).
- **R-2.1.2** — No hay fecha de caducidad: se calcula en cualquier fecha. El corte del
  31/12/2026 (`HP = 46387`, `macro.txt:8-11`, H-01) no se replica (ACLARAR-1, decisión
  del dueño). No cambia ningún valor calculado.
- **R-2.1.3** — La corrida informa el avance: etapa, hora de inicio de cada etapa,
  cuentas procesadas sobre el total y tiempo total (RG-008).
- **R-2.1.4** — El guardado cada 10 000 filas y la marca en `Formulas!W3:W4`
  (`macro.txt:31-37`) no se replican: no cambian ningún valor de salida salvo por la
  colisión de `W3`, que se trata en R-2.3.4 (ACLARAR-2). `MAE-PRODUCTO` no se
  sobrescribe en ninguna salida (RG-006).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-2.1.1 | 3 cuentas válidas, ejecución el 14/12/2026 | `CALCULADA` ×3 | No | Las 3 con resultado; avance visible hasta 3/3 |
| ESC-2.1.2 | Ejecución el 31/12/2026 o después | `CALCULADA` | No | Calcula igual que cualquier otro día |
| ESC-2.1.3 | ≈425 000 cuentas | `CALCULADA`/`SIN_TASA` | No | Una sola corrida, avance visible, sin pedir nada al analista |
| ESC-2.1.4 | El mismo insumo se calcula dos veces | `CALCULADA` | No | Resultados idénticos en las dos corridas (RG-006) |
| ESC-2.1.5 | Falla de sistema a mitad del cálculo (p. ej. sin espacio) | `CORRIDA_FALLIDA` | Sí | Mensaje con qué hacer; no queda archivo VA con nombre final (RG-004) |

### La solución debe

- Mantener el avance consultable mientras calcula, sin bloquear la pantalla.

### La solución no debe

- Pedir intervención del analista durante el cálculo.

### El usuario puede

- Consultar el avance en cualquier momento.

### El usuario no puede

- Cambiar insumos, tablas o periodo durante una corrida.

### Salidas

- **Normal → Módulo 2:** cada cuenta `VALIDA`.

## Módulo 2 — Días que causan

**Alcance:** define, por cuenta, qué días del periodo generan interés.

**Entrada:** Módulo 1; periodo de E1 · Módulo 3.

### Variables

| Variable | Qué es |
|---|---|
| `dia_k` | `fecha_inicial + k`, k = 0 … `dias_periodo − 1` (`Formulas!C2`, `C3 = C2+1`, …) |

### Reglas

- **R-2.2.1** — Todos los días del periodo causan para toda cuenta `VALIDA` (ACLARAR-12).
  Replica lo que hace hoy `Formulas!A2`: `Fecha Activación…` llega como texto y Excel nunca
  la considera anterior a un día (H-08).
- **R-2.2.2** — Ni `Fecha Activación…`, ni `Fecha Traslado`, ni `Fecha Reintegro`, ni las
  fechas MAE limitan los días (ACLARAR-12).
- **R-2.2.3** — `días` = número de días que causan (`Formulas!AO3 = COUNT(A:A)`).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-2.2.1 | Periodo noviembre 2026 | `CALCULADA` | No | 30 días causan; `días` = 30 |
| ESC-2.2.2 | `Fecha Activación…` = 15/11/2026 (texto o fecha) | `CALCULADA` | No | Causan los 30 días |
| ESC-2.2.3 | Periodo diciembre 2026 | `CALCULADA` | No | `días` = 31 |

### La solución debe / no debe

- Debe aplicar el mismo criterio de días a todas las cuentas del periodo.
- No debe usar `Fecha Activación…`, `Fecha Traslado`, `Fecha Reintegro` ni las fechas MAE para limitar días.

### El usuario puede / no puede

- No puede cambiar los días de una cuenta en particular.

### Salidas

- **Normal → Módulo 3:** días del periodo con su marca de "causa".

## Módulo 3 — Tasa del día

**Alcance:** obtiene, por cuenta y día, la tasa EA y la tasa NDV que aplican.

**Entrada:** Módulo 2; tablas de E1 · Módulo 2.

### Variables

| Variable | Qué es |
|---|---|
| `llave` | `MAE-PRODUCTO` (R-1.1.6) & "-" & `MAE-SUBPRODU` (`Formulas!B2`) |
| `saldo` | `MAE-SALDO-DISPUE` sin redondear (`Formulas!D2 = AF2`) |
| `EA`, `NDV` | `Tasa EA` (`<llave>!H`) y `Tasa NDV` (`<llave>!I`) del tramo encontrado, como las calculó Excel (R-1.2.1) |

### Reglas

- **R-2.3.1** — Búsqueda (`Formulas!H2`, `F2`, `K2`): en la tabla de la `llave`, la
  vigencia es la de mayor fecha `Desde` menor o igual a `dia_k`; dentro de ella, el tramo
  es el de mayor `Desde` (saldo) menor o igual a `saldo`. La columna `Hasta` no se usa.
  Si no hay vigencia o tramo, la cuenta queda `SIN_TASA` (hoy `#N/A`).
- **R-2.3.2** — `EA` es la `Tasa EA` del tramo (`Formulas!F2`, columna 4 del rango).
- **R-2.3.3** — `NDV` es la `Tasa NDV` del tramo (`Formulas!H2`, columna 5 del rango), sin
  redondear.
- **R-2.3.4** — Llave `2-20`: se replica lo que hace hoy el libro (ACLARAR-2): como en las
  demás llaves, se usan `Tasa EA` y `Tasa NDV` de la tabla `2-20`, que ya incluyen la DTF
  fija `2-20!P1`. La rama de DTF diaria (`Formulas!E2/F2` con `AND($W$3=2,$X$3=20)`,
  `Formulas!J:L`, H-03) no se activa hoy y no se implementa.
- **R-2.3.5** — Llave `2-23`. Hoy la búsqueda pide una columna que su tabla no tiene y
  da `#REF!` (H-05). Sus cuentas quedan `SIN_TASA` con el motivo
  "la tabla 2-23 no tiene tasa diaria" y no entran al archivo VA (ACLARAR-9).
- **R-2.3.6** — La tasa no depende de `MAE-TARIFA` (ACLARAR-13, H-10).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-2.3.1 | Llave `2-19`, tramo con `Tasa EA` 0,8 y `Tasa NDV` 0,0022133333333333332; saldo 7 404 | `CALCULADA` | No | `EA` = 0,8 y esa `NDV` |
| ESC-2.3.2 | Tabla con tramos desde −9 999 999 999 999,99 y desde 500 000; saldo 499 999,99 | `CALCULADA` | No | Primer tramo |
| ESC-2.3.3 | Mismo caso, saldo 500 000,00 | `CALCULADA` | No | Segundo tramo |
| ESC-2.3.4 | Tramos `Desde` 50 000 001 tras `Hasta` 50 000 000 (`2-5`); saldo 50 000 000,50 | `CALCULADA` | No | Primer tramo (el `Hasta` no se usa) |
| ESC-2.3.5 | Vigencias 01/10/2026 y 15/11/2026; periodo de noviembre | `CALCULADA` | No | Días 01–14/11 con la de octubre; 15–30/11 con la nueva |
| ESC-2.3.6 | La primera vigencia de la tabla es posterior al periodo | `SIN_TASA` | Sí | Se lista con llave y periodo; no entra al archivo VA |
| ESC-2.3.7 | Llave `2-20`, tramo con `Tasa EA` 5,67 | `CALCULADA` | No | `EA` = 5,67 y la `Tasa NDV` de la tabla, sin DTF diaria |
| ESC-2.3.8 | Cuenta `2-23` | `SIN_TASA` | No | "la tabla 2-23 no tiene tasa diaria"; no entra al archivo |
| ESC-2.3.9 | Dos cuentas `2-19` con igual saldo y `MAE-TARIFA` 9000 y 9015 | `CALCULADA` | No | Misma tasa |

### La solución debe / no debe

- Debe usar `EA` y `NDV` tal como están calculadas en el archivo de tasas.
- No debe interpolar, promediar ni completar tasas faltantes.

### El usuario puede / no puede

- No puede elegir otra tasa para una cuenta.

### Salidas

- **Normal → Módulo 4:** `EA` y `NDV` por día que causa.
- **Excepción → reporte de control:** cuentas `SIN_TASA`.

## Módulo 4 — Interés y acumulado

**Alcance:** calcula los valores de salida de la cuenta.

**Entrada:** Módulo 3.

### Variables

| Variable | Origen |
|---|---|
| `interes_dia_k` | `Formulas!G` |
| `remuneracion_periodo` | `Formulas!AR3` → `Datos!AD` "Total Intereses" |
| `remuneracion_acumulada` | `Formulas!AM3` → `Datos!Y` "Interes Acumulado" |
| `tasa_ea` | `Formulas!AP3` → `Datos!AB` "Tasa EA" |
| `saldo_trasladado` | `Formulas!AQ3` → `Datos!AC` "Saldo Trasladado" |
| `interes_ea` | `Formulas!AS3` → `Datos!AE` "Interes EA" |
| `dias` | `Formulas!AO3` → `Datos!AA` "Dias" |

### Reglas

- **R-2.4.1** — `interes_dia_k = ROUND(NDV% × saldo, 2)` si el día causa; 0 si no
  (`Formulas!E2`, `G2 = ROUND(E2%*D2,2)`). `saldo` sin redondear.
- **R-2.4.2** — `remuneracion_periodo = ROUND(Σ interes_dia_k, 2)` (`AR3`).
- **R-2.4.3** — `remuneracion_acumulada = ROUND(Interes Acumulado + remuneracion_periodo, 2)`
  (`AM3`); `Interes Acumulado` vacío vale 0.
- **R-2.4.4** — `tasa_ea` = `EA` del último día que causa; 0 si ningún día causa (`AP3`).
- **R-2.4.5** — `saldo_trasladado = ROUND(saldo, 2)` (`AQ3`).
- **R-2.4.6** — `interes_ea = ROUND(saldo_trasladado × tasa_ea%, 2)` (`AS3`).

### Escenarios — qué pasa si…

| ID | Si pasa esto… | Estado | ¿Criterio humano? | Resultado esperado |
|---|---|---|---|---|
| ESC-2.4.1 | Caso de referencia (`Formulas` fila 2 de la muestra): `2-19`, saldo 7 404, 30 días, `EA` 0,8 con su `Tasa NDV`, acumulado previo 63,36 | `CALCULADA` | No | Interés día 0,16; periodo 4,80; acumulada 68,16; `tasa_ea` 0,8; `interes_ea` 59,23; `dias` 30 |
| ESC-2.4.2 | `NDV% × saldo` = 0,125 exacto | `CALCULADA` | No | Interés del día 0,13 (mitad hacia afuera, no 0,12) |
| ESC-2.4.3 | Suma de 30 intereses diarios con resultado binario 4,799999… | `CALCULADA` | No | `remuneracion_periodo` = 4,80 |
| ESC-2.4.4 | `MAE-SALDO-DISPUE` = 0 | `CALCULADA` | No | Todo en 0 salvo `tasa_ea` del tramo y `dias` |
| ESC-2.4.6 | 988 cuentas de la muestra, con acumulado previo = `Y − AD` y producto = primer dígito de `MAE-CUENTA` (ACLARAR-14) | `CALCULADA` | No | 0 diferencias en `AD`, `Y`, `AB`, `AE` contra `Datos` (prueba de equivalencia) |

### La solución debe / no debe

- Debe conservar los centavos exactos del libro (RG-001, RG-002).
- No debe redondear valores intermedios que Excel no redondea (`NDV`, suma diaria antes de `AR3`).

### El usuario puede / no puede

- No puede ajustar a mano el resultado de una cuenta.

### Control

**C-02 — Revisión de cuentas sin tasa.** Lo ejecuta el analista al terminar el
cálculo, antes de generar las salidas. Revisa las cuentas `SIN_TASA` (llave, periodo,
motivo) y decide si entrega el archivo VA sin ellas o corrige las tablas y recalcula.
La solución registra la decisión, quién la tomó y cuántas cuentas quedaron fuera. Es
humano porque entregar una valoración incompleta es una decisión de negocio.

### Salidas

- **Normal → E3:** cuentas `CALCULADA`.
- **Excepción → reporte de control:** cuentas `SIN_TASA`.

## Pendientes de aclarar

- [x] ~~ACLARAR-1~~ Caducidad: se quita (2026-12-14, David)
- [x] ~~ACLARAR-2~~ `2-20`: se replica lo que hace hoy (2026-12-14, David)
- [x] ~~ACLARAR-8~~ Periodo: mes calendario completo (2026-12-14, David)
- [x] ~~ACLARAR-9~~ `2-23`: `SIN_TASA` (2026-12-14, David)
- [x] ~~ACLARAR-12~~ Ninguna fecha corta días (2026-12-14, David)
- [x] ~~ACLARAR-13~~ La tasa no depende de `MAE-TARIFA` (2026-12-14, David)
- [x] ~~ACLARAR-14~~ Equivalencia: se reconstruye desde la muestra (producto de `MAE-CUENTA`, previo = `Y − AD`) (2026-12-14, David)

## Historial de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 0.1 | 2026-12-14 | Versión inicial | AS-IS aprobado |
| 0.2 | 2026-12-14 | Decisiones ACLARAR-1, 2, 4, 6 | Ronda 1 con el dueño |
| 0.3 | 2026-12-14 | Decisiones ACLARAR-8, 9, 10, 12 | Ronda 2 con el dueño |
| 0.4 | 2026-12-14 | ACLARAR-14, 15, 16; registro de control de 113 caracteres sin `VA` | Ronda 3 con el dueño y corrección de lectura |
| 0.5 | 2026-12-14 | ACLARAR-3, 5, 11, 13, 17, 18, 19, 20 | Ronda 4 con el dueño |
| 0.6 | 2026-12-14 | Las tasas EA y NDV se leen del archivo, no se recalculan; ACLARAR-7 | Comprobación contra las 25 hojas |
