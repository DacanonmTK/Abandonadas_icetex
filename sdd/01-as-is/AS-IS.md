---
fase: AS-IS
estado: hecho
version: 0.4
fuentes: [macro.txt, muestra_icetex.xlsx (lectura en streaming), encargo de David Cañon 2026-12-11]
---

# AS-IS — Reliquidación de cuentas abandonadas ICETEX

## Contexto

- Área: Captaciones (BBVA Colombia).
- Las cuentas de ahorro y corrientes inactivas (productos 01 y 02, saldo ≥ 322 UVR,
  inmovilidad ≥ 3 años; `Datos!A4:A9`) se trasladan a ICETEX. Cada mes se reliquida
  su remuneración: interés diario según la tasa vigente del producto-subproducto y del
  saldo, suma del mes, acumulado histórico y un archivo plano de ancho fijo
  (`VA` + entidad + consecutivo).
- Hoy se hace con un libro Excel (copia mensual de `Ctas_Inactivas_Valo_Men_<mm-aaaa>.xlsm`)
  y la macro `Causacion` ("Reliquidador", grabada el 10/08/2015).

## Objetivo del proceso

Entregar cada mes, por cuenta, la remuneración del periodo, la remuneración acumulada y
la tasa EA, en el archivo `VA0101300nnn.TXT`, con un registro de control de totales.

## Actores y canales

| Actor | Rol en el proceso | Interno / externo |
|---|---|---|
| Analista de captaciones | Arma el libro del mes, ejecuta la macro, revisa y genera el TXT | interno |
| Libro Excel + macro `Causacion` | Recalcula cuenta por cuenta y deja el resultado en `Datos` | interno (herramienta) |
| Maestra de cuentas BGDMAE / DTF | Fuente de cuentas (`Datos!A3`) y de la DTF diaria | interno |
| Destino del archivo VA | Recibe el TXT [ACLARAR-15] | por confirmar |

## Frecuencia y volumen

- Frecuencia: mensual (periodo 01/11/2026–30/11/2026 en la muestra, `Datos!AJ4:AJ5`).
- Volumen: **≈425 000 cuentas** en producción (dato de David, 2026-12-14; los puntos
  de control `80012` y `120211` lo corroboran, ver H-03). La muestra trae 988 cuentas
  enmascaradas o ficticias.
- Duración: la muestra tardó 10,7 min para 988 cuentas (`Datos!AH11` = MAX−MIN de
  `AG`), ≈0,65 s por cuenta → **≈77 h para 425 000 cuentas**.

## Proceso paso a paso

| ID | Paso | Quién | Herramienta | Detalle |
|---|---|---|---|---|
| T-01 | Pegar insumo en hoja `Datos` | Analista | Excel | Encabezados en fila 12 (`A12:Y12`), datos desde la fila de `Datos!W1` (13). `Y` = interés acumulado previo. Origen de cada columna [ACLARAR-15] |
| T-02 | Actualizar DTF y hojas de tasas | Analista | Excel | Nueva fila diaria en `DTF`; nueva vigencia en la hoja `prod-subprod` que cambie |
| T-03 | Fijar periodo y consecutivo | Analista | Excel | `Formulas!C2` (fecha inicial, valor tecleado), `Datos!AJ4:AJ5` (fechas del encabezado), `Datos!AJ6` (consecutivo). No están vinculados (H-07) |
| T-04 | Ejecutar macro `Causacion` | Analista | VBA | `macro.txt` |
| G-01 | ¿Hoy ≥ 31/12/2026? | Macro | VBA | `macro.txt:8-11`: `HP = 46387`; si `Date >= HP` muestra "Hay que celebrar este dia!!!" y no calcula |
| S-01 | Reliquidar cuenta por cuenta | Macro | VBA + fórmulas | Por cada fila desde `W1` hasta `C` vacío (tope 500 000): copia valores `Datos!A:Y` → `Formulas!O2`; Excel recalcula; copia valores `Formulas!O3:AU3` → `Datos!A` de esa fila (`macro.txt:15-30`) |
| T-06 | Guardar y marcar punto de control | Macro | VBA | Cada 10 000 filas: `Save`, `Formulas!W3 = ContOpe`, `Formulas!W4 = Now()` (`macro.txt:31-37`) |
| T-07 | Revisar totales y controles | Analista | Excel | `Datos!I11, R11, Y11, AC11:AG11`, `Y4`, `AD5`, `AC9`, `AD9` (§ Controles) |
| T-08 | Generar archivo plano VA | Analista | Excel | Encabezado `Datos!AF12`, detalle `Datos!AF13:AF<n>`; nombre en `Datos!AJ7`. Cómo se pasa a `.TXT` [ACLARAR-15] |

