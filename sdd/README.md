# Estado SDD — Reliquidador de cuentas abandonadas ICETEX

| # | Fase | Artefacto | Estado |
|---|---|---|---|
| 0 | Constitución | `CLAUDE.md` | hecho (dueño: David Cañon) |
| 1 | AS-IS | `sdd/01-as-is/AS-IS.md` | hecho — aprobado por David (2026-12-14); 18 ACLARAR pasan a la spec |
| 1b | PRE-TO-BE (opcional) | `sdd/01-as-is/pre-to-be/` | no aplica |
| 2 | Especificar | `sdd/02-spec/` | hecho — `00_apoyo.md`, `E1_carga_validacion.md`, `E2_calculo.md`, `E3_salidas.md` (0.6) |
| 3 | Aclarar | `sdd/02-spec/` | hecho — 26 de 26 resueltas; specs aprobadas (00_apoyo, E1, E3 en 0.7; E2 sigue en 0.6, sin cambios) (2026-12-15) |
| 4 | Planear + TO-BE | `sdd/03-plan/` | hecho — plan 0.1 y TO-BE 0.1 aprobados por David (2026-12-15) |
| 5 | Tareas | `sdd/04-tareas/tareas.md` | hecho — 41 tareas (1.0), cobertura sin huecos; aprobadas por David (2026-12-15) |
| 6 | Implementar | código y pruebas | en revisión — 41 de 41 tareas; pruebas en verde, incluida la equivalencia con la muestra (988 cuentas, 0 diferencias); pyflakes limpio; solo quedan las mediciones del cliente y la confirmación de D-1 a D-6 |
| 7 | Verificar | `sdd/05-verificacion/REPORTE.md` | hecho — **conforme** (2026-12-15): 149 pruebas en verde, 0 huecos; solo queda B-2 (pruebas en el equipo del cliente) |
| 8 | Documentar | `docs/` | hecho (2026-12-15) — `MANUAL_USUARIO.md` y `DOCUMENTACION_TECNICA.md` 1.0.0 con sus PDF en `docs/pdf/`; capturas en `docs/img/` |

Estados: `pendiente` · `en curso` · `en revisión` · `hecho` · `no aplica`.

## Cambio en curso — proceso INACTIVAS (ACLARAR-27)

Cambio de regla sobre un proyecto ya verificado: la spec va primero y el código después, con aprobación de David en cada puerta.

| Paso | Estado |
|---|---|
| Spec (`00_apoyo`, `E1`, `E3`, versión 0.8) | hecho — aprobada por David (2026-12-15) |
| Plan y tareas (`plan.md`, `tareas.md`) | hecho — TAR-045 a TAR-049 |
| Código y pruebas (`plano_va.py`, `periodo.py`, pantalla, `ejecucion.py`) | hecho — 171 pruebas en verde y pyflakes limpio; las 3 pruebas con la muestra se omiten porque `muestra_icetex.xlsx` está abierta en Excel |
| Documentación (`docs/`) | hecho — Markdown y PDF regenerados (2026-12-15); paquete `dist/Reliquidador_ICETEX_v1.1.0.zip`; el recorrido de la pantalla en Edge sigue pendiente |
| Verificación (`/sdd:verificar`) y `PRUEBAS_EN_CLIENTE.txt` | pendiente |

Nota: el legacy es un libro Excel + macro VBA (`macro.txt`, `muestra_icetex.xlsx`).
El AS-IS documenta su comportamiento exacto (celdas y fórmulas), incluidas sus anomalías.

## Pendientes de la implementación (fase 6)

Ninguno cambia un resultado aprobado.

| # | Pendiente | Dónde | Qué se necesita |
|---|---|---|---|
| I-1 | ~~Nombres literales de 8 columnas~~ Resuelto (2026-12-15): leídos de `Datos!A12:Y12` de la muestra | — | — |
| I-2 | ~~Equivalencia con la muestra~~ Resuelto (2026-12-15): 988 cuentas, 0 diferencias en `AD`, `Y`, `AB`, `AE` y en las líneas de `Datos!AF` | `tests/test_equivalencia.py` | — |
| I-3 | ~~Layout del archivo de tasas~~ Confirmado con la muestra: encabezado en la fila 1, columnas `A`…`J` como se asumió; `2-23` trae `Base` en la `I` | — | — |
| I-4 | Mediciones del equipo del cliente (EDR, Edge, tiempos y memoria de 425 000 cuentas, tamaño del insumo del mes siguiente) | `PRUEBAS_EN_CLIENTE.txt` | Equipo del cliente |

## Pendientes de aclarar

Detalle y evidencia en `sdd/01-as-is/AS-IS.md` (§ Observaciones y § Pendientes de mapeo).

| ID | Pregunta | Fase | Responde |
|---|---|---|---|

## Decisiones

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
| 2026-12-15 | Spec aprobada con ACLARAR-21 a 26 (`00_apoyo`, `E1`, `E3` versión 0.7; `E2` sin cambios en 0.6) | David |
| 2026-12-15 | ACLARAR-27: nuevo proceso INACTIVAS con el mismo insumo y cálculo. Solo cambia la salida: nombre `VI01013` + consecutivo de 5 dígitos (`VI0101300040.TXT`), punto decimal en todo el archivo, fechas del registro de control `aaaammdd`, detalle sin los 2 ceros iniciales (cuenta de 18, línea de 73) | David |
| 2026-12-15 | ACLARAR-27: el proceso se elige con un selector; cada proceso lleva su consecutivo (abandonadas ≈102, inactivas ≈40) y lo digita el analista | David |
| 2026-12-15 | ACLARAR-27: no hay archivo de inactivas para comparar; se valida contra la muestra de abandonadas. La cuenta se sigue armando de `MAE-CENTRO-ALTA` + `MAE-CUENTA`; que `CONTRATO` coincida (20 u 18 posiciones) lo garantiza el analista | David |
| 2026-12-15 | ACLARAR-28: aviso (no bloqueo) en la revisión del insumo si `CONTRATO` no mide 20 en abandonadas o 18 en inactivas; E1 en 0.9 | David |
| 2026-12-15 | ACLARAR-27 (a confirmar al aprobar la spec): el proceso es obligatorio y sin valor por defecto; el consecutivo no se guarda ni se propone | Claude |
