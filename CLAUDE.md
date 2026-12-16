# Reliquidador de cuentas abandonadas ICETEX

Proyecto desarrollado con el método SDD (plugin `sdd`). Este archivo es la
constitución del proyecto: complementa el `CLAUDE.md` global y manda sobre él
en lo que diga distinto. Modelo de arquitectura y estilo:
`../../1. MEP/automatizacion OPS/Prevalidador/CLAUDE.md`.

## Proceso

| | |
|---|---|
| Proceso | Reliquidación (causación) de la remuneración de cuentas abandonadas trasladadas a ICETEX |
| Área | Captaciones (BBVA Colombia) |
| Dueño del proceso | David Cañon — aprueba spec, interfaz y TO-BE |
| Mantenedor | David Cañon |
| Usuarios finales | Analistas de negocio de captaciones (no técnicos) |
| Reemplaza | Libro Excel con la macro VBA `Causacion` ("Reliquidador", grabada el 10/08/2015, `macro.txt`), que recalcula la hoja `Formulas` cuenta por cuenta y deja el resultado en `Datos` |
| Consumidor del resultado | El banco: archivo plano de ancho fijo (en la muestra, `VA0101300041.TXT`) |

**Objetivo:** que el analista obtenga, sin Excel ni macros, la misma
remuneración del periodo, la misma remuneración acumulada y el mismo archivo de
ancho fijo que hoy produce el libro, para ≈425 000 cuentas, con validación previa
del insumo, mensajes en español y trazabilidad de cada corrida.

## Alcance

- Raíz del proyecto: esta carpeta (`abandonadas_icetex/`).
- `macro.txt` y `muestra_icetex.xlsx` son **solo lectura** y fuente de verdad
  del cálculo. No se modifican ni se versionan (el xlsx).
- `../../1. MEP/automatizacion OPS/` es **solo lectura**: modelo de
  arquitectura, interfaz, entrega y estilo (`logo-teknei.png`,
  `Guía de estilo Teknei.pdf`).

## Cómo se trabaja en este repo

- La fuente de verdad es la especificación en `sdd/02-spec/`. No se escribe
  comportamiento nuevo sin un escenario aprobado que lo pida; un bug se
  corrige con una prueba que lo reproduzca.
- **Regla de oro: se migra la lógica de negocio, no se rediseña.** Mismos
  insumos → mismos resultados que el libro actual: mismas tasas por producto y
  subproducto, misma base de días, mismo orden de operaciones, mismos
  redondeos, mismo acumulado y mismo formato de salida. Prohibido cambiar,
  simplificar o completar una regla por criterio propio.
- Lo que en el legacy parezca error, rama muerta, comportamiento accidental o
  fecha de corte no se corrige ni se replica en silencio: se registra como
  `[ACLARAR-n]` (qué hace hoy, qué parecería correcto) y lo decide el dueño.
- Cada regla del código lleva el ID de la spec y la celda, fórmula o línea de
  la macro de la que viene.
- Puede mejorar sin tocar resultados: interfaz, rendimiento, validaciones,
  mensajes de error, log y trazabilidad.
- Una puerta a la vez, con aprobación del dueño en cada una.
- Nombres de campo del banco literales (`MAE-PRODUCTO`, `MAE-SUBPRODU`,
  `MAE-SALDO-DISPUE`, …).
- Sin commits, instalaciones, dependencias nuevas ni borrados sin autorización.
- El estado de cada fase está en `sdd/README.md`.

## Principios del proyecto

Hereda los del `CLAUDE.md` global (incluidas las restricciones BBVA: Software
Center, Zscaler, SentinelOne, Qualys). Adiciones:

- **Equivalencia demostrada.** Una prueba compara contra la muestra los valores
  de `AR`, `AM`, `AS` y `AT` de la macro: cero diferencias.
- **Redondeo de Excel.** `ROUND` se replica con `Decimal` y `ROUND_HALF_UP`;
  nunca `round()` de Python ni `float` en montos.
- **Volumen real.** ≈425 000 cuentas sin copiado fila a fila ni recálculo por
  cuenta; cálculo en segundo plano con avance consultable.
- **Las tablas de tasas no van en `config.ini`.** Ahí solo rutas. Las tasas
  vienen en un `.xlsx` que carga el analista (ACLARAR-6).
- **Documentación en español**, técnica y de usuario (ACLARAR-7).
- **Los datos no salen del equipo.** Sin CDN ni servicios externos.
- **Lógica separada de la interfaz.** Las reglas no usan `input`, `print` ni
  `exit`.
- Lo que solo se comprueba en el equipo del cliente (EDR, versión de Python,
  Edge, rutas de red, tiempos) va a `PRUEBAS_EN_CLIENTE.txt`; no se declara
  verificado.

## Datos

- `muestra_icetex.xlsx` (49 MB, 988 cuentas enmascaradas o ficticias). En producción
  las cuentas y contratos vienen solo con dígitos; el `*` es artefacto de la muestra. Nunca se carga completo:
  se abre como zip y se lee en streaming (`zipfile` + `iterparse`) solo lo
  necesario. La hoja `Formulas` pesa ≈160 MB de XML.
- No se copian registros de la muestra a documentos ni a pruebas. Las pruebas
  usan datos sintéticos pequeños hechos a mano.

## Tecnología

Se define en `/sdd:planear`. Referencia esperada: la de OPS (pantalla web
local con `http.server` en `127.0.0.1`, token, Edge modo app; paquete Python
con `comun/`, una carpeta por etapa y `ui/`), salvo que el dueño decida otra.

| | |
|---|---|
| Perfil(es) | `perfil-python-batch` (adaptado: pantalla web local), `perfil-excel-reporting`, `perfil-packaging-offline` |
| Pila | Python 3.13 o 3.15 de 64 bits; `http.server` en `127.0.0.1` con token; Edge modo app; `openpyxl 3.1.5`, `et_xmlfile 2.0.0`, `pyxlsb 1.0.10` (sin pandas ni numpy). Lo que no esté ya en el equipo "requiere solicitud a TI" |
| Ejecutar | `Ejecutar_Reliquidador.bat` (o `python -B main.py`) |
| Pruebas | `python -m pytest` |
| Lint | `python -m pyflakes reliquidador_icetex main.py tests` |
| Plan | `sdd/03-plan/plan.md` (v0.1, borrador) |

## Estructura

```
abandonadas_icetex/
├── CLAUDE.md
├── macro.txt               macro legacy (solo lectura)
├── muestra_icetex.xlsx     libro legacy enmascarado (solo lectura, no versionado)
├── sdd/
│   ├── README.md           estado por fase y ACLARAR
│   ├── 01-as-is/           AS-IS.md, modelo.yaml, diagramas/
│   ├── 02-spec/            00_apoyo.md + spec por etapa
│   ├── 03-plan/            plan.md + to-be/
│   ├── 04-tareas/          tareas.md
│   └── 05-verificacion/    REPORTE.md + trazabilidad.md
└── docs/                   MANUAL_USUARIO.md, DOCUMENTACION_TECNICA.md, pdf/
```