## Inputs

| Insumo | Origen | Formato | Dónde |
|---|---|---|---|
| Cuentas inactivas | Maestra BGDMAE | 25 columnas `Fecha Traslado` … `Interes Acumulado` | `Datos!A13:Y<n>` |
| Interés acumulado previo | Resultado del mes anterior | número | `Datos!Y` |
| DTF diaria | ? | `Fecha`, `DTF EA`, `DTF TA = ROUND(((1+B%)^(-1/4)-1)*-4*100,3)` | hoja `DTF` y libro externo (H-02) |
| Tasas por producto-subproducto | Política de tasas (tarifa 9000, `Datos!I3`) | 26 hojas `1-1` … `2-23` | § Tablas de tasas |
| Periodo, entidad, consecutivo | Analista | `Formulas!C2`, `Datos!AJ1:AJ6` | — |

## Outputs

| Salida | Destino | Formato |
|---|---|---|
| `Datos` con resultado por cuenta | el mismo libro | columnas `Y`, `AA:AG` sobrescritas |
| `VA0101300041.TXT` (en la muestra) | [ACLARAR-15] | 1 registro de control (113 car.) + 1 línea de 75 car. por cuenta |

## Cálculo por cuenta (hoja `Formulas`) — verificado

Mapeo de la macro: `Datos!A:Y` → `Formulas!O2:AM2` (entrada, fila 2) y
`Formulas!O3:AU3` → `Datos!A:AG` (salida, fila 3). Campos que usa el cálculo:
`W` = `MAE-PRODUCTO`, `X` = `MAE-SUBPRODU`, `U` = `MAE-CENTRO-ALTA`, `V` = `MAE-CUENTA`,
`AF` = `MAE-SALDO-DISPUE`, `AL` = fecha de activación, `AM2` = interés acumulado previo.
No se usan: `Fecha Traslado`, `Fecha Reintegro`, `MAE-TARIFA`, `INTERES_EA`, `TASA_EA`
ni las fechas MAE (H-09, H-10).

**Tabla diaria `A2:L31` (30 filas fijas):**

| Col | Fórmula (fila 2) | Significado |
|---|---|---|
| C | `C2` tecleado; `C3 = C2+1` … `C31` | día del periodo |
| A | `IF($AL$2="",C2,IF(C2>$AL$2,"",C2))` | día que causa (corte por activación) |
| B | `$W$2&"-"&$X$2` | llave = hoja de tasas |
| D | `AF2` (luego `D2`) | saldo |
| H | `VLOOKUP(D2,INDIRECT("'"&B2&"'!"&VLOOKUP(C2,INDIRECT("'"&B2&"'!A:B"),2,1)),5,1)` | tasa nominal diaria (col. 5 = `I` "Tasa NDV") |
| F | `IF(AND($W$3=2,$X$3=20),L2, VLOOKUP(…,4,1))` | tasa EA (col. 4 = `H`) |
| K | `VLOOKUP(…,3,1)` | puntos TA (col. 3 = `G` "Tasa Nom") |
| J | `VLOOKUP(C2,[1]DTF!A:C,3,0)` | DTF TA del día, **del libro externo** |
| L | `ROUND((((1-((J2+K2)%/4))^(-4))-1)*100,2)` | EA de DTF TA + puntos |
| I | `ROUND((((1+L2%)^(1/365))-1)*(365*100),4)/365` | nominal diaria variable, base 365 fija |
| E | `IF(A2="",0,IF(AND($W$3=2,$X$3=20),I2,H2))` | tasa diaria aplicada |
| G | `ROUND(E2%*D2,2)` | interés del día |

