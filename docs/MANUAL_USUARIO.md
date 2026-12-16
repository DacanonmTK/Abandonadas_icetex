---
titulo: Reliquidador de cuentas abandonadas ICETEX
subtitulo: Guía operativa para el analista de Captaciones
tipo: Manual de usuario
proyecto: Reliquidador de cuentas abandonadas ICETEX
propietario: David Cañon
version: Versión 1.1.0
fecha: Diciembre 2026
clasificacion: Uso interno
---

# Reliquidador de cuentas abandonadas ICETEX

## 1. ¿Qué hace la herramienta?

El Reliquidador calcula cada mes la remuneración de las cuentas abandonadas e inactivas que se trasladaron a ICETEX. Los dos procesos usan el mismo Excel de cuentas, las mismas tasas y el mismo cálculo; solo cambia la forma del archivo plano para el banco. Reemplaza el libro de Excel con la macro `Causacion`: usted carga el Excel de cuentas y el archivo de tasas, la herramienta calcula, y usted descarga el archivo plano para el banco. Trabaja en su equipo y los datos no salen de él.

| Recibe | Entrega |
|---|---|
| El Excel de cuentas del mes (25 columnas) y el archivo de tasas | El archivo plano para el banco (`VA0101300nnn.TXT` en abandonadas, `VI0101300nnn.TXT` en inactivas), el reporte de control en Excel y el insumo para el mes siguiente |

![Proceso](../sdd/03-plan/to-be/diagramas/Reliquidador_ICETEX_TOBE.png)

*Figura 1: cómo funciona el proceso con la herramienta. Usted decide en tres puntos: C-01, C-02 y C-03.*

La herramienta calcula lo mismo que el libro anterior: en una prueba con 988 cuentas de la muestra no hubo ninguna diferencia en la remuneración, el acumulado, la tasa ni las líneas del archivo. Con unas 425 000 cuentas el cálculo corre en segundo plano y usted ve el avance.

## 2. Antes de empezar

- Equipo con Windows, **Python 3.15 o 3.13 de 64 bits** (se pide a TI desde el Software Center) y Microsoft Edge.
- No necesita internet ni permisos de administrador.
- Espacio: unos 2 GB libres de memoria y 2 GB de disco por corrida.
- Tenga a mano:
  - el **Excel de cuentas** del mes (ver abajo);
  - el **archivo de tasas** actualizado, guardado con Excel;
  - el **proceso** (abandonadas o inactivas) y el número de **consecutivo** de la valoración (de 1 a 99 999). Cada proceso lleva su propio consecutivo y lo decide usted.

**El Excel de cuentas.** Es el libro que usted arma, con una hoja llamada `Datos` (si no existe, se lee la primera hoja). Los encabezados deben ser exactamente estos 25, en este orden, y empezar con `Fecha Traslado` en la columna A:

`Fecha Traslado`, `Fecha Reintegro`, `CONTRATO`, `ID_TITULAR`, `GRUPO`, `SUBGRUPO`, `MAE-CENTRO-ALTA`, `MAE-CUENTA`, `MAE-PRODUCTO`, `MAE-SUBPRODU`, `MAE-CENTRO-CONTAB`, `MAE-CORASU`, `MAE-TARIFA`, `MAE-REG-FISCAL`, `MAE-FECHA-APE`, `MAE-FECHA-ULTOPE`, `MAE-FECHA-ULTOPI`, `MAE-SALDO-DISPUE`, `MAE-INDBLOQ`, `MAE-INDINMOV`, `DIAS_INMOV`, `INTERES_EA`, `TASA_EA`, `Fecha Activación Cliente (Mae/Fecha/Ultopi)`, `Interes Acumulado`.

- `MAE-CUENTA` lleva 9 dígitos, solo números; el primero es 1 (corriente) o 2 (ahorros).
- `Interes Acumulado` es la remuneración acumulada hasta el mes anterior. El primer mes se deja vacío o en 0; después se usa el **Insumo del mes siguiente** que la herramienta le entregó (ver sección 5).
- Puede estar guardado como `.xlsx`, `.xlsm` o `.xlsb`.

**El archivo de tasas.** Una hoja por llave (por ejemplo `2-19`) con los encabezados de siempre: `Desde`, `Rango`, `Prod`, `Subp`, `Desde`, `Hasta`, `Tasa Nom`, `Tasa EA`, `Tasa NDV`, `Base`. Para agregar una tasa nueva, agregue una vigencia en la hoja, como lo hacía en el libro. El archivo debe estar **guardado con Excel**, para que las columnas `Tasa EA` y `Tasa NDV` tengan sus valores calculados. La hoja `DTF` ya no hace falta.

