"use strict";
// Pantalla del Reliquidador ICETEX. Todo el texto se inserta como texto (nunca como HTML). Sin recursos externos.
const token = document.body.dataset.token;
const $ = (id) => document.getElementById(id);
const MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"];
let estado = null;
let subiendo = false;
let c01 = false, c03 = false;   // casillas marcadas por el analista

function el(tag, props, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (v !== false && v !== null && v !== undefined) n[k] = v;
  }
  n.append(...hijos.flat().filter((h) => h !== null && h !== undefined && h !== false));
  return n;
}
const poner = (nodo, ...hijos) => nodo.replaceChildren(...hijos.flat().filter((h) => h !== null && h !== undefined && h !== false));
const mostrar = (id, t) => { $(id).textContent = t || ""; $(id).hidden = !t; };
const num = (n) => new Intl.NumberFormat("es-CO").format(n);
function dinero(c) {   // centavos enteros → 1.234,56 sin depender del equipo
  const s = c < 0 ? "-" : "", a = Math.abs(c), e = Math.floor(a / 100), d = String(a % 100).padStart(2, "0");
  return s + String(e).replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "," + d;
}

async function api(ruta, opciones = {}) {
  let r;
  try {
    r = await fetch(ruta, { ...opciones, headers: { "X-Token": token, ...(opciones.headers || {}) } });
  } catch {
    throw new Error("La herramienta se cerró. Cierre esta ventana y vuelva a abrir el Reliquidador");
  }
  const cuerpo = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(cuerpo.error || "No se pudo completar la acción");
  return cuerpo;
}
const accion = (nombre, campos = {}) => api("/api/accion", {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ accion: nombre, ...campos }) });

async function intentar(f) {
  try { mostrar("mensaje", ""); await f(); } catch (e) { mostrar("mensaje", e.message); }
  await refrescar();
}

// ---- paso 1 y 2 ----
function periodoElegido() { return $("anio").value && $("mes").value ? `${$("anio").value}-${$("mes").value}` : ""; }

async function subir(tipo, archivo) {
  subiendo = true;
  await intentar(async () => {
    mostrar("senal", `Cargando ${archivo.name}…`);
    await api(`/api/subir?tipo=${tipo}&nombre=${encodeURIComponent(archivo.name)}`,
      { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: archivo });
    c01 = false;
  });
  mostrar("senal", "");
  subiendo = false;
}

function preparaZona(tipo) {
  const zona = $("zona-" + tipo), sel = $("selector-" + tipo);
  $("elegir-" + tipo).addEventListener("click", () => sel.click());
  sel.addEventListener("change", () => { if (sel.files[0]) subir(tipo, sel.files[0]); sel.value = ""; });
  zona.addEventListener("dragover", (e) => { e.preventDefault(); zona.classList.add("encima"); });
  zona.addEventListener("dragleave", () => zona.classList.remove("encima"));
  zona.addEventListener("drop", (e) => {
    e.preventDefault(); zona.classList.remove("encima");
    if (e.dataTransfer.files[0]) subir(tipo, e.dataTransfer.files[0]);
  });
}

function validar() {
  c01 = c03 = false;
  intentar(() => accion("validar", { proceso: $("proceso").value, mes: periodoElegido(), consecutivo: $("consecutivo").value.trim() }));
}

// ---- pintar ----
function tabla(encabezados, filas) {
  return el("div", { className: "tabla alta" }, el("table", null,
    el("thead", null, el("tr", null, encabezados.map((h) => el("th", null, h)))),
    el("tbody", null, filas.map((f) => el("tr", null, f.map((c) => el("td", null, c === null ? "" : String(c))))))));
}
function indicador(valor, etiqueta, clase = "") { return el("div", { className: "indicador " + clase }, el("strong", null, valor), el("span", null, etiqueta)); }

function pintarEtapas(e) {
  if (!e.etapas.length) return null;
  const ult = e.etapas.length - 1;
  const total = e.avance.total ? Math.round((100 * e.avance.procesadas) / e.avance.total) : 0;
  return el("div", null,
    e.ocupado && e.avance.total ? el("div", { className: "avance" },
      el("div", { className: "avance-pista" }, el("span", { style: `width:${total}%` })),
      el("strong", null, `${num(e.avance.procesadas)} de ${num(e.avance.total)} · ${total} %`)) : null,
    el("ul", { className: "etapas" }, e.etapas.map((x, i) => el("li", { className: x.fin ? "hecha" : "curso" },
      el("span", null, `${x.nombre} — inicio ${x.inicio}${x.fin ? ` · fin ${x.fin}` : ""}`)))),
    e.tiempo_total_s !== null ? el("p", { className: "tenue" }, `Tiempo total: ${Math.floor(e.tiempo_total_s / 60)} min ${e.tiempo_total_s % 60} s`) : null);
}