Búsqueda de tasa (dos `VLOOKUP` aproximados): 1) en `A:B` de la hoja de la llave, la
última vigencia con `Desde ≤ fecha` da un rango (`B`, p. ej. `E7:I7`); 2) en ese rango,
el último tramo con `Desde (E) ≤ saldo`. La columna `F "Hasta"` no se usa.

**Resultado `AM3:BB3`:**

| Celda | Fórmula | Va a `Datos` | Significado |
|---|---|---|---|
| AM3 | `ROUND((AM2+AR3),2)` | `Y` | remuneración acumulada |
| AO3 | `COUNT(A:A)` | `AA` | días que causan |
| AP3 | `IF(ISERROR(VLOOKUP(MAX(A:A),A:F,6,0)),0,VLOOKUP(MAX(A:A),A:F,6,0))` | `AB` | tasa EA del último día |
| AQ3 | `ROUND(AF2,2)` | `AC` | saldo trasladado |
| AR3 | `ROUND(SUM(G2:G1048576),2)` | `AD` | remuneración del periodo |
| AS3 | `ROUND(AQ3*AP3%,2)` | `AE` | interés EA anual (solo para la tasa ponderada) |
| AT3 | `CONCATENATE(AW3,AX3,AY3,AZ3,BA3,BB3)` | `AF` | línea del TXT |
| AU3 | `NOW()` | `AG` | marca de tiempo |
| AW3 | `"0013"&TEXT(U2,"0000")&"000"&V2` | | cuenta (20) |
| AX3 | `IF(W2=1,1,3)` | | tipo de cuenta (1) |
| AY3/AZ3/BA3 | `TEXT(INT(x),"000000000000")&","&TEXT(RIGHT(x*100,2),"00")` con x = `AQ3`/`AR3`/`AM3` | | saldo, remuneración periodo, acumulada (12+3) |
| BB3 | `LEFT(TEXT(AP3,"00,000000"),2)&","&RIGHT(TEXT(AP3,"00,000000"),6)` | | tasa EA (2+7) — depende de la configuración regional (H-04) |

**Registro de control (`Datos!AF12`)** = `AM1…AM10` (sin `VA`, que solo va en el nombre): `01` · `013` ·
`TEXT(AJ4,"ddmmyyyy")` · `TEXT(AJ5,"ddmmyyyy")` · tasa ponderada
`TEXT(AB11,"00,000000")` con `AB11 = AE11/AC11*100` · `SUM(AC)` (20+3) · `SUM(AD)` (20+3)
· `SUM(Y)` (20+3) · `COUNT(AG)` (9) · consecutivo `TEXT(AJ6,"00000")`. Nombre:
`AJ1&AJ2&AJ3&TEXT(AJ6,"00000")&".TXT"`.

### Tablas de tasas

26 hojas `prod-subprod`. Columnas: `A Desde` (fecha de vigencia), `B Rango`
(`IF(A2=A1,B1,ADDRESS(ROW(),5,4)&":"&ADDRESS(ROW()+COUNTIF(A:A,A2)-1,9,4))`), `C Prod`,
`D Subp`, `E Desde` (saldo), `F Hasta`, `G Tasa Nom` (insumo), `H Tasa EA =
ROUND((((1+(G%/m))^m)-1)*100,2)` con `m` = 4, 12, 24 o 365 según la hoja y la fila (H-16), `I Tasa NDV = ROUND((((1+H%)^(1/J))-1)*(J*100),4)/J`,
`J Base` (360, 365 o 366 según hoja y fila). Excepciones: `2-20` (`H` con DTF fija
`$P$1`, `I` base 365) y `2-23` (sin `I`; `I` es la base). Tramos de saldo de 1 a 8 por
vigencia; 3 a 118 vigencias por hoja.