**Plantilla de cuentas y archivo de tasas.** En el paso 2 de la pantalla, cada archivo tiene su enlace de descarga (los dos también están en la carpeta `plantillas` del paquete):

- **Descargar plantilla vacía** (cuentas): trae los 25 encabezados ya puestos, con los mismos colores y formatos de la hoja `Datos` del libro anterior, sin datos; usted los llena.
- **Descargar archivo de tasas (con las tasas actuales)**: son las hojas de tasas del libro anterior, una por llave, con sus fórmulas y su formato originales. Sígalo alimentando como siempre: agregue las vigencias nuevas en la hoja de la llave y guárdelo con Excel antes de cargarlo.

Importante: hoy las hojas `1-2` (filas 278 a 281) y `2-5` (filas 128 a 133) tienen fechas inválidas (`1/092022` y `31/06/2026`). Mientras no se corrijan, las cuentas de esas dos llaves quedan sin tasa y la pantalla lo avisa.

## 3. Instalación (una sola vez)

1. Copie la carpeta del paquete en su equipo (por ejemplo, en Documentos).
2. Haga doble clic en `Preparar_Entorno.bat`.
3. Revise la lista que aparece: **[OK]** está bien, **[AVISO]** funciona pero conviene revisar, **[FALTA]** no está listo y dice qué hacer.
4. Al final debe decir **Equipo listo**.

Nota: si dice "Se necesita Python 3.15 o 3.13 de 64 bits" o aparece un **[FALTA]**, avise a soporte y envíe el archivo `preparacion_*.txt` que queda en la carpeta `logs`. Puede repetir `Preparar_Entorno.bat` las veces que quiera.

Nota: para leer archivos `.xlsb` la herramienta usa la librería `pyxlsb`. Si su equipo no la tiene, hay que pedirla a TI; con archivos `.xlsx` no hace falta.

## 4. Operación paso a paso

1. Haga doble clic en `Ejecutar_Reliquidador.bat`. Se abre una ventana negra (**no la cierre mientras trabaja**) y la pantalla de la herramienta en Edge.
2. **Paso 1 · Proceso y periodo.** Elija el proceso (Abandonadas o Inactivas), el mes, escriba el año y el consecutivo. La herramienta muestra el periodo (del día 1 al último día del mes) y el nombre del archivo que va a generar.
3. **Paso 2 · Archivos.** Arrastre el Excel de cuentas y el archivo de tasas a sus recuadros, o pulse **Elegir…**. Cuando cada uno muestre una marca verde, pulse **Validar**.
4. **Paso 3 · Revisión del insumo.** Vea cuántas cuentas se leyeron, cuántas son válidas, cuántas se rechazaron y cuántos avisos hay. Revise la lista de rechazadas (cada una dice qué hacer) y los avisos. Marque **Revisé los rechazos y avisos y quiero calcular** y pulse **Calcular**.
5. Espere. La pantalla muestra la etapa en curso, la hora en que empezó cada una y cuántas cuentas lleva. Puede dejarla abierta y hacer otra cosa; no se cierra sola mientras calcula.
6. Si hay cuentas sin tasa, aparece el cuadro **Cuentas sin tasa** (ver C-02). Decida y siga.
7. **Paso 4 · Resultado.** Revise los totales y el cuadre. Marque **Confirmo los totales** y pulse **Habilitar descargas**.
8. Descargue el archivo VA, el reporte de control y el insumo del mes siguiente. **Abrir carpeta de salida** abre la carpeta en el Explorador.
9. Para otro mes, pulse **Nueva corrida**.
10. Al terminar, pulse **Salir** (arriba a la derecha, junto a su nombre) y confirme. La herramienta se apaga y la ventana se cierra sola; la ventana negra también se cierra. Mientras hay una carga o un cálculo en curso, **Salir** está deshabilitado: espere a que termine. Los archivos ya generados quedan en la carpeta de salida.

La ventana de la herramienta muestra un birrete azul como icono en la barra de tareas.

![Revisión del insumo](img/01_revision.png)

*Figura 2: pantalla después de validar. Las cuentas rechazadas se listan con lo que debe hacer.*

### Lo que usted decide (controles)

