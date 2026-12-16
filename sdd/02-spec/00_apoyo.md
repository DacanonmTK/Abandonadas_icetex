---
documento: apoyo
estado: aprobado
version: 0.8
---

# Documento de apoyo — Reliquidación de cuentas abandonadas ICETEX

## 1. Cómo leer esta especificación

- Una spec por etapa (`E<n>_<nombre>.md`); cada etapa se divide en módulos.
- IDs: `RG-nnn` reglas generales · `R-e.m.n` reglas de módulo · `ESC-e.m.n`
  escenarios (criterios de aceptación) · `C-nn` controles humanos · `[ACLARAR-n]`
  preguntas abiertas (numeración continua con el AS-IS).
- Estados en MAYÚSCULAS (`VALIDA`, `RECHAZADA`, `CALCULADA`).
- Cada regla de cálculo cita su **origen legacy**: celda, fórmula u hoja de
  `muestra_icetex.xlsx`, o línea de `macro.txt`. La regla de oro del proyecto
  aplica a todas: el resultado debe ser el mismo que produce hoy el libro.
- Cuando una regla depende de un `[ACLARAR-n]`, se escribe el **comportamiento
  actual** y se marca la pregunta; no se adopta otra opción hasta que el dueño
  decida.

## 2. Etapas

| Etapa | Agrupa (AS-IS) | Razón de la agrupación | Spec |
|---|---|---|---|
| E1 — Carga y validación | T-01, T-02, T-03 | Todo lo que el analista entrega antes de calcular: cuentas, tasas y periodo. Comparten el control de "insumo listo" | `E1_carga_validacion.md` |
| E2 — Cálculo de la remuneración | T-04, G-01, S-01, T-06 | La reliquidación por cuenta y sus reglas exactas; comparten las tablas de tasas y el periodo | `E2_calculo.md` |
| E3 — Salidas y control | T-07, T-08 | Archivo VA, registro de control, resumen y reporte; comparten los totales | `E3_salidas.md` |

## 3. Cobertura del AS-IS

| AS-IS | Qué es | Cubierto en | O descartado porque |
|---|---|---|---|
| T-01 | Pegar insumo en hoja `Datos` | E1 · Módulo 1 | |
| T-02 | Actualizar DTF y hojas de tasas | E1 · Módulo 2 (la DTF diaria no se pide, ACLARAR-3) | |
| T-03 | Fijar periodo y consecutivo | E1 · Módulo 3 | |
| T-04 | Ejecutar macro | E2 · Módulo 1 | |
| G-01 | Caducidad 31/12/2026 | E2 · R-2.1.2 | Se quita (ACLARAR-1) |
| S-01 | Reliquidar cuenta por cuenta | E2 · Módulos 2–4 | |
| T-06 | Guardar y punto de control | E2 · R-2.1.4 | El punto de control que pisaba `Formulas!W3` no se replica como mecanismo; su efecto sobre el cálculo se replica según ACLARAR-2 (R-2.3.4) |
| T-07 | Revisar totales y controles | E3 · Módulo 3, C-03 | |
| T-08 | Generar archivo plano VA | E3 · Módulos 1–2 | |
| M-01 | Cargar insumo con validación previa | E1 · Módulo 1 | |
| M-02 | Un solo dato de periodo | E1 · Módulo 3 | |
| M-03 | Quitar fecha de caducidad | E2 · R-2.1.2 | |
| M-04 | Cálculo masivo sin copiar fila a fila | RG-008 | |
| M-05 | Punto de control sin pisar datos | RG-006 | |
| M-06 | TXT generado por la solución | E3 · Módulo 1 | |
| M-07 | Resumen y controles automáticos | E3 · Módulo 3 | |
| M-08 | Validar las tablas de tasas | E1 · Módulo 2 | |

## 4. Glosario