### Prueba de comprensión (no es la prueba de equivalencia)

Un script descartable recalculó las 988 cuentas de la muestra con este modelo
(producto inferido del tipo de cuenta, acumulado previo = `Y − AD`): **0 diferencias**
en `AD`, `Y`, `AB`, `AE` y en los caracteres no enmascarados de `AF`, **siempre que la
tasa del TXT se formatee con configuración regional inglesa** (H-04).

## Hallazgos sobre las hipótesis del encargo

| # | Hipótesis | Resultado | Evidencia |
|---|---|---|---|
| 1 | Hojas `Formulas`, `Datos`, `DTF` y 26 de tasas; encabezados fila 12; inicio `Datos!W1` = 13 | **Confirmada** | `workbook.xml`; `Datos!A12:Y12`; `Datos!W1 = 13` |
| 2 | Macro: recorre hasta `C` vacío, tope 500 000; copia `A:Y`→`O2`; `O3:AU3`→`A`; guarda cada 10 000 | **Confirmada** | `macro.txt:14-37` |
| 3a | Tabla diaria desde `C2`, +1 por día, corte por `AL2`; llave `W&"-"&X` | **Confirmada**, con matices: 30 filas fijas (H-07) y el corte nunca actúa si `AL` es texto (H-08) | `Formulas!A2:C31` |
| 3b | Tasa por `VLOOKUP` aproximado por fecha y saldo; DV, puntos TA, EA | **Confirmada** (col. 5, 3 y 4 del rango) | `Formulas!F2,H2,K2` |
| 3c | `2-20`: DTF TA + puntos → EA → diaria | **Confirmada la fórmula; rama muerta** (H-03) | `Formulas!E2,F2,I2,L2` |
| 3d | `G`, `AR`, `AM`, `AO`, `AP`, `AS`, `AT` | **Confirmada**. `AS` no entra al TXT; alimenta la tasa ponderada del encabezado | `Formulas!G2, AM3:AT3` |
| 4 | Caso de referencia `2-19`: saldo 7404, 30 días, EA 0.8, diario 0.16, periodo 4.8, previo 63.36, final 68.16 | **Confirmada** (y `AS3 = 59.23`) | `Formulas!D2,F2,G2,AM2:AS3` |
| 5a | `HP = 46387` = 31/12/2026 | **Confirmada**: la macro deja de calcular el 31/12/2026, **en 20 días** | `macro.txt:8-11` |
| 5b | Colisión `W3` | **Confirmada y más grave** (H-03) | `Formulas!W3 = 80012`, `Datos!I13:I1000 = 120211` |
| 5c | `J` usa `[1]DTF` externo | **Confirmada**; destino `Ctas_Inactivas_Valo_Men_11-2026.xlsm`; su caché coincide al 100 % con la hoja local (11 131 fechas) | `externalLink1.xml` |
| 5d | `INDIRECT`, `NOW()`, copia fila a fila de ~150 000 | **Confirmada**; ≈0,65 s/cuenta | `Datos!AH11` |
| 5e | Dónde queda el "acumulado por mes" | `Y` (acumulada) y `AD` (periodo). `AX` "Interes Acumulado" y `AY` "MARZO" están vacías y no las usa nada salvo `AX11`/`AC9` [ACLARAR-5] | perfil de `Datos` |

## Observaciones (hallazgos H-nn)