| Momento | Qué revisa | Qué hace si algo no cuadra |
|---|---|---|
| **C-01** · Antes de calcular | Los rechazos, los avisos y las tablas bloqueadas, y el periodo | Si hay rechazadas o avisos que no acepta, corrija el Excel o el archivo de tasas y vuelva a cargarlos. Si acepta seguir, las cuentas rechazadas quedan fuera del archivo VA |
| **C-02** · Después de calcular, solo si hay cuentas sin tasa | La lista de llaves con cuentas sin tasa y el motivo | **Continuar sin estas cuentas** entrega el archivo sin ellas. **Corregir tasas y recalcular** vuelve a pedir el archivo de tasas (conserva el Excel de cuentas) |
| **C-03** · Al terminar | El resumen, el cuadre y los totales del archivo; compare con lo esperado del mes | Si algo no le cuadra, no confirme: avise a soporte. Si el cuadre muestra una diferencia, usted decide si confirma; la diferencia queda en el registro |

![Cuentas sin tasa](img/02_sin_tasa.png)

*Figura 3: decisión sobre las cuentas sin tasa (C-02).*

La herramienta guarda quién confirmó cada control, cuándo y qué cifras vio.

## 5. Resultados

Todo queda en `C:\Reliquidador_ICETEX\salida\AAAA-MM_nnnnn\` (año, mes y consecutivo; en inactivas termina en `_inactivas`). Si esa carpeta no se puede usar, la herramienta lo avisa y usa `%LOCALAPPDATA%\Reliquidador_ICETEX`.

| Archivo | Qué es |
|---|---|
| `VA0101300nnn.TXT` (abandonadas) | El archivo para el banco: una primera línea de control (113 caracteres) y una línea por cuenta (75 caracteres). Cada línea termina en salto de línea de Windows. No lo edite |
| `VI0101300nnn.TXT` (inactivas) | Igual que el anterior con estas diferencias: el decimal lleva punto en lugar de coma, las fechas de la primera línea van como `aaaammdd` (`20261101`) y las líneas por cuenta no llevan los dos ceros iniciales (73 caracteres). No lo edite |
| `Reporte_control_AAAA-MM_nnnnn.xlsx` | Resumen con totales por llave y por mes; hojas `Calculadas`, `Rechazadas`, `SinTasa` y `Avisos` |
| `Insumo_mes_siguiente_AAAA-MM.xlsx` | El Excel de cuentas con el `Interes Acumulado` ya actualizado. Úselo como insumo el mes siguiente |

Además, en `C:\Reliquidador_ICETEX\logs\` queda un registro de cada corrida (quién, cuándo, qué archivos, cuántas cuentas y qué decidió). Sus archivos originales no se modifican y nada se borra solo.

![Resultado](img/03_totales.png)

*Figura 4: resultado de la corrida con el cuadre y los totales por llave.*

En el insumo del mes siguiente, las cuentas rechazadas o sin tasa quedan **tal como llegaron**, para no perder su acumulado.

## 6. Mensajes y qué hacer

### Al cargar y validar

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Cargue un libro de Excel (.xlsx, .xlsm o .xlsb) | El archivo no es un Excel | Elija el archivo correcto |
| El archivo está vacío o supera el tamaño máximo permitido | Está vacío o pesa más de 1 GB | Revise el archivo |
| El archivo llegó incompleto. Vuelva a elegirlo | La carga se cortó | Vuelva a elegirlo |
| … no es un libro de Excel válido. Guárdelo como .xlsx o .xlsb | El archivo está dañado o no es de Excel | Ábralo en Excel, guárdelo de nuevo y cárguelo |
| No se pudo leer … Cierre el archivo en Excel o verifique la ruta | El archivo está abierto en otro programa | Ciérrelo y vuelva a cargarlo |
| Elija el mes del periodo | Falta el mes | Elíjalo en el paso 1 |
| Elija el proceso: Abandonadas o Inactivas | No eligió el proceso | Elíjalo en el paso 1 |
| Ingrese el consecutivo (número entre 1 y 99999) | Falta el consecutivo o no es un número válido | Escríbalo en el paso 1 |
| Cargue el Excel de cuentas / el archivo de tasas antes de validar | Falta un archivo | Cárguelo |
| No se encontró la fila de encabezados (debe empezar con 'Fecha Traslado') | No es el Excel de cuentas o los encabezados no están | Revise la hoja `Datos` |
| Falta la columna … en el Excel de cuentas | Falta o cambió el nombre de una columna | Agréguela con el nombre exacto |
| La columna … está en otro orden | Las columnas no van en el orden de la sección 2 | Póngalas en su posición |
| Sobra la columna … | Hay más de 25 columnas | Quite la columna de más |
| Falta el nombre de la columna en la posición … | Un encabezado está vacío | Complete el encabezado |
| El archivo de tasas no trae valores calculados | No se guardó con Excel | Ábralo en Excel, guárdelo y vuelva a cargarlo |
| El archivo de tasas no trae hojas con tabla de tasas | Ninguna hoja se llama como una llave (`2-19`) | Revise el archivo |

### Tablas bloqueadas y avisos de tasas

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Hoja …, fila …, columna …: la vigencia no es una fecha válida | Una fecha de vigencia está mal escrita (por ejemplo `31/06/2026`) | Corríjala en el archivo de tasas y cárguelo de nuevo. Mientras tanto, esa llave queda bloqueada y sus cuentas salen sin tasa |
| …: el saldo del tramo / la tasa no es un número calculado | Una celda de la tabla está vacía o con error | Corríjala, guarde con Excel y vuelva a cargar |
| La fila es de la llave …; se aplica igual que hoy | Una hoja trae filas de otra llave | Es un aviso: se aplican como en el libro anterior |
| Vigencia fuera de orden o repetida | Hay vigencias desordenadas en la hoja | Es un aviso: no cambia el resultado de este periodo |
| La tabla 2-23 no tiene tasa diaria | La llave `2-23` no trae tasa diaria | Es un aviso: sus cuentas salen sin tasa |

### Cuentas rechazadas (cada una indica la regla)

| Regla | Qué hacer |
|---|---|
| V-01 | Solo se reliquidan cuentas corrientes (1) y de ahorros (2); excluya la cuenta |
| V-02 | Escriba el `MAE-SUBPRODU` como número |
| V-03 | No hay tabla de tasas para la llave: cárguela o excluya la cuenta |
| V-04 | Escriba el `MAE-SALDO-DISPUE` como número |
| V-05 | El saldo debe ser mayor o igual a 0 y de máximo 12 dígitos enteros |
| V-06 | `MAE-CENTRO-ALTA` debe tener de 1 a 4 dígitos |
| V-07 | La cuenta debe tener 9 dígitos, sin otros caracteres |
| V-08 | Escriba el `Interes Acumulado` como número o déjelo vacío |
| V-09 | El `Interes Acumulado` debe ser mayor o igual a 0 y de máximo 12 dígitos enteros |
| V-10 | Complete el `CONTRATO` o elimine la fila |

### Avisos de cuentas

| Aviso | Qué significa |
|---|---|
| Interes Acumulado vacío: se toma 0, como Excel | La cuenta se calcula con acumulado previo 0 |
| MAE-PRODUCTO no coincide con MAE-CUENTA: se usa N | La herramienta toma el producto del primer dígito de la cuenta |
| Cuenta repetida en las filas X y Y: se calculan ambas | Las cuentas deberían ser únicas; revise si es un error |
| Ninguna de las N filas trae un CONTRATO de 18 (o 20) dígitos… ¿Eligió el proceso correcto? | Todas las filas traen un CONTRATO del largo del otro proceso | Si eligió mal, vuelva al paso 1 y corríjalo; si es correcto, siga: las cuentas se calculan igual |
| M de N filas no traen un CONTRATO de 18 (o 20) dígitos… (la primera es la fila X) | Algunas filas traen un CONTRATO de otro largo o con caracteres que no son dígitos | Revise esas filas; el archivo no cambia por esto |

### Al calcular y generar

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Confirme la revisión del insumo antes de calcular / Marque que revisó los rechazos y avisos | Falta marcar la casilla de C-01 | Márquela |
| Elija una opción | En C-02 no eligió | Elija **Continuar** o **Corregir** |
| La tabla … no tiene vigencia para el periodo | La primera vigencia de la tabla es posterior al mes | Cargue un archivo de tasas con una vigencia anterior |
| No hay tramo para el saldo … | El saldo es menor que el primer tramo | Revise la tabla de tasas |
| La tabla … está bloqueada | La tabla tiene un error (ver arriba) | Corrija el archivo de tasas |
| No hay cuentas para el archivo VA: no se generó | Ninguna cuenta quedó calculada | Revise los rechazos y las cuentas sin tasa |
| Ya existe VA….TXT en la carpeta de salida. ¿Desea reemplazarlo? | Ya hay un archivo con ese consecutivo | **Reemplazar** conserva el anterior con otro nombre; **No reemplazar** detiene la corrida: cambie el consecutivo |
| No se reemplazó …. Cambie el consecutivo o acepte reemplazarlo | Eligió no reemplazar | Cambie el consecutivo y repita |
| La cuenta … (llave …) no cabe en el archivo VA | Una tasa o un importe no cabe en el campo del archivo (por ejemplo una tasa EA de 100) | Corrija el archivo de tasas o el insumo y vuelva a cargarlos |
| No se pudo escribir el archivo VA / el reporte de control / el insumo del mes siguiente | Falta espacio o permisos en la carpeta | Libere espacio, revise la carpeta y repita. No queda ningún archivo a medias |
| No se pudo completar la corrida … Revise la carpeta y el espacio | Falla al copiar o guardar archivos | Igual que el anterior |
| La corrida se detuvo por un error inesperado | Falla no prevista | Avise a soporte; el detalle quedó en `logs\error_*.log` |

### En la pantalla

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Esta acción no está disponible en este momento | Pulsó algo mientras la herramienta trabaja o fuera de orden | Espere a que termine y siga el orden de los pasos |
| Confirme los totales para habilitar la descarga / Marque que confirma los totales | Falta C-03 | Marque la casilla y pulse **Habilitar descargas** |
| Todavía no hay una carpeta de salida | Aún no hay resultados | Termine una corrida |
| La herramienta se cerró. Cierre esta ventana y vuelva a abrir el Reliquidador | Se cerró la ventana negra | Abra de nuevo `Ejecutar_Reliquidador.bat` |
| No autorizado / Petición no válida | Abrió la pantalla por una dirección que no es la de la ventana negra | Cierre y abra la herramienta con `Ejecutar_Reliquidador.bat` |
| No se pudo completar la acción. Revise la carpeta y vuelva a intentar | Falla al escribir en la carpeta de trabajo | Revise permisos y espacio |

Importante: no cierre la ventana negra ni abra el Excel de cuentas para editarlo mientras la herramienta calcula. No edite ni mueva el archivo VA que descargó antes de entregarlo.

## 7. Preguntas frecuentes

### ¿Puedo calcular un mes de 31 días o febrero?

Sí. El periodo es el mes completo (28, 29, 30 o 31 días) y todos los días causan interés.

### ¿Abandonadas e inactivas comparten el consecutivo?

No. Cada proceso lleva el suyo y usted escribe el número que corresponde (por ejemplo, 102 en abandonadas y 40 en inactivas). La herramienta no lo guarda ni lo propone. La cuenta del archivo de inactivas sale de `MAE-CENTRO-ALTA` y `MAE-CUENTA`; que la columna `CONTRATO` traiga la misma cuenta (20 dígitos en abandonadas, 18 en inactivas) la garantiza usted. Si `CONTRATO` no mide lo que corresponde al proceso elegido, la herramienta lo avisa en la revisión del insumo (no bloquea): si el aviso dice que ninguna fila cumple, probablemente eligió el proceso equivocado; vuelva al paso 1 y corríjalo.

### ¿Qué pasa si me equivoco de consecutivo?

Cambie el consecutivo en el paso 1 y vuelva a validar. Si el archivo ya existe, la herramienta pregunta antes de reemplazarlo y conserva el anterior con otro nombre.

### ¿Se pierde el acumulado de las cuentas rechazadas?

No. En el insumo del mes siguiente quedan como llegaron. Corrija la causa y se calcularán el próximo mes.

### ¿Puedo repetir una corrida con los mismos archivos?

Sí. Los archivos que usted carga no se modifican y el resultado es el mismo. Use **Nueva corrida**.

### ¿Qué hago con las cuentas sin tasa?

Mire el motivo en C-02. Si es una tabla bloqueada o sin vigencia, corrija el archivo de tasas y elija **Corregir tasas y recalcular**. Si la entrega sin ellas es correcta para el mes, elija **Continuar sin estas cuentas**.

### ¿Dónde veo quién calculó y qué decidió?

En `C:\Reliquidador_ICETEX\logs\corrida_*.json`: quién, cuándo, qué archivos (con su huella), cuántas cuentas, los totales y sus decisiones en C-01, C-02 y C-03.

### El antivirus demora o bloquea la herramienta

No lo desactive. Avise a soporte para gestionar la solicitud con TI.