| Término | Significado |
|---|---|
| Cuenta | Una fila del insumo: una cuenta inactiva trasladada a ICETEX |
| Llave | `MAE-PRODUCTO` & "-" & `MAE-SUBPRODU` (p. ej. `2-19`); identifica la tabla de tasas (`Formulas!B2`) |
| Periodo | Mes calendario completo que se reliquida (ACLARAR-8) |
| Día que causa | Día del periodo que genera interés (`Formulas!A`) |
| Vigencia | Bloque de una tabla de tasas que aplica desde una fecha (`<llave>!A Desde`) |
| Tramo | Fila de una vigencia que aplica desde un saldo (`<llave>!E Desde`) |
| Tasa nominal (`Tasa Nom`) | Tasa que se teclea en la tabla (`<llave>!G`); en `2-20` son los puntos sobre la DTF |
| Tasa EA | Tasa efectiva anual (`<llave>!H`) |
| Tasa NDV | Tasa nominal diaria vencida (`<llave>!I`), la que genera el interés diario |
| Base | Días del año de la tasa (`<llave>!J`: 360, 365 o 366) |
| DTF EA / DTF TA | DTF diaria efectiva anual y su equivalente trimestre anticipado (hoja `DTF`) |
| Interés del día | `ROUND(tasa NDV % × saldo, 2)` |
| Remuneración del periodo | Suma de los intereses del día (`Formulas!AR3`) |
| Remuneración acumulada | Acumulado previo + remuneración del periodo (`Formulas!AM3`) |
| Interés EA | Saldo × tasa EA, anual; solo alimenta la tasa ponderada (`Formulas!AS3`) |
| Proceso | `ABANDONADAS` o `INACTIVAS`: mismo insumo y mismo cálculo; cambia solo la forma del archivo plano (RG-012) |
| Archivo VA | Archivo plano de ancho fijo: `VA0101300nnn.TXT` (abandonadas) o `VI0101300nnn.TXT` (inactivas) |
| Registro de control | Primera línea del archivo VA (`Datos!AF12`) |
| Consecutivo | Número de secuencia de valoración (`Datos!AJ6`), 5 dígitos en el nombre; propio de cada proceso y digitado por el analista |
| Corrida | Una ejecución completa: carga, validación, cálculo y salidas |

## 5. Nomenclaturas

### Estados

| Estado | Significa | Etapa |
|---|---|---|
| `VALIDA` | La cuenta pasó todas las validaciones del insumo | E1 |
| `RECHAZADA` | La cuenta falló una validación; se lista con su motivo y no entra al cálculo | E1 |
| `CALCULADA` | La cuenta tiene remuneración, acumulado, tasa y línea VA | E2 |
| `SIN_TASA` | No existe vigencia o tramo para la cuenta en el periodo; no entra al archivo VA | E2 |
| `INSUMO_LISTO` | Cuentas, tasas y periodo válidos; se puede calcular | E1 |
| `INSUMO_BLOQUEADO` | Falta o es inválido un insumo general (no una cuenta) | E1 |
| `CORRIDA_TERMINADA` | Archivo VA y reporte generados | E3 |
| `CORRIDA_FALLIDA` | Una falla de sistema detuvo la corrida | E1–E3 |

### Catálogos

| Catálogo | Valores |
|---|---|
| `MAE-PRODUCTO` | `1` corriente · `2` ahorros; es el primer dígito de `MAE-CUENTA` (`Datos!A7`, ACLARAR-14) |
| Llaves con tabla de tasas | `1-1` `1-2` `1-3` `1-4` `1-6` `1-7` `1-8` `1-10` `1-12` `2-1` `2-2` `2-3` `2-4` `2-5` `2-7` `2-11` `2-12` `2-13` `2-14` `2-16` `2-17` `2-18` `2-19` `2-20` `2-23` (25 hojas en la muestra) |
| Tipo de cuenta (archivo VA) | `1` si `MAE-PRODUCTO` = 1; `3` en otro caso (`Formulas!AX3`) |
| Base de días | `360` · `365` · `366` |
| Constantes del archivo VA | Valoración `VA` (solo en el nombre) · Tipo entidad `01` · Código entidad `013` · Prefijo de cuenta `0013` (`Datos!AJ1:AJ3`, `Formulas!AW3`) |
| Variante INACTIVAS | Valoración `VI` · mismos tipo y código de entidad · cuenta sin el prefijo `00` (`13…`, 18 posiciones) · punto decimal · fechas `aaaammdd` (E3 · R-3.2.7) |