- **H-01 Caducidad.** `If Date >= 46387` → mensaje y fin sin calcular (`macro.txt:10-11`). Desde el 31/12/2026 el proceso actual no corre. [ACLARAR-1]
- **H-02 La DTF del libro externo.** `Formulas!J` lee `[1]DTF!A:C` exacto (`,0`). Si el externo no está abierto, Excel usa la caché. La hoja `DTF` local tiene 22 088 filas con 10 957 fechas duplicadas (mismos valores). [ACLARAR-3]
- **H-03 Colisión del punto de control.** `Range("W3").Value = ContOpe` escribe sobre `Formulas!W3`, que es la copia de `MAE-PRODUCTO` de la fila de salida. Efectos: (a) `AND($W$3=2,$X$3=20)` deja de cumplirse y la llave `2-20` usa `H`/`F` de su hoja, que calculan con una **DTF fija de 6,975 (`2-20!P1`, del 01/08/2019)** y base 365, en lugar de la DTF diaria; (b) desde ese momento `Datos!I` (`MAE-PRODUCTO`) queda con el número de fila del punto de control en todas las cuentas: en la muestra las 988 tienen `120211`. Con `Datos` así, una segunda corrida buscaría la hoja `120211-<sub>` (inexistente). [ACLARAR-2]
- **H-04 Tasa del TXT según configuración regional.** `TEXT(AP3,"00,000000")`: con configuración española da `00,800000`; con inglesa la coma es separador de miles, redondea a entero y da `00,00,001` (0,8) o `00,00,000` (0,01). Las 988 líneas de `Datos!AF` (corrida del 27/11/2026) tienen el formato inglés; `Formulas!AT3` (corrida del 29/11/2026) el español. Igual con `TEXT(AJ4,"ddmmyyyy")`: en español sale `0111yyyy` (literal), como está hoy en `Datos!AM3:AM4` y en el registro de control. [ACLARAR-4]
- **H-05 `2-23` rompe el cálculo.** Su rango es `E:H` (4 columnas) y `Formulas!H` pide la columna 5 → `#REF!` en `E`, `G`, `AR`, `AM` y `AT` para toda cuenta `2-23`. La hoja no tiene tasa diaria; su `I` es la base. La muestra no tiene cuentas `2-23`. [ACLARAR-9]
- **H-06 Fechas de vigencia escritas como texto.** `1-2` filas 278-281: `'1/092022'`; `2-5` filas 128-133: `'31/06/2026'` (fecha inexistente). `VLOOKUP` aproximado las ignora: **las cuentas `2-5` siguen con la vigencia anterior desde julio de 2026**. [ACLARAR-10]
- **H-07 Periodo tecleado en dos lugares y de 30 días fijos.** `Formulas!C2` (46327 = 01/11/2026) y `Datos!AJ4:AJ5` no están vinculados. La tabla tiene 30 filas: un mes de 31 días deja un día sin causar y febrero causa días de marzo, salvo que el analista ajuste filas (no hay rastro de cómo; el libro original tiene una hoja "Check List" que la muestra no trae). [ACLARAR-8]
- **H-08 Corte por fecha de activación inactivo.** `Datos!X` llega como texto (vacío en las 988). En Excel un número nunca es mayor que un texto, así que `C2>$AL$2` es falso y no se corta ningún día aunque `X` traiga una fecha escrita como texto. [ACLARAR-12]
- **H-09 Campos que no intervienen.** `Fecha Traslado` y `Fecha Reintegro` no limitan los días: una cuenta trasladada o reintegrada a mitad de mes causa el periodo completo. `INTERES_EA` y `TASA_EA` del insumo no se usan. [ACLARAR-12]
- **H-10 Tarifa ignorada.** La tasa solo depende de producto-subproducto, fecha y saldo; `MAE-TARIFA` (9000, 9011, 9013, 9015, … en la muestra) no interviene. `Datos!I3` dice que se toma la política de la tarifa 9000. [ACLARAR-13]
- **H-11 Hojas de tasas inconsistentes.** `1-2`: fechas desordenadas y repetidas (2017-01-01 y 2017-04-01 dos veces), 8 rangos `B` escritos como constante (`E22:I25`) y rangos de 8 filas que mezclan dos vigencias; con `VLOOKUP` aproximado sobre datos desordenados el resultado no está garantizado. `1-4`, `1-6`, `1-7`, `1-10`, `1-12`, `1-8`: filas con `Prod-Subp` de otra hoja (p. ej. `1-1` en `1-6` para 2026); el cálculo no mira `C/D` y las aplica igual. `2-5`: tramos `E = F_anterior + 1` (saldos con centavos entre tramos caen al tramo inferior). [ACLARAR-11, 17]
- **H-12 Sin reproceso seguro.** La salida sobrescribe la entrada (`Y` y `I`). Correr dos veces la macro sobre el mismo `Datos` suma dos veces el periodo. Tampoco hay registro de qué insumo se usó. [ACLARAR-16]
- **H-13 Fin silencioso.** La macro para en la primera fila con `CONTRATO` vacío; las cuentas siguientes no se calculan y no se avisa. Tope fijo de 500 000 filas.
- **H-14 Controles manuales.** `Y4 = Y5 + AD11` (con `Y5` tecleado), `AD5 = AD7 − AD11`, `AC9 = Y11 − AX11`, `AD9 = AC10 − AC11`, `Y1`, `Y2` constantes; los totales del registro de control usan `SUBTOTAL(9,…)` para la tasa ponderada (excluye filas filtradas) y `SUM` para el resto; rangos fijos `AG13:AG139389`, `AX13:AX313733`. [ACLARAR-18]
- **H-16 Capitalización distinta por fila.** `<llave>!H` usa `m` = 4 (`2-2`), 12, 24 o 365
  períodos escritos dentro de cada fórmula; `1-4`, `1-6`, `1-7` y `1-10` mezclan varios en la
  misma hoja. La versión 0.3 de este documento decía que siempre era 12. El cálculo lee el
  valor ya calculado (`Formulas!F2`, `H2`), así que replicarlo no exige conocer `m`.
