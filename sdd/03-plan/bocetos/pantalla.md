# Boceto de la pantalla — Reliquidador ICETEX

Una sola pantalla con 4 pasos que se habilitan en orden. Estilo de OPS (Guía de estilo
Teknei: azul `#006EC9`, cabecera Oxford `#001B2D`, `logo-teknei.png`, Segoe UI). Sin CDN.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [logo Teknei]  Reliquidador de cuentas abandonadas ICETEX        Analista: X [Salir] │
├──────────────────────────────────────────────────────────────────────────────┤
│ ① Periodo                                                                    │
│   Mes [ Noviembre ▾ ] Año [ 2026 ]     Consecutivo [ 41 ]                    │
│   Periodo: 01/11/2026 – 30/11/2026 (30 días)                                 │
│                                                                              │
│ ② Archivos                                                                   │
│   Excel de cuentas   [ Arrastre aquí o  Elegir… ]  cuentas.xlsx  ✔ 425 311 f.│
│   Archivo de tasas   [ Arrastre aquí o  Elegir… ]  tasas.xlsx    ✔ 25 tablas │
│                                              [ Validar ]                     │
│                                                                              │
│ ③ Revisión del insumo (C-01)                                                 │
│   Cuentas leídas 425 311 · Válidas 425 290 · Rechazadas 21 · Avisos 3        │
│   ▸ Tablas bloqueadas: 2-5 (fila 128: fecha 31/06/2026 no es una fecha)      │
│   ▸ Rechazadas (21)  fila · campo · valor · regla · qué hacer  [Descargar]   │
│   ☐ Revisé los rechazos y avisos          [ Calcular ]                       │
│                                                                              │
│   Progreso:  Leer cuentas 09:12:03 ✔ · Calcular 09:13:40 ▓▓▓▓░░ 61 %  02:31  │
│                                                                              │
│ ④ Resultado                                                                  │
│   ⚠ Cuentas sin tasa (C-02): 2-23 → 12 cuentas  [Continuar sin ellas]        │
│     [Corregir tasas y recalcular]                                            │
│   Cuentas 425 277 · Saldo 24 691 520,87 · Remuneración del periodo           │
│   1 044,60 · Acumulada 28 409,86 · Tasa ponderada 0,051373                   │
│   Por producto-subproducto:  1-2 … · 2-19 …           Cuadre: ✔ sin diferencia│
│   ☐ Confirmo los totales (C-03)                                              │
│   [ Descargar VA0101300041.TXT ]  [ Reporte de control .xlsx ]               │
│   [ Insumo del mes siguiente .xlsx ]  [ Abrir carpeta de salida ]            │
└──────────────────────────────────────────────────────────────────────────────┘
```

Reglas de la pantalla:
- Un mensaje en español, con qué hacer, por cada fallo de sistema (RG-004, RG-007).
- Los botones de descarga se habilitan solo tras C-03 y con `CORRIDA_TERMINADA`.
- El servidor se cierra solo cuando se cierra la ventana o por inactividad, nunca a mitad de
  un cálculo (vigilante, igual que OPS).
- Los valores del boceto son ilustrativos y no son datos reales.