function pintarRevision(e) {
  const r = e.revision, cont = $("revision");
  $("paso3").hidden = !r && !e.etapas.length;
  if (!r) { poner(cont, pintarEtapas(e)); return; }
  const bloqueada = e.estado === "INSUMO_BLOQUEADO";
  const listo = e.estado === "INSUMO_LISTO";
  poner(cont,
    el("div", { className: "indicadores" },
      indicador(num(r.leidas), "Cuentas leídas"), indicador(num(r.validas), "Válidas", "i-ok"),
      indicador(num(r.rechazadas), "Rechazadas", r.rechazadas ? "i-error" : "i-ok"),
      indicador(num(r.avisos), "Avisos", r.avisos ? "i-alerta" : "i-ok")),
    e.periodo ? el("p", { className: "resumen-periodo" }, `Periodo ${e.periodo.inicial} – ${e.periodo.final} (${e.periodo.dias} días) · archivo ${e.periodo.archivo}`) : null,
    r.tablas_bloqueadas.length ? el("div", { className: "alerta" }, el("strong", null, "Tablas bloqueadas (sus cuentas quedarán sin tasa): "),
      el("ul", null, r.tablas_bloqueadas.map((t) => el("li", null, `${t.llave}: ${t.motivo}`)))) : null,
    r.rechazadas ? el("details", { open: r.rechazadas <= 10 }, el("summary", null, `Rechazadas (${num(r.rechazadas)})${r.rechazos.length < r.rechazadas ? ` — se muestran las primeras ${r.rechazos.length}; el reporte trae todas` : ""}`),
      tabla(["Fila", "Campo", "Valor", "Regla", "Qué hacer"], r.rechazos)) : null,
    r.avisos ? el("details", null, el("summary", null, `Avisos (${num(r.avisos)})`), tabla(["Fila", "Hoja", "Aviso"], r.avisos_lista)) : null,
    listo && !e.ocupado ? el("div", null,
      el("label", { className: "casilla" }, el("input", { type: "checkbox", checked: c01, onchange: (ev) => { c01 = ev.target.checked; } }),
        " Revisé los rechazos y avisos y quiero calcular"),
      el("button", { type: "button", onclick: () => intentar(async () => { await accion("c01", { acepta: c01 }); await accion("calcular"); }) }, "Calcular")) : null,
    bloqueada ? el("p", { className: "mensaje" }, e.mensaje) : null,
    pintarEtapas(e));
}

function pintarResultado(e) {
  const cont = $("resultado");
  const visible = e.estado === "REVISION_SIN_TASA" || e.resumen || e.estado === "PIDE_REEMPLAZO" || e.estado === "CORRIDA_FALLIDA";
  $("paso4").hidden = !visible;
  if (!visible) return;
  const partes = [];
  if (e.estado === "CORRIDA_FALLIDA") partes.push(el("p", { className: "mensaje" }, e.mensaje));
  if (e.estado === "PIDE_REEMPLAZO") partes.push(el("div", { className: "alerta" }, e.mensaje, el("div", null,
    el("button", { type: "button", onclick: () => intentar(() => accion("reemplazo", { acepta: true })) }, "Reemplazar"),
    el("button", { type: "button", className: "secundario", onclick: () => intentar(() => accion("reemplazo", { acepta: false })) }, "No reemplazar"))));
  if (e.estado === "REVISION_SIN_TASA") partes.push(el("div", { className: "panel bloque-sin-tasa" },
    el("h3", null, `Cuentas sin tasa: ${num(e.sin_tasa.total)}`),
    tabla(["Llave", "Cuentas", "Motivo"], e.sin_tasa.por_llave.map((x) => [x.llave, num(x.cuentas), x.motivo])),
    el("p", { className: "tenue" }, "Entregar el archivo sin estas cuentas es una decisión suya: quedarán fuera del archivo plano."),
    el("button", { type: "button", onclick: () => intentar(() => accion("c02", { decision: "continuar" })) }, "Continuar sin estas cuentas"),
    el("button", { type: "button", className: "secundario", onclick: () => intentar(() => accion("c02", { decision: "corregir" })) }, "Corregir tasas y recalcular")));
  if (e.resumen) {
    const r = e.resumen;
    partes.push(
      el("div", { className: "indicadores" },
        indicador(num(r.en_archivo), "Cuentas en el archivo"), indicador(dinero(r.saldo_c), "Saldo trasladado"),
        indicador(dinero(r.periodo_c), "Remuneración del periodo"), indicador(dinero(r.acumulada_c), "Remuneración acumulada"),
        indicador(r.tasa_ponderada.replace(".", ","), "Tasa ponderada EA")),
      el("p", { className: r.diferencia_c ? "cuadre-mal" : "cuadre-ok" },
        r.diferencia_c ? `Cuadre: diferencia de ${dinero(r.diferencia_c)}. Revísela antes de confirmar los totales; quedará en el registro` : "Cuadre: previo + periodo = acumulada, sin diferencia ✔"),
      el("p", { className: "tenue" }, `Rechazadas ${num(r.rechazadas)} · Sin tasa ${num(r.sin_tasa)}`),
      tabla(["Llave", "Cuentas", "Saldo trasladado", "Remuneración del periodo", "Remuneración acumulada"],
        r.por_llave.map((x) => [x.llave, num(x.cuentas), dinero(x.saldo_c), dinero(x.periodo_c), dinero(x.acumulada_c)])),
      tabla(["Mes", "Remuneración del mes", "Acumulada total"], r.por_mes.map((m) => [m[0], dinero(m[1]), dinero(m[2])])));
    if (e.estado === "CORRIDA_TERMINADA") {
      if (!e.c03) partes.push(el("div", null,
        el("label", { className: "casilla" }, el("input", { type: "checkbox", checked: c03, onchange: (ev) => { c03 = ev.target.checked; } }),
          " Confirmo los totales"),
        el("button", { type: "button", onclick: () => intentar(() => accion("c03", { acepta: c03 })) }, "Habilitar descargas")));
      else partes.push(el("div", null,
        [["va", `Archivo ${e.periodo.archivo.slice(0, 2)}`], ["reporte", "Reporte de control"], ["siguiente", "Insumo del mes siguiente"]].map(([k, t]) =>
          el("a", { className: "boton", href: `/api/descarga/${k}?t=${token}`, download: e.descargas[k] }, `Descargar ${t}`)),
        el("button", { type: "button", className: "secundario", onclick: () => intentar(() => accion("abrir")) }, "Abrir carpeta de salida"),
        el("button", { type: "button", className: "secundario", onclick: () => { c01 = c03 = false; intentar(() => accion("nuevo")); } }, "Nueva corrida")));
    }
  }
  if (e.estado === "CORRIDA_FALLIDA") partes.push(el("button", { type: "button", className: "secundario", onclick: () => { c01 = c03 = false; intentar(() => accion("nuevo")); } }, "Empezar de nuevo"));
  poner(cont, partes, pintarEtapas(e));
}