## 6. Reglas generales

| ID | Regla | Por qué |
|---|---|---|
| RG-001 | Mismos insumos → mismos resultados que el libro actual en remuneración del periodo, acumulada, tasa EA, interés EA y archivo VA, salvo lo que el dueño decida distinto en un `[ACLARAR-n]` | Regla de oro del proyecto |
| RG-002 | Todo redondeo es el de Excel: a la cifra indicada, mitad hacia afuera (0,005 → 0,01), sobre el mismo valor intermedio que calcula Excel, en el mismo orden | Equivalencia exacta; un redondeo distinto cambia centavos |
| RG-003 | Una cuenta inválida no detiene la corrida: se marca `RECHAZADA` o `SIN_TASA`, se lista con fila, campo, valor, regla y qué hacer, y la corrida sigue | Un ítem malo no tumba el proceso |
| RG-004 | Una falla de sistema (archivo inaccesible, sin espacio, archivo abierto por otro) detiene la corrida con un mensaje en español que dice qué hacer; nunca deja un archivo VA a medias con nombre final | El archivo VA se entrega completo o no se entrega |
| RG-005 | Cada corrida deja un registro con fecha y hora de inicio y fin, usuario del equipo, periodo, consecutivo, nombre y huella de cada insumo, conteos por estado, totales y salidas generadas. El registro no incluye registros completos de cuentas | Trazabilidad y auditoría |
| RG-006 | La solución nunca modifica los insumos: el resultado se escribe en salidas nuevas. Repetir una corrida con los mismos insumos da el mismo resultado | El libro hoy sobrescribe `Y` e `I` y un reproceso suma dos veces (H-12) |
| RG-007 | Mensajes al analista en español, orientados a qué hacer; el detalle técnico va al registro | Usuarios no técnicos |
| RG-008 | La solución procesa ≈425 000 cuentas en una corrida y muestra señales de vida: etapa en curso, hora de inicio de cada etapa, cuentas procesadas y tiempo total | Volumen real; hoy toma ≈77 h |
| RG-009 | Los datos no salen del equipo del analista | Datos de clientes del banco |
| RG-010 | Los nombres de campo del banco se usan literalmente (`MAE-PRODUCTO`, `MAE-SALDO-DISPUE`, …) en mensajes, reportes y documentos | Trazabilidad con la fuente |
| RG-011 | Los valores que definen el cálculo (tasas, vigencias, tramos, bases, constantes del archivo VA) nunca van en la configuración de rutas | Una configuración no puede cambiar el resultado |
| RG-012 | El proceso (`ABANDONADAS` o `INACTIVAS`) solo cambia la forma del archivo plano de E3 (nombre, separador decimal, formato de fechas y cuenta de 18) y el consecutivo, que es propio de cada proceso. Insumo, validaciones, tasas y cálculo son los mismos | Misma lógica de negocio; no se duplican reglas (ACLARAR-27) |

## 7. Pendientes de aclarar

Los ACLARAR-1 a 18 vienen del AS-IS (`sdd/01-as-is/AS-IS.md`); 19 y 20 son nuevos.
Cada etapa indica cuáles la afectan.