- **H-15 Muestra enmascarada.** `CONTRATO` y la línea `AF` tienen `*`; la prueba de equivalencia del TXT solo puede comparar los caracteres no enmascarados. **En producción las cuentas vienen solo con dígitos, sin `*`** (David, 2026-12-14): el `*` es artefacto de la muestra, no un caso que la herramienta deba aceptar. `MAE-PRODUCTO` está perdido (H-03) y el acumulado previo no está (fue sobrescrito). [ACLARAR-14]

## Mejoras propuestas

| ID | Sobre | Mejora | Por qué |
|---|---|---|---|
| M-01 | T-01 | Cargar el insumo con validación previa (fila, campo, valor, regla, qué hacer) | hoy un dato malo se descubre como `#REF!` o no se descubre (H-05, H-13) |
| M-02 | T-03 | Un solo dato de periodo del que salen días, fechas del encabezado y nombre | dos lugares sin vínculo y 30 días fijos (H-07) |
| M-03 | G-01 | Quitar la fecha de caducidad, con decisión del dueño | el proceso se detiene el 31/12/2026 (H-01) |
| M-04 | S-01 | Cálculo masivo en memoria, sin copiar fila a fila | ≈77 h para 425 000 cuentas |
| M-05 | T-06 | Punto de control que no pise datos; entrada y salida separadas | H-03, H-12 |
| M-06 | T-08 | TXT generado por la herramienta, sin depender de la configuración regional | H-04 |
| M-07 | T-07 | Resumen y controles automáticos (totales, por producto-subproducto y por mes) | controles tecleados (H-14) |
| M-08 | T-02 | Validar las tablas de tasas al cargarlas (fechas, orden, rangos, columnas) | H-05, H-06, H-11 |

## Diagrama

![AS-IS](diagramas/Reliquidador_ICETEX_ASIS.png)

Archivo para Bizagi: `diagramas/Reliquidador_ICETEX_ASIS.bpmn`

