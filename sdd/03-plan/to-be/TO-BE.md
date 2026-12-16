---
fase: TO-BE
estado: aprobado          # borrador | aprobado
version: 0.1
---

# TO-BE — Reliquidación de cuentas abandonadas ICETEX

## Brechas AS-IS → TO-BE

| Paso AS-IS | Hoy | TO-BE | Componente | Spec | Mejora |
|---|---|---|---|---|---|
| T-01 Pegar insumo en `Datos` | Manual, sin validar | Manual (cargar el Excel), con validación previa en T-09 | Analista · pantalla | E1 · M1 | M-01 |
| T-02 Actualizar DTF y hojas de tasas | Manual en el libro | Manual (cargar el archivo de tasas); la tabla se valida al cargar; DTF diaria ya no se pide | Analista · pantalla | E1 · M2 | M-08 |
| T-03 Fijar periodo y consecutivo | Manual en dos lugares sin vínculo | Manual en un solo lugar (mes y consecutivo); fechas y días se derivan | Analista · pantalla | E1 · M3 | M-02 |
| — Validar cuentas, tasas y periodo | No existe | **T-09** Automático | Motor · `e1_carga/` | E1 · M1–M3 | M-01, M-08 |
| T-04 Ejecutar macro | Manual, ≈77 h | **Confirmar insumo (C-01) y calcular**: un clic del analista; corre en segundo plano con avance | Analista · pantalla; motor | E1 · C-01, E2 · M1 | M-04 |
| S-01 Reliquidar cuenta por cuenta | Excel recalcula, fila a fila | Automático en memoria, por segmentos de vigencia | Motor · `e2_calculo/` | E2 · M2–M4 | M-04 |
| G-01 Caducidad 31/12/2026 | Detiene el cálculo | Eliminada | — | E2 · R-2.1.2 | M-03 |
| — Revisar cuentas sin tasa | No existe (`#REF!`, `#N/A` sin aviso) | **T-11** Control | Analista · pantalla | E2 · C-02 | M-01 |
| T-06 Guardar y punto de control | Cada 10 000 filas, pisa datos | Eliminado; el avance se consulta en pantalla y no hay reproceso parcial | — | E2 · R-2.1.4 | M-05 |
| T-07 Revisar totales y controles | Celdas tecleadas | **Control C-03**: resumen automático con cuadre; el analista confirma | Analista · pantalla | E3 · M3, C-03 | M-07 |
| T-08 Generar archivo plano VA | Copiar `AF12:AF<n>` al Bloc de notas | Automático, independiente de la configuración regional; más reportes y el insumo del mes siguiente | Motor · `e3_salidas/` | E3 · M1–M3 | M-06 |
| — Descargar y entregar el archivo VA | Pegar a mano | **T-10** El analista descarga y lo entrega (fuera de la solución) | Analista · pantalla | E3 · M2 | — |

El ciclo "Corregir tasas y recalcular" de C-02 no está dibujado: el analista vuelve a T-02 y
repite la corrida desde T-04.

## Carriles

| Carril | Es |
|---|---|
| Analista de captaciones | Persona; ejecuta los controles C-01, C-02 y C-03 y entrega el archivo |
| Reliquidador (pantalla web local + motor Python) | Componentes del plan: `ui/`, `ejecucion.py`, `e1_carga/`, `e2_calculo/`, `e3_salidas/` |

Ninguna etapa queda 100 % automática: E1 termina en C-01, E2 en C-02 y E3 en C-03.

## Diagrama

![TO-BE](diagramas/Reliquidador_ICETEX_TOBE.png)

Archivo para Bizagi: `diagramas/Reliquidador_ICETEX_TOBE.bpmn`

## Aprobación

- Aprobado por: David Cañon — fecha: 2026-12-15