- [x] ~~ACLARAR-1~~ Caducidad: se quita (2026-12-14)
- [x] ~~ACLARAR-2~~ `2-20`: lo que hace hoy (2026-12-14)
- [x] ~~ACLARAR-3~~ DTF diaria: no se pide (2026-12-14, David)
- [x] ~~ACLARAR-4~~ Formato del archivo VA: el del layout (2026-12-14)
- [x] ~~ACLARAR-5~~ Mes calculado y acumulada total (2026-12-14, David)
- [x] ~~ACLARAR-6~~ Tasas: archivo que carga el analista (2026-12-14)
- [x] ~~ACLARAR-7~~ Documentación técnica en español (2026-12-14, David)
- [x] ~~ACLARAR-8~~ Periodo: mes calendario (2026-12-14)
- [x] ~~ACLARAR-9~~ `2-23`: `SIN_TASA` (2026-12-14)
- [x] ~~ACLARAR-10~~ Vigencia inválida: bloquea la tabla (2026-12-14)
- [x] ~~ACLARAR-11~~ Vigencias antiguas desordenadas: aviso (2026-12-14, David)
- [x] ~~ACLARAR-12~~ Ninguna fecha corta días (2026-12-14)
- [x] ~~ACLARAR-13~~ Tasa sin depender de la tarifa (2026-12-14, David)
- [x] ~~ACLARAR-14~~ Equivalencia: se reconstruye desde la muestra (2026-12-14, David)
- [x] ~~ACLARAR-15~~ Insumo manual; TXT CRLF/ANSI; consecutivo digitado (2026-12-14, David)
- [x] ~~ACLARAR-16~~ Acumulado previo del mes anterior (2026-12-14, David)
- [x] ~~ACLARAR-17~~ Filas de otra llave: como hoy (2026-12-14, David)
- [x] ~~ACLARAR-18~~ Ponderada sobre todas las cuentas (2026-12-14, David)
- [x] ~~ACLARAR-19~~ Validaciones V-01 a V-10 (2026-12-14, David)
- [x] ~~ACLARAR-20~~ Cuentas únicas (2026-12-14, David)
- [x] ~~ACLARAR-21~~ Cuadre que no cierra: se puede confirmar C-03; la diferencia queda en el registro (2026-12-15, David)
- [x] ~~ACLARAR-22~~ Σ saldo 0: tasa ponderada `00,000000` (2026-12-15, David)
- [x] ~~ACLARAR-23~~ Tasa EA ≥ 100: se detiene la corrida con mensaje (2026-12-15, David)
- [x] ~~ACLARAR-24~~ También se aceptan `.xlsb` (2026-12-15, David)
- [x] ~~ACLARAR-25~~ Hoja `Datos`, o la primera si no existe (2026-12-15, David)
- [x] ~~ACLARAR-26~~ Archivo de tasas sin ningún valor calculado: se bloquea todo el archivo (2026-12-15, David)
- [x] ~~ACLARAR-27~~ Proceso INACTIVAS: nombre `VI`, punto decimal, fechas `aaaammdd`, cuenta de 18; consecutivo propio; sin archivo de muestra de inactivas (2026-12-15, David)
- [x] ~~ACLARAR-28~~ Aviso si `CONTRATO` no mide 20 (abandonadas) o 18 (inactivas) (2026-12-15, David)

## Historial de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 0.1 | 2026-12-14 | Versión inicial | AS-IS aprobado |
| 0.2 | 2026-12-14 | Decisiones ACLARAR-1, 2, 4, 6 | Ronda 1 con el dueño |
| 0.3 | 2026-12-14 | Decisiones ACLARAR-8, 9, 10, 12 | Ronda 2 con el dueño |
| 0.4 | 2026-12-14 | ACLARAR-14, 15, 16; registro de control de 113 caracteres sin `VA` | Ronda 3 con el dueño y corrección de lectura |
| 0.5 | 2026-12-14 | ACLARAR-3, 5, 11, 13, 17, 18, 19, 20 | Ronda 4 con el dueño |
| 0.6 | 2026-12-14 | Las tasas EA y NDV se leen del archivo, no se recalculan; ACLARAR-7 | Comprobación contra las 25 hojas |
| 0.7 | 2026-12-15 | ACLARAR-21 a 26 (decisiones D-1 a D-6 de la implementación) | Verificación |
| 0.8 | 2026-12-15 | RG-012, glosario y catálogo del proceso INACTIVAS; ACLARAR-27 | Nuevo proceso con otra salida |