```mermaid
flowchart LR
    %% Generado por el plugin sdd desde el modelo; no editar a mano
    classDef evento fill:#FFFFFF,stroke:#006EC9,stroke-width:2px,color:#001B2D;
    classDef fin fill:#FFFFFF,stroke:#003866,stroke-width:4px,color:#001B2D;
    classDef tarea fill:#EAF3FC,stroke:#006EC9,stroke-width:2px,color:#001B2D;
    classDef decision fill:#FFFFFF,stroke:#005AA3,stroke-width:2px,color:#003866;
    classDef datos fill:#DDE9F6,stroke:#005AA3,stroke-width:1.5px,color:#003866;
    classDef externo fill:#F2F5F8,stroke:#7A8794,stroke-width:1.5px,stroke-dasharray:5 3,color:#003866;
    classDef mejora fill:#FFFFFF,stroke:#F14F44,stroke-width:2px,color:#424242;
    classDef error fill:#FFFFFF,stroke:#F14F44,stroke-width:2px,color:#F14F44;
    fuente[["Maestra de cuentas<br>BGDMAE y DTF"]]:::externo
    destino[["Destino del archivo VA<br>(por confirmar)"]]:::externo
    subgraph carril_analista["Analista de captaciones"]
        inicio(["Inicio de mes"]):::evento
        T_01["Pegar insumo en hoja<br>Datos"]:::tarea
        T_02["Actualizar DTF y hojas<br>de tasas"]:::tarea
        T_03["Fijar periodo y<br>consecutivo"]:::tarea
        T_04["Ejecutar macro<br>Causacion"]:::tarea
        T_07["Revisar totales y<br>controles"]:::tarea
        T_08["Generar archivo plano<br>VA"]:::tarea
        fin(["Fin: archivo VA<br>entregado"]):::fin
    end
    subgraph carril_macro["Libro Excel con macro Causacion"]
        G_01{"¿Hoy es 31/12/2026 o<br>después?"}:::decision
        S_01["Reliquidar cuenta por<br>cuenta ⊞"]:::tarea
        T_06["Guardar y marcar punto<br>de control"]:::tarea
        G_02{"¿Quedan cuentas?"}:::decision
        fin2(["Fin: macro no calcula"]):::fin
    end
    D_01[/"Hoja Datos (insumo)"/]:::datos
    D_02[/"Hojas DTF y 26 hojas<br>de tasas"/]:::datos
    D_03[/"Hoja Datos (resultado)"/]:::datos
    D_04[/"VA0101300nnn.TXT"/]:::datos
    M_01{{"M-01: Cargar insumo con<br>validación previa"}}:::mejora
    M_02{{"M-02: Un solo dato de<br>periodo"}}:::mejora
    M_03{{"M-03: Quitar fecha de<br>caducidad (ACLARAR)"}}:::mejora
    M_04{{"M-04: Cálculo masivo sin<br>copiar fila a fila"}}:::mejora
    M_05{{"M-05: Punto de control sin<br>pisar datos"}}:::mejora
    M_06{{"M-06: TXT generado por la<br>herramienta"}}:::mejora
    M_07{{"M-07: Resumen y controles<br>automáticos"}}:::mejora

    inicio --> T_01
    T_01 --> T_02
    T_02 --> T_03
    T_03 --> T_04
    T_04 --> G_01
    G_01 -- "No" --> S_01
    G_01 -- "Sí" --> fin2
    S_01 --> T_06
    T_06 --> G_02
    G_02 -- "Sí" --> S_01
    G_02 -- "No" --> T_07
    T_07 --> T_08
    T_08 --> fin
    D_01 -.-> T_01
    D_02 -.-> T_02
    S_01 -.-> D_03
    T_08 -.-> D_04
    fuente -. "Cuentas inactivas e interés<br>acumulado previo" .-> T_01
    fuente -. "DTF diaria y políticas de<br>tasas" .-> T_02
    T_08 -. "Archivo VA0101300nnn.TXT" .-> destino
    T_01 -.- M_01
    T_03 -.- M_02
    G_01 -.- M_03
    S_01 -.- M_04
    T_06 -.- M_05
    T_08 -.- M_06
    T_07 -.- M_07
```

## Pendientes de mapeo

Todas las responde David Cañon (dueño del proceso). Se trasladan a la spec; las que
deciden qué replicar se resuelven en Aclarar.

