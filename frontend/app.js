"use strict";
const $ = (id) => document.getElementById(id);
const AZUL = "#2a78d6", GRIS = "#b4b2ab", VERDE = "#0a7d33", ROJO = "#c22f2f";
let meta, datos, comparacion, detalleActual = null, pedido = 0;
const sim = { valor: null, obras: null }; // null = umbral original del escenario
const graficos = {};

const nf = (x, d = 0) => x == null ? "—" : Number(x).toLocaleString("es-EC", { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const escenario = () => meta.escenarios.find((e) => e.escenario === $("f-escenario").value);
const umbralValor = () => sim.valor ?? escenario().umbral_valor;
const umbralObras = () => sim.obras ?? escenario().umbral_obras;

async function api(ruta) {
  const r = await fetch(ruta, { cache: "no-store" });
  const cuerpo = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof cuerpo.detail === "string" ? cuerpo.detail : "Error al consultar el servidor.");
  return cuerpo;
}
function aviso(texto, error = false) {
  $("aviso").hidden = !texto; $("aviso").textContent = texto || ""; $("aviso").classList.toggle("error", error);
}
function grafico(id) {
  if (!graficos[id]) graficos[id] = echarts.init($(id));
  return graficos[id];
}

function parametros() {
  const p = new URLSearchParams({ escenario: $("f-escenario").value, estado: $("f-estado").value });
  for (const [clave, id] of [["categoria", "f-categoria"], ["precio_max", "f-precio"], ["rating_min", "f-rating"], ["libros_min", "f-libros"]])
    if ($(id).value !== "") p.set(clave, $(id).value);
  if (sim.valor != null) p.set("umbral_valor", sim.valor);
  if (sim.obras != null) p.set("umbral_obras", sim.obras);
  return p;
}

async function cargar() {
  const turno = ++pedido;
  $("contenido").classList.add("cargando"); aviso("Cargando…");
  try {
    const r = await api("/api/dashboard?" + parametros());
    if (turno !== pedido) return; // llegó una respuesta antigua
    datos = r; aviso(""); $("contenido").hidden = false;
    pintar();
  } catch (e) {
    if (turno === pedido) { aviso(e.message, true); $("contenido").hidden = true; }
  } finally {
    if (turno === pedido) $("contenido").classList.remove("cargando");
  }
}

function pintar() {
  pintarActivos(); pintarKpis(); pintarSimulador();
  const hay = datos.categorias.length > 0;
  $("vacio").hidden = hay; $("graficos").hidden = !hay;
  if (hay) { pintarRanking(); pintarDispersion(); }
  pintarTabla();
}

function pintarActivos() {
  const chips = ["Escenario: " + escenario().nombre];
  if ($("f-categoria").value) chips.push("Categoría: " + $("f-categoria").value);
  if ($("f-estado").value !== "todas") chips.push("Estado: " + $("f-estado").selectedOptions[0].text);
  if ($("f-precio").value) chips.push("Precio medio ≤ £" + $("f-precio").value);
  if ($("f-rating").value) chips.push("Valoración ≥ " + $("f-rating").value + "★");
  if ($("f-libros").value) chips.push("Libros ≥ " + $("f-libros").value);
  chips.push(`Regla: índice ≥ ${nf(umbralValor(), 2)} y obras ≥ ${nf(umbralObras())}` + (sim.valor != null || sim.obras != null ? " (SIMULADA)" : ""));
  $("activos").innerHTML = chips.map((c) => `<span class="chip">${esc(c)}</span>`).join("");
  const f = escenario().cargado_en;
  $("actualizado").textContent = "Datos cargados por el ETL: " + (f ? new Date(f).toLocaleString("es-EC") : "sin registro");
}

function pintarKpis() {
  const k = datos.kpis, v = k.variacion_base;
  const tarjetas = [
    ["Categorías evaluadas", nf(k.evaluadas), `de ${nf(k.total)} en la selección`],
    ["Categorías priorizadas", nf(k.priorizadas), "cumplen las dos condiciones"],
    ["Cumplimiento", k.cumplimiento == null ? "—" : nf(k.cumplimiento, 1) + " %", "priorizadas / evaluadas"],
    ["Índice de valor medio", nf(k.indice_medio, 3), "★ por £10 · priorizadas"],
    ["Libros priorizados", nf(k.libros_priorizados), k.cobertura_libros == null ? "—" : nf(k.cobertura_libros, 1) + " % de los libros"],
    ["Variación vs. base", (v > 0 ? "+" : "") + nf(v), `base original: ${nf(k.priorizadas_base)} priorizadas`],
  ];
  $("kpis").innerHTML = tarjetas.map(([t, n, s]) => `<div class="kpi"><span>${t}</span><b>${n}</b><small>${s}</small></div>`).join("");
  const sel = datos.categorias.filter((c) => c.priorizada);
  $("situacion").innerHTML = sel.length
    ? `<strong>Atención:</strong> la primera en la lista es <strong>${esc(sel[0].categoria)}</strong>; la priorizada más cercana a quedar fuera por valor es <strong>${esc(sel[sel.length - 1].categoria)}</strong> (índice ${nf(sel[sel.length - 1].indice_valor, 3)}).`
    : "<strong>Atención:</strong> con la selección actual no hay categorías priorizadas.";
}

const aSlider = (x, max) => Math.round(1000 * Math.log10(1 + x) / Math.log10(1 + max));
const deSlider = (p, max) => Math.round(Math.pow(10, (p / 1000) * Math.log10(1 + max)) - 1);

function pintarSimulador() {
  const e = escenario(), s = datos.simulacion;
  $("s-valor-r").max = Math.ceil(Math.max(e.indice_max, e.umbral_valor) * 10) / 10;
  if (document.activeElement !== $("s-valor-r")) $("s-valor-r").value = umbralValor();
  if (document.activeElement !== $("s-valor")) $("s-valor").value = umbralValor();
  if (document.activeElement !== $("s-obras-r")) $("s-obras-r").value = aSlider(umbralObras(), e.obras_max || 1);
  if (document.activeElement !== $("s-obras")) $("s-obras").value = umbralObras();
  const lista = (l) => l.length ? esc(l.join(", ")) : "ninguna";
  $("s-resultado").innerHTML = `
    <div class="dato">Selección original<b>${s.original}</b>índice ≥ ${nf(e.umbral_valor, 2)} · obras ≥ ${nf(e.umbral_obras)}</div>
    <div class="dato">Selección simulada<b>${s.simulada}</b>índice ≥ ${nf(umbralValor(), 2)} · obras ≥ ${nf(umbralObras())}</div>
    <div class="dato"><span class="et entra">▲ Pasan a cumplir (${s.entran.length})</span><br>${lista(s.entran)}</div>
    <div class="dato"><span class="et sale">▼ Dejan de cumplir (${s.salen.length})</span><br>${lista(s.salen)}</div>`;
}

function pintarRanking() {
  const filas = datos.categorias.filter((c) => c.evaluable || $("f-estado").value === "no_evaluables").sort((a, b) => b.indice_valor - a.indice_valor || a.categoria.localeCompare(b.categoria)).slice(0, 15).reverse();
  const g = grafico("g-ranking");
  g.resize();
  g.setOption({
    grid: { left: 8, right: 52, top: 52, bottom: 36, containLabel: true },
    legend: { top: 0, data: ["Priorizada", "No priorizada"] },
    tooltip: { formatter: (p) => { const c = filas[p.dataIndex]; return `<b>${esc(c.categoria)}</b><br>Índice ${nf(c.indice_valor, 3)}<br>${nf(c.rating_medio, 2)}★ · £${nf(c.precio_medio, 2)}<br>Obras ${nf(c.work_count)}<br>${c.priorizada ? "Priorizada" : c.evaluable ? "No priorizada" : "No evaluable"}`; } },
    xAxis: { type: "value", name: "★ por £10", nameLocation: "middle", nameGap: 24 },
    yAxis: { type: "category", data: filas.map((c) => c.categoria), axisLabel: { width: 130, overflow: "truncate" } },
    series: [["Priorizada", true, AZUL], ["No priorizada", false, GRIS]].map(([nombre, sel, color], i) => ({
      name: nombre, type: "bar", stack: "a", color, barMaxWidth: 18,
      data: filas.map((c) => (c.priorizada === sel ? c.indice_valor : "-")),
      label: { show: true, position: "right", formatter: (p) => nf(p.value, 2) },
      markLine: i ? undefined : { symbol: "none", lineStyle: { color: "#16161a", type: "dashed" }, label: { formatter: "umbral" }, data: [{ xAxis: umbralValor() }] },
    })),
  }, true);
  g.off("click"); g.on("click", (p) => p.componentType === "series" && abrirDetalle(filas[p.dataIndex].categoria));
}

function pintarDispersion() {
  const filas = datos.categorias.filter((c) => c.evaluable);
  const g = grafico("g-dispersion");
  g.resize();
  const minObras = Math.max(1, Math.min(umbralObras() || 1, ...filas.map((c) => c.work_count)));
  g.setOption({
    grid: { left: 12, right: 28, top: 36, bottom: 40, containLabel: true },
    legend: { top: 0 },
    tooltip: { formatter: (p) => p.data.c ? `<b>${esc(p.data.c.categoria)}</b><br>Obras ${nf(p.data.c.work_count)}<br>Índice ${nf(p.data.c.indice_valor, 3)}<br>Libros ${p.data.c.n_libros}` : "" },
    xAxis: { type: "log", name: "Obras en Open Library (escala logarítmica)", nameLocation: "middle", nameGap: 26, min: Math.pow(10, Math.floor(Math.log10(minObras))) },
    yAxis: { type: "value", name: "★ por £10", scale: true },
    series: [["Priorizada", true, AZUL, "circle"], ["No priorizada", false, GRIS, "diamond"]].map(([nombre, sel, color, forma], i) => ({
      name: nombre, type: "scatter", color, symbol: forma, symbolSize: 11,
      itemStyle: { borderColor: "#fff", borderWidth: 1 },
      data: filas.filter((c) => c.priorizada === sel).map((c) => ({ value: [Math.max(c.work_count, 1), c.indice_valor], c })),
      markLine: i ? undefined : { silent: true, symbol: "none", lineStyle: { color: "#16161a", type: "dashed" }, label: { show: false }, data: [{ yAxis: umbralValor() }, { xAxis: Math.max(umbralObras(), 1) }] },
    })),
  }, true);
  g.off("click"); g.on("click", (p) => p.data && p.data.c && abrirDetalle(p.data.c.categoria));
}

const estadoTexto = (c) => !c.evaluable ? '<span class="et">No evaluable</span>' : c.priorizada ? '<span class="et si">Priorizada</span>' : '<span class="et">No priorizada</span>';
function cambioTexto(c) {
  if (c.priorizada && !c.priorizada_original) return '<span class="et entra">▲ entra</span>';
  if (!c.priorizada && c.priorizada_original) return '<span class="et sale">▼ sale</span>';
  return "—";
}
function pintarTabla() {
  const cab = "<thead><tr><th>Prioridad</th><th class=t>Categoría</th><th class=t>Estado</th><th class=t>Simulación</th><th>Libros</th><th>Precio medio (£)</th><th>Valoración (★)</th><th>Índice</th><th>Obras</th></tr></thead>";
  const cuerpo = datos.categorias.map((c) => `<tr class="clic" tabindex="0" data-c="${esc(c.categoria)}"><td>${c.orden ?? "—"}</td><td class=t>${esc(c.categoria)}</td><td class=t>${estadoTexto(c)}</td><td class=t>${cambioTexto(c)}</td><td>${nf(c.n_libros)}</td><td>${nf(c.precio_medio, 2)}</td><td>${nf(c.rating_medio, 2)}</td><td>${nf(c.indice_valor, 3)}</td><td>${nf(c.work_count)}</td></tr>`).join("");
  $("tabla").innerHTML = cab + "<tbody>" + (cuerpo || "<tr><td class=t colspan=9>Sin resultados para esta selección.</td></tr>") + "</tbody>";
}

async function abrirDetalle(categoria, desplazar = true) {
  detalleActual = categoria;
  try {
    const libros = await api("/api/libros?" + new URLSearchParams({ categoria, escenario: $("f-escenario").value }));
    if (detalleActual !== categoria) return;
    $("detalle").hidden = false;
    $("d-titulo").textContent = "Detalle: " + categoria;
    $("d-resumen").textContent = `${libros.length} libros únicos · escenario ${escenario().nombre} · se muestran todos los libros de la categoría.`;
    const conteo = [1, 2, 3, 4, 5].map((r) => libros.filter((l) => l.rating === r).length);
    const g = grafico("g-detalle"); g.resize();
    g.setOption({ grid: { left: 8, right: 12, top: 20, bottom: 8, containLabel: true }, tooltip: {},
      xAxis: { type: "category", data: ["1★", "2★", "3★", "4★", "5★"] }, yAxis: { type: "value", name: "Libros", minInterval: 1 },
      series: [{ type: "bar", name: "Libros", data: conteo, color: AZUL, barMaxWidth: 48, label: { show: true, position: "top" } }] }, true);
    $("d-tabla").innerHTML = "<thead><tr><th class=t>Libro</th><th>Precio (£)</th><th>Precio base (£)</th><th>Valoración</th></tr></thead><tbody>" +
      libros.map((l) => `<tr><td class=t><a href="${/^https?:/.test(l.url_ficha) ? esc(l.url_ficha) : "#"}" target="_blank" rel="noopener">${esc(l.titulo)}</a></td><td>${nf(l.precio_gbp, 2)}${l.precio_base != null && l.precio_base !== l.precio_gbp ? ' <span class="et sale">modificado</span>' : ""}</td><td>${nf(l.precio_base, 2)}</td><td>${l.rating}★</td></tr>`).join("") + "</tbody>";
    if (desplazar) $("detalle").scrollIntoView({ behavior: "smooth" });
  } catch (e) { aviso(e.message, true); }
}
function cerrarDetalle() { detalleActual = null; $("detalle").hidden = true; }

const EFECTOS = { entra: "▲ Entra", sale: "▼ Sale", cambia_posicion: "Cambia de posición", cambian_valores: "Cambian sus valores", sin_cambios: "Sin cambios" };
async function cargarComparacion() {
  const variante = $("c-variante").value;
  try {
    comparacion = await api("/api/comparacion?variante=" + variante);
  } catch (e) { $("c-conclusion").textContent = e.message; return; }
  if (variante !== $("c-variante").value) return;
  $("c-resumen").innerHTML = comparacion.resumen.map((r) => `<div class="dato">${esc(r.nombre)}<b>${r.priorizadas} priorizadas</b>${nf(r.filas_crudas)} filas extraídas · ${nf(r.duplicados)} duplicados retirados · ${nf(r.libros_unicos)} libros</div>`).join("");
  const afectadas = comparacion.filas.filter((f) => f.efecto !== "sin_cambios");
  const cuenta = (e) => comparacion.filas.filter((f) => f.efecto === e).length;
  $("c-conclusion").innerHTML = afectadas.length
    ? `<strong>La variante modifica ${afectadas.length} categoría(s):</strong> entran ${cuenta("entra")}, salen ${cuenta("sale")}, cambian de posición ${cuenta("cambia_posicion")}.`
    : `<strong>Sin diferencias:</strong> las ${comparacion.filas.length} categorías conservan valores, selección y posición.`;
  // Se grafican las categorías afectadas y las priorizadas en base o variante.
  const filas = comparacion.filas.filter((f) => f.efecto !== "sin_cambios" || f.base?.priorizada_original)
    .sort((a, b) => (b.base?.indice_valor ?? 0) - (a.base?.indice_valor ?? 0)).slice(0, 20);
  const g = grafico("g-comparacion"); g.resize();
  g.setOption({
    grid: { left: 8, right: 12, top: 36, bottom: 8, containLabel: true }, legend: { top: 0 },
    tooltip: { trigger: "axis", valueFormatter: (v) => nf(v, 4) },
    xAxis: { type: "category", data: filas.map((f) => (f.efecto === "sale" ? "▼ " : f.efecto === "entra" ? "▲ " : "") + f.categoria), axisLabel: { rotate: 40, interval: 0, width: 110, overflow: "truncate" } },
    yAxis: { type: "value", name: "★ por £10" },
    series: [
      { name: "Base", type: "bar", color: GRIS, barGap: "10%", barMaxWidth: 16, data: filas.map((f) => f.base?.indice_valor), markLine: { symbol: "none", lineStyle: { color: "#16161a", type: "dashed" }, label: { formatter: "umbral", position: "insideEndTop" }, data: [{ yAxis: meta.escenarios[0].umbral_valor }] } },
      { name: "Variante", type: "bar", color: AZUL, barMaxWidth: 16, data: filas.map((f) => f.variante?.indice_valor) },
    ],
  }, true);
  const mostrar = afectadas.length ? afectadas : filas;
  const par = (f, c, d) => `${nf(f.base?.[c], d)} → ${nf(f.variante?.[c], d)}`;
  let html = "<thead><tr><th class=t>Categoría</th><th class=t>Efecto</th><th>Libros</th><th>Precio medio (£)</th><th>Índice</th><th>Posición</th></tr></thead><tbody>" +
    mostrar.map((f) => `<tr><td class=t>${esc(f.categoria)}</td><td class=t><span class="et ${f.efecto}">${EFECTOS[f.efecto]}</span></td><td>${par(f, "n_libros", 0)}</td><td>${par(f, "precio_medio", 2)}</td><td>${par(f, "indice_valor", 4)}</td><td>${par(f, "orden_original", 0)}</td></tr>`).join("") + "</tbody>";
  if (comparacion.libros_distintos.length)
    html += "<thead><tr><th class=t colspan=4>Registro que explica la diferencia</th><th>Precio base (£)</th><th>Precio variante (£)</th></tr></thead><tbody>" +
      comparacion.libros_distintos.map((l) => `<tr><td class=t colspan=4>${esc(l.titulo)} (${esc(l.categoria)})</td><td>${nf(l.precio_base, 2)}</td><td>${nf(l.precio_variante, 2)}</td></tr>`).join("") + "</tbody>";
  $("c-tabla").innerHTML = html;
}

let temporizador;
const diferir = () => { clearTimeout(temporizador); temporizador = setTimeout(cargar, 250); };
function limpiarSim() { sim.valor = sim.obras = null; }

async function iniciar(conservar = false) {
  aviso("Cargando…");
  try {
    meta = await api("/api/meta");
  } catch (e) { aviso(e.message, true); $("contenido").hidden = true; return; }
  const previo = { e: $("f-escenario").value, c: $("f-categoria").value };
  $("f-escenario").innerHTML = meta.escenarios.map((e) => `<option value="${esc(e.escenario)}">${esc(e.nombre)}</option>`).join("");
  $("f-categoria").innerHTML = '<option value="">Todas</option>' + meta.categorias.map((c) => `<option>${esc(c)}</option>`).join("");
  if (conservar && previo.e) { $("f-escenario").value = previo.e; $("f-categoria").value = previo.c; }
  $("contenido").hidden = false;
  await cargar(); cargarComparacion();
  if (detalleActual) abrirDetalle(detalleActual, false);
}

$("f-escenario").onchange = () => { limpiarSim(); cargar(); if (detalleActual) abrirDetalle(detalleActual, false); };
$("f-categoria").onchange = () => { cargar(); $("f-categoria").value ? abrirDetalle($("f-categoria").value, false) : cerrarDetalle(); };
$("f-estado").onchange = cargar;
for (const id of ["f-precio", "f-rating", "f-libros"]) $(id).oninput = diferir;
$("s-valor-r").oninput = (e) => { sim.valor = +e.target.value; diferir(); };
$("s-valor").oninput = (e) => { sim.valor = e.target.value === "" ? null : Math.max(0, +e.target.value); diferir(); };
$("s-obras-r").oninput = (e) => { sim.obras = deSlider(+e.target.value, escenario().obras_max || 1); diferir(); };
$("s-obras").oninput = (e) => { sim.obras = e.target.value === "" ? null : Math.max(0, +e.target.value); diferir(); };
$("btn-orig").onclick = () => { limpiarSim(); cargar(); };
$("btn-reset").onclick = () => {
  for (const id of ["f-categoria", "f-precio", "f-rating", "f-libros"]) $(id).value = "";
  $("f-estado").value = "todas"; $("f-escenario").value = "base";
  limpiarSim(); cerrarDetalle(); cargar();
};
$("btn-actualizar").onclick = () => iniciar(true);
$("btn-volver").onclick = () => { cerrarDetalle(); if ($("f-categoria").value) { $("f-categoria").value = ""; cargar(); } window.scrollTo({ top: 0, behavior: "smooth" }); };
$("c-variante").onchange = cargarComparacion;
$("tabla").onclick = (e) => { const tr = e.target.closest("tr[data-c]"); if (tr) abrirDetalle(tr.dataset.c); };
$("tabla").onkeydown = (e) => { if (e.key === "Enter") $("tabla").onclick(e); };
window.addEventListener("resize", () => Object.values(graficos).forEach((g) => g.resize()));
iniciar();