function pintar(e) {
  for (const t of ["cuentas", "tasas"]) {
    const a = e.archivos[t], p = $("estado-" + t);
    p.className = a ? "listo" : "tenue";
    p.textContent = a ? `✔ ${a.nombre} (${num(Math.round(a.bytes / 1024))} KB)` : "Arrastre aquí el archivo o";
  }
  const ocupado = e.ocupado || subiendo;
  $("salir").disabled = ocupado;
  $("salir").title = ocupado ? "Espere a que termine el proceso en curso" : "";
  $("validar").disabled = ocupado || !(e.archivos.cuentas && e.archivos.tasas) || !["ESPERANDO_ARCHIVOS", "INSUMO_LISTO", "INSUMO_BLOQUEADO", "CORRIDA_FALLIDA"].includes(e.estado);
  for (const id of ["proceso", "mes", "anio", "consecutivo"]) $(id).disabled = ocupado || ["CALCULANDO", "GENERANDO", "REVISION_SIN_TASA", "CORRIDA_TERMINADA"].includes(e.estado);
  if (e.periodo && !$("mes").value && !$("consecutivo").value) {   // al recargar la página se recuperan los datos
    $("proceso").value = e.periodo.proceso; $("mes").value = e.periodo.etiqueta.slice(5); $("anio").value = e.periodo.etiqueta.slice(0, 4); $("consecutivo").value = e.periodo.consecutivo;
  }
  if (e.periodo) { $("periodo-texto").textContent = `Periodo: ${e.periodo.inicial} – ${e.periodo.final} (${e.periodo.dias} días) · archivo ${e.periodo.archivo}`; $("periodo-texto").hidden = false; }
  if (e.estado === "ESPERANDO_ARCHIVOS" && e.mensaje) mostrar("mensaje", e.mensaje);
  pintarRevision(e);
  pintarResultado(e);
}

let firma = "";
async function refrescar() {
  if (saliendo) return;
  try {
    estado = await api("/api/estado");
  } catch (err) { mostrar("mensaje", err.message); return; }
  const f = JSON.stringify(estado) + c01 + c03 + subiendo;
  if (f !== firma) { firma = f; pintar(estado); }
}

let saliendo = false;
async function salir() {
  if (!confirm("¿Salir de la herramienta? Los archivos ya generados quedan en la carpeta de salida.")) return;
  saliendo = true;
  try { await accion("cerrar"); } catch (err) { saliendo = false; mostrar("mensaje", err.message); return; }
  document.body.replaceChildren(el("p", { className: "despedida" }, "La herramienta se cerró. Ya puede cerrar esta ventana."));
  window.close();
}

async function iniciar() {
  const inicio = await api("/api/inicio");
  $("cabecera").append(el("span", null, `Analista: ${inicio.usuario}`),
    el("button", { id: "salir", type: "button", className: "secundario salir", onclick: salir }, "Salir"));
  poner($("avisos"), inicio.avisos.map((a) => el("p", { className: "aviso" }, a)));
  const hoy = new Date();
  $("mes").append(...MESES.map((n, i) => el("option", { value: String(i + 1).padStart(2, "0") }, n)));
  $("anio").value = hoy.getFullYear();
  for (const t of ["cuentas", "tasas"]) preparaZona(t);
  $("validar").addEventListener("click", validar);
  window.addEventListener("pagehide", () => navigator.sendBeacon(`/api/adios?t=${token}`, ""));
  await refrescar();
  setInterval(refrescar, 1000);
}
iniciar().catch((e) => mostrar("mensaje", e.message));