- [x] [ACLARAR-1] (resuelto, ver spec) Corte del 31/12/2026: ¿la herramienta lo replica, lo quita, o lo cambia por otra fecha? (H-01)
- [x] [ACLARAR-2] (resuelto, ver spec) Colisión de `W3`: hoy `2-20` usa la DTF fija de 2019 y `MAE-PRODUCTO` se pierde. ¿Se replica lo que hace hoy o lo que pretendía la fórmula (DTF diaria)? (H-03)
- [x] [ACLARAR-3] (resuelto, ver spec) Origen de la DTF: ¿hoja local, libro externo o archivo que cargue el analista? (H-02)
- [x] [ACLARAR-4] (resuelto, ver spec) Formato de la tasa EA en el TXT y de las fechas del registro de control: ¿`00,800000` y `01112026` (lo que pide el layout) o lo que salió en la corrida de producción (`00,00,001`, `0111yyyy`)? ¿Hay un layout oficial del archivo VA? (H-04)
- [x] [ACLARAR-5] (resuelto, ver spec) "Acumulado por mes": ¿basta `AD` (periodo) + `Y` (acumulada), o se espera un histórico mes a mes? ¿Qué son `AX` "Interes Acumulado" y `AY` "MARZO"?
- [x] [ACLARAR-6] (resuelto, ver spec) Dónde viven las tablas de tasas y la DTF en la herramienta nueva (archivo externo que el analista actualiza o código embebido); los umbrales no van en `config.ini`.
- [x] [ACLARAR-7] (resuelto, ver spec) Idioma de la documentación técnica: el global dice inglés; OPS la escribe en español.
- [x] [ACLARAR-8] (resuelto, ver spec) Periodo: ¿siempre mes calendario completo? ¿Cómo se ajusta hoy la tabla de 30 filas en meses de 31 días y en febrero? ¿Se puede compartir la hoja "Check List" del libro original? (H-07)
- [x] [ACLARAR-9] (resuelto, ver spec) `2-23`: ¿existen cuentas `2-23` en producción? ¿Qué tasa diaria debe usar? (H-05)
- [x] [ACLARAR-10] (resuelto, ver spec) Vigencias con fecha texto (`1/092022`, `31/06/2026`): ¿qué fecha debía ser y desde cuándo aplica? (H-06)
- [x] [ACLARAR-11] (resuelto, ver spec) Hoja `1-2` desordenada y con rangos constantes: ¿se valida la tabla o se replica el resultado de Excel? (H-11)
- [x] [ACLARAR-12] (resuelto, ver spec) Fecha de activación, traslado y reintegro: ¿deben cortar los días de causación? Hoy ninguna lo hace en la práctica. ¿En qué formato llega `X`? (H-08, H-09)
- [x] [ACLARAR-13] (resuelto, ver spec) ¿La tasa es siempre la de la tarifa 9000, sin importar `MAE-TARIFA`? (H-10)
- [x] [ACLARAR-14] (resuelto, ver spec) Para la prueba de equivalencia: ¿hay una copia enmascarada del insumo **antes** de correr la macro (con `MAE-PRODUCTO` y el acumulado previo) y una salida sin enmascarar el TXT? Si no, se reconstruye producto desde el tipo de cuenta (`1` → 1, `3` → 2) y el previo como `Y − AD`. (H-15)
- [x] [ACLARAR-15] (resuelto, ver spec) Insumo y salida: ¿de dónde sale cada columna de `Datos` (consulta, archivo)? ¿Cómo se pasa hoy `AF12:AF<n>` a `.TXT` (codificación, fin de línea), a quién se envía y de dónde sale el consecutivo `AJ6`?
- [x] [ACLARAR-16] (resuelto, ver spec) ¿El acumulado previo del mes siguiente es la `Y` del resultado de este mes? (H-12)
- [x] [ACLARAR-17] (resuelto, ver spec) Filas de una hoja con `Prod-Subp` de otra (p. ej. `1-1` dentro de `1-6`): ¿intencional? (H-11)
- [x] [ACLARAR-18] (resuelto, ver spec) Controles de T-07: ¿qué son `Y1`, `Y2`, `Y5`? ¿La tasa ponderada debe usar todas las cuentas (`SUBTOTAL` hoy excluye filas filtradas)? (H-14)
