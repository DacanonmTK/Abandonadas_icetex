# Reliquidador de cuentas abandonadas e inactivas ICETEX

Herramienta de back-office de Captaciones (BBVA Colombia) que calcula cada mes la remuneración
(causación) de las cuentas abandonadas e inactivas trasladadas a ICETEX y genera el archivo plano de
ancho fijo para el banco. Reemplaza un libro de Excel con una macro VBA que tardaba cerca de 77 horas
para ≈425 000 cuentas.

**Versión 1.1.0** · Python 3.13 o 3.15 de 64 bits · Windows · sin internet ni permisos de administrador.

## Qué hace

| Recibe | Entrega |
|---|---|
| El Excel de cuentas del mes (25 columnas) y el archivo de tasas | Archivo plano `VA…TXT` (abandonadas) o `VI…TXT` (inactivas), reporte de control en Excel e insumo del mes siguiente |

Los dos procesos usan el mismo insumo, las mismas tasas y el mismo cálculo. Solo cambia la forma del
archivo plano:

| | Abandonadas | Inactivas |
|---|---|---|
| Nombre | `VA01013` + consecutivo de 5 dígitos + `.TXT` | `VI01013` + consecutivo de 5 dígitos + `.TXT` |
| Decimal | coma (`00,800000`) | punto (`00.800000`) |
| Fechas del registro de control | `ddmmaaaa` | `aaaammdd` |
| Línea de detalle | 75 caracteres | 73 caracteres (sin los dos ceros iniciales de la cuenta) |
| Registro de control | 113 caracteres | 113 caracteres |

Cada proceso lleva su propio consecutivo, que digita el analista.

Reglas que conviene conocer:

- **Se migra la lógica, no se rediseña:** mismos insumos → mismos resultados que el libro anterior
  (redondeo de Excel con `Decimal` y `ROUND_HALF_UP`, mismo orden de operaciones, mismo acumulado).
- Una cuenta inválida no detiene la corrida: se rechaza, se lista con su motivo y se sigue.
- Hay tres controles humanos: revisión del insumo (C-01), cuentas sin tasa (C-02) y revisión de
  totales antes de habilitar las descargas (C-03).
- Los datos no salen del equipo: pantalla web local en `127.0.0.1` con token, sin CDN ni servicios externos.

## Cómo se usa

1. Ejecutar `Preparar_Entorno.bat` una sola vez (instala las librerías desde `libs\`, sin internet).
2. Ejecutar `Ejecutar_Reliquidador.bat` (o `python -B main.py`): abre la pantalla en Edge.
3. Elegir el proceso, el mes y el consecutivo; cargar el Excel de cuentas y el archivo de tasas.
4. Validar, revisar rechazos y avisos, calcular, confirmar los totales y descargar.
5. Pulsar **Salir** al terminar.

Guía completa para el analista: [`docs/MANUAL_USUARIO.md`](docs/MANUAL_USUARIO.md)
([PDF](docs/pdf/Manual_Usuario_Reliquidador_ICETEX.pdf)).

## Desarrollo

```powershell
pip install -r requirements.txt   # openpyxl 3.1.5, et_xmlfile 2.0.0, pyxlsb 1.0.10 (sin pandas ni numpy)
python -m pytest
python -m pyflakes reliquidador_icetex main.py tests
python empaquetar.py <carpeta con los .whl>   # arma dist/Reliquidador_ICETEX_v<versión>.zip
```

Estructura:

```
main.py                    punto de entrada: solo encadena config → motor → servidor → navegador
reliquidador_icetex/
├── comun/                 constantes, mensajes, redondeo de Excel, dinero, configuración
├── e1_carga/              lectura y validación del insumo, tasas, periodo y proceso
├── e2_calculo/            búsqueda de tasas y cálculo por cuenta
├── e3_salidas/            archivo plano VA/VI, resumen, reporte, registro, insumo del mes siguiente
├── ui/                    servidor local y pantalla (HTML, JS, CSS)
└── ejecucion.py           motor de la corrida (hilo, avance, controles)
tests/                     pruebas con datos sintéticos hechos a mano
sdd/                       especificación y plan (método Spec Driven Development)
docs/                      manual de usuario y documentación técnica (Markdown y PDF)
plantillas/                plantilla vacía del Excel de cuentas
```

## Especificación

El proyecto se desarrolló con SDD: la especificación es la fuente de verdad y cada regla del código
lleva su ID (`R-…`, `RG-…`) y su prueba (`ESC-…`).

- Estado por fase y decisiones: [`sdd/README.md`](sdd/README.md)
- Specs: [`sdd/02-spec/`](sdd/02-spec/) · Plan y TO-BE: [`sdd/03-plan/`](sdd/03-plan/) · Tareas: [`sdd/04-tareas/tareas.md`](sdd/04-tareas/tareas.md)
- Documentación técnica: [`docs/DOCUMENTACION_TECNICA.md`](docs/DOCUMENTACION_TECNICA.md)
- Constitución del proyecto: [`CLAUDE.md`](CLAUDE.md)

## Qué no está en este repositorio

Por contener datos del banco o de terceros, no se versionan:

- `muestra_icetex.xlsx`: libro legacy enmascarado, fuente de la prueba de equivalencia
  (`tests/test_equivalencia.py`, se omite si no está).
- `macro.txt`: macro VBA legacy.
- `plantillas/plantilla_tasas.xlsx`: tablas de tasas del banco (la pantalla ofrece su descarga y dos
  pruebas se omiten si falta). Cópiela a `plantillas/` para que esté completa.
- `config.ini`, `logs/`, `salida/`, `entrada/` y `dist/`.

## Pendiente

Mediciones y validaciones en el equipo del cliente (antivirus/EDR, Edge, tiempos con 425 000 cuentas,
icono en la barra de tareas): ver `PRUEBAS_EN_CLIENTE.txt`.

## Responsables

Dueño del proceso y mantenedor: David Cañon, Captaciones. Uso interno.
