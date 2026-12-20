// CIRCULA — interfaz (hilo principal). El trabajo pesado ocurre en js/worker.js.
// El formulario se construye desde catalog().groups / catalog().fields: no hay campos del modelo codificados aquí.
const $ = (id) => document.getElementById(id);
const worker = new Worker(new URL("./worker.js?v=0.3.0", import.meta.url), { type: "module" });
const OVR = "feedstock.overrides.", GOVR = "lca.grid_overrides.";
// solo se guarda lo que difiere del valor que pondría el programa: así una versión nueva del catálogo no queda
// tapada por valores por defecto antiguos guardados en el navegador (v1 guardaba todos los campos)
const LS_KEY = "circula.cfg.v2", LS_KEY_V1 = "circula.cfg.v1";
const state = { catalog: null, fields: [], extra: {}, ready: false, busy: false, validation: null,
  hasResults: false, figUrls: [], vtimer: null, stimer: null,
  caseId: null, caseModified: false, caseFlag: false, snapshot: null, touched: new Set() };
// campos de proyecto que el usuario ya revisó (aunque deje el valor por defecto): solo en este navegador
const LS_TOUCHED = "circula.touched.v1";
try { state.touched = new Set(JSON.parse(localStorage.getItem(LS_TOUCHED) || "[]")); } catch (_) { /* sin almacenamiento */ }
function touch(key) {
  const f = fieldByKey(key);
  if (!f || f.kind !== "project" || state.touched.has(key)) return;
  state.touched.add(key);
  try { localStorage.setItem(LS_TOUCHED, JSON.stringify([...state.touched])); } catch (_) { /* sin almacenamiento */ }
}

// ------------------------------------------------------------------ utilidades
function toast(msg, ms = 6000) {
  const t = $("toast");
  t.textContent = msg; t.hidden = false;
  clearTimeout(t._h); t._h = setTimeout(() => (t.hidden = true), ms);
}
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const setBar = (id, p) => ($(id).style.width = `${Math.round(100 * Math.max(0, Math.min(1, p || 0)))}%`);
const clone = (o) => JSON.parse(JSON.stringify(o));
function getPath(o, key) { return key.split(".").reduce((a, k) => (a == null ? undefined : a[k]), o); }
function setPath(o, key, v) {
  const ks = key.split("."); let a = o;
  for (let i = 0; i < ks.length - 1; i++) { if (a[ks[i]] == null || typeof a[ks[i]] !== "object") a[ks[i]] = {}; a = a[ks[i]]; }
  a[ks[ks.length - 1]] = v;
}
function delPath(o, key) {
  const ks = key.split("."), a = getPath(o, ks.slice(0, -1).join("."));
  if (ks.length === 1) delete o[key]; else if (a && typeof a === "object") delete a[ks[ks.length - 1]];
}
function mergeDeep(a, b) {
  for (const [k, v] of Object.entries(b || {})) {
    if (v && typeof v === "object" && !Array.isArray(v) && a[k] && typeof a[k] === "object" && !Array.isArray(a[k])) mergeDeep(a[k], v);
    else a[k] = v;
  }
  return a;
}
function fmtNum(v) {
  if (typeof v !== "number" || !isFinite(v)) return v == null ? "—" : String(v);
  const a = Math.abs(v);
  if (a !== 0 && (a >= 1e6 || a < 1e-3)) return v.toExponential(3);
  return v.toLocaleString("es", { maximumSignificantDigits: 4 });
}
function download(name, data, mime) {
  const url = URL.createObjectURL(new Blob([data], { type: mime }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

// ------------------------------------------------------------------ opciones y valores por defecto
function optionsFor(f) {
  const cat = state.catalog;
  let o = f.options;
  if (!o && f.key === "feedstock.id") o = Object.fromEntries(Object.entries(cat.feedstocks).map(([k, v]) => [k, v.name]));
  if (!o && f.key === "lca.grid") o = Object.fromEntries(Object.entries(cat.grids).map(([k, v]) => [k, v.name]));
  if (!o) return [];
  const ver = new Set((cat.verification_only || {})[f.key] || []);
  const opts = optionsList(o);
  for (const x of opts) if (ver.has(x.value)) x.group = cat.verification_group_label || "Casos de verificación";
  return opts;
}
function optionsList(o) {
  if (Array.isArray(o)) {
    return o.map((x) => Array.isArray(x) ? { value: x[0], label: x[1] ?? x[0] }
      : typeof x === "object" && x ? { value: x.value ?? x.id ?? x.key, label: x.label ?? x.name ?? x.value ?? x.id }
      : { value: x, label: x });
  }
  return Object.entries(o).map(([value, label]) => ({ value, label: typeof label === "object" && label ? (label.label ?? label.name ?? value) : label }));
}
const defaultOf = (f) => (f.default !== undefined ? f.default : getPath(state.catalog.defaults || {}, f.key));

// ------------------------------------------------------------------ construcción del formulario
function buildForm() {
  const cat = state.catalog;
  state.fields = cat.fields;
  const root = $("form");
  root.innerHTML = "";
  cat.groups.forEach((g, gi) => {
    const fields = cat.fields.filter((f) => f.group === g.key);
    if (!fields.length) return;
    const det = document.createElement("details");
    det.className = "group"; det.dataset.group = g.key;
    if (gi === 0) det.open = true;
    det.innerHTML = `<summary>${esc(g.label)}</summary>${g.description ? `<p class="gdesc">${esc(g.description)}</p>` : ""}<div class="fgrid"></div>`;
    const grid = det.querySelector(".fgrid");
    for (const f of fields) grid.appendChild(buildField(f));
    root.appendChild(det);
  });
}

function buildField(f) {
  const wrap = document.createElement("div");
  wrap.className = "field" + (f.type === "bool" ? " chk" : "");
  wrap.dataset.key = f.key;
  const unit = (f.unit ? ` <span class="unit">(${esc(f.unit)})</span>` : "") + ` <span class="ktag"></span>`;
  const help = `<span class="help">${esc(f.help || "")}${f.source ? ` <i>Fuente: ${esc(f.source)}</i>` : ""}</span>`;
  const attrs = (extra = "") => `data-key="${esc(f.key)}" ${f.min != null ? `min="${f.min}"` : ""} ${f.max != null ? `max="${f.max}"` : ""} ${f.step != null ? `step="${f.step}"` : 'step="any"'} ${extra}`;
  let ctl = "";
  if (f.type === "range") {
    ctl = `<span class="pair"><input type="number" ${attrs('data-idx="0" aria-label="mínimo"')}><input type="number" ${attrs('data-idx="1" aria-label="máximo"')}></span>`;
  } else if (f.type === "select") {
    const opts = optionsFor(f), html = (o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`;
    const main = opts.filter((o) => !o.group), grouped = opts.filter((o) => o.group);
    ctl = `<select data-key="${esc(f.key)}">${main.map(html).join("")}${grouped.length
      ? `<optgroup label="${esc(grouped[0].group)}">${grouped.map(html).join("")}</optgroup>` : ""}</select>`;
  } else if (f.type === "bool") {
    ctl = `<input type="checkbox" data-key="${esc(f.key)}">`;
  } else if (f.type === "text") {
    ctl = `<input type="text" data-key="${esc(f.key)}">`;
  } else {
    ctl = `<input type="number" ${attrs()}>`;
  }
  wrap.innerHTML = f.type === "bool"
    ? `${ctl}<span class="lbl">${esc(f.label)}${unit}</span>${help}`
    : `<label><span class="lbl">${esc(f.label)}${unit}</span>${ctl}</label>${help}`;
  wrap.addEventListener("input", onFieldInput);
  wrap.addEventListener("change", onFieldInput);
  return wrap;
}

// ------------------------------------------------------------------ leer y escribir valores
function inputsOf(f) { return [...document.querySelectorAll(`[data-key="${CSS.escape(f.key)}"]`)].filter((e) => e.tagName !== "DIV"); }

function setFieldValue(f, v) {
  const ins = inputsOf(f);
  if (!ins.length) return;
  if (f.type === "range") {
    ins.forEach((el) => { const x = Array.isArray(v) ? v[Number(el.dataset.idx)] : null; el.value = x == null ? "" : x; });
  } else if (f.type === "bool") ins[0].checked = !!v;
  else if (f.type === "select") {
    const el = ins[0]; const s = v == null ? "" : String(v);
    if ([...el.options].some((o) => o.value === s)) el.value = s;
  } else ins[0].value = v == null ? "" : v;
}

function readFieldValue(f) {
  const ins = inputsOf(f);
  if (!ins.length) return undefined;
  if (f.type === "range") {
    const vals = ins.map((e) => e.value === "" ? NaN : Number(e.value));
    return vals.some((x) => isNaN(x)) ? undefined : vals;
  }
  if (f.type === "bool") return ins[0].checked;
  if (f.type === "select") {
    const d = defaultOf(f), v = ins[0].value;
    return typeof d === "number" && v !== "" ? Number(v) : v;
  }
  if (f.type === "text") return ins[0].value;
  return ins[0].value === "" ? undefined : Number(ins[0].value);
}

// cfg anidado: base importada/oculta + valores del formulario (claves con puntos)
function collectCfg() {
  const cfg = clone(state.extra || {});
  if (state.catalog.defaults && state.catalog.defaults.config_version != null && cfg.config_version == null) {
    cfg.config_version = state.catalog.defaults.config_version;
  }
  for (const f of state.fields) {
    const v = readFieldValue(f);
    if (v !== undefined) setPath(cfg, f.key, v);
  }
  if (state.caseId) { cfg.case_id = state.caseId; cfg.case_modified = state.caseModified; }
  else { delete cfg.case_id; delete cfg.case_modified; }
  // un override vacío no debe arrastrar el valor importado
  for (const f of state.fields) if (readFieldValue(f) === undefined && f.key.startsWith(OVR)) {
    const o = getPath(cfg, OVR.slice(0, -1)); if (o) delete o[f.key.slice(OVR.length)];
  }
  return cfg;
}

function applyCfg(cfg) {
  const cat = state.catalog;
  state.extra = clone(cfg || {});
  const id = getPath(cfg, "feedstock.id") ?? getPath(cat.defaults || {}, "feedstock.id");
  const loc = (cat.locations || {})[getPath(cfg, "location") || ""] || null;
  const gid = getPath(cfg, "lca.grid") ?? (loc && loc.grid) ?? getPath(cat.defaults || {}, "lca.grid");
  for (const f of state.fields) {
    let v = getPath(cfg, f.key);
    if (v === undefined && f.key === "lca.grid") v = gid;
    if (v === undefined && locPrice(loc, f)) v = locPrice(loc, f).value;
    if (v === undefined && f.key.startsWith(OVR) && cat.feedstocks[id]) v = cat.feedstocks[id].props[f.key.slice(OVR.length)];
    if (v === undefined && f.key.startsWith(GOVR) && cat.grids[gid]) v = cat.grids[gid].props[f.key.slice(GOVR.length)];
    setFieldValue(f, v !== undefined ? v : defaultOf(f));
  }
  markEdited();
}

function fillOverrides(id, gridOnly = false) {
  const cat = state.catalog;
  const fs = gridOnly ? null : cat.feedstocks[id];
  const gp = cat.grids[getPath(collectCfg(), "lca.grid")];
  for (const f of state.fields) {
    if (f.key.startsWith(OVR) && fs) setFieldValue(f, fs.props[f.key.slice(OVR.length)]);
    else if (f.key.startsWith(GOVR) && gp) setFieldValue(f, gp.props[f.key.slice(GOVR.length)]);
  }
}

// ------------------------------------------------------------------ ubicación y etiquetas de los campos
const fieldByKey = (k) => state.fields.find((f) => f.key === k);
const valOf = (k) => { const f = fieldByKey(k); return f ? readFieldValue(f) : undefined; };
const curLoc = () => (state.catalog.locations || {})[valOf("location") || ""] || null;
const locPrice = (loc, f) => (loc && f.param && loc.prices ? loc.prices[f.param] : null) || null;
function same(a, b) {
  const nul = (x) => x === undefined || x === null || x === "";
  if (nul(a) && nul(b)) return true;
  if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
  return JSON.stringify(a) === JSON.stringify(b);
}
// valor que el programa pondría solo (caso, residuo, red, ubicación o valor por defecto)
function refValue(f) {
  if (state.caseId && state.snapshot) return state.snapshot[f.key];
  const cat = state.catalog, loc = curLoc();
  if (f.key.startsWith(OVR)) { const fs = cat.feedstocks[valOf("feedstock.id")]; return fs ? fs.props[f.key.slice(OVR.length)] : undefined; }
  if (f.key.startsWith(GOVR)) { const g = cat.grids[valOf("lca.grid")]; return g ? g.props[f.key.slice(GOVR.length)] : undefined; }
  if (f.key === "lca.grid" && loc && loc.grid) return loc.grid;
  const lp = locPrice(loc, f);
  return lp ? lp.value : defaultOf(f);
}
const TAGS = { ok: "Catálogo verificado", calc: "Calculado con datos publicados", local: "Dato local: revise", todo: "Complete: dato de su proyecto",
  assume: "Supuesto del caso de estudio", edited: "Editado por usted", model: "Modelo", case: "Del caso de validación" };
function tagFor(f, edited) {
  const cat = state.catalog, v = readFieldValue(f);
  if (f.kind === "project" && !state.caseId && (edited || state.touched.has(f.key))) return ["edited", "Completado por usted"];
  if (f.kind === "optional" && !state.caseId && v) return ["edited", "Completado por usted"];
  if (edited) return ["edited", TAGS.edited];
  if (state.caseId) return f.kind === "model" ? ["model", TAGS.model] : ["case", TAGS.case];
  if (f.kind === "project") return ["req", TAGS.todo];
  if (f.kind === "assumption") return ["assume", TAGS.assume];   // dato de planta: supuesto declarado si no se cambia
  if (f.kind === "optional") return ["model", "Opcional"];
  if (f.kind === "feedstock") {
    const fs = cat.feedstocks[valOf("feedstock.id")], prop = f.key.slice(OVR.length);
    if (prop === "HHV_MJ_kg" && (v === undefined || v === null)) return ["local", "Estimado con Channiwala y Parikh: revise"];
    const ok = fs && (fs.verified || (fs.verified_props || []).includes(prop));
    return ok ? ["ok", TAGS.ok] : ["local", "Catálogo sin verificar: revise"];
  }
  if (f.kind === "local") {
    const loc = curLoc(), gid = valOf("lca.grid"), gv = (cat.grid_verified_props || {})[gid] || [];
    if (f.key === "lca.grid") return loc && loc.grid === v && gv.length ? ["ok", "Red del país elegido"] : ["local", TAGS.local];
    if (f.key.startsWith(GOVR)) {
      const gp = f.key.slice(GOVR.length);
      if ((cat.grids[gid] || {}).verified || gv.includes(gp)) return ["ok", TAGS.ok];
      if (((cat.grid_calculated_props || {})[gid] || []).includes(gp)) return ["calc", TAGS.calc];   // calculado con datos publicados: no cuenta como por revisar
      return ["local", TAGS.local];
    }
    const lp = locPrice(loc, f);
    return lp && lp.verified && same(v, lp.value) ? ["ok", TAGS.ok] : ["local", TAGS.local];
  }
  return ["model", TAGS.model];
}
function renderTodo() {
  const box = $("todo");
  if (!box) return;
  if (state.caseId) {
    box.innerHTML = `<b>Caso de validación cargado:</b> los datos vienen del artículo. Para su estudio, elija «Ninguno (configuración propia)».`;
    box.className = "todo case"; return;
  }
  const pend = state.fields.filter((f) => f.kind === "project" && document.querySelector(`.field[data-key="${CSS.escape(f.key)}"] .ktag.req`));
  const nLocal = document.querySelectorAll("#form .field .ktag.local").length;
  box.className = "todo" + (pend.length ? "" : " done");
  box.innerHTML = (pend.length
    ? `<b>Le faltan ${pend.length} datos de su proyecto:</b> ` + pend.map((f) => `<a href="#" data-goto="${esc(f.key)}">${esc(f.label)}</a>`).join(" · ")
    : `<b>Datos de su proyecto completos.</b>`) +
    (document.querySelector("#form .field .ktag.assume")
      ? `<br><span class="hint">Los datos de planta que no cambie se tratan como supuestos de un caso de estudio (planta hipotética de referencia): el manuscrito los declara en una tabla y analiza la escala y las horas de operación.</span>` : "") +
    (nLocal ? `<br><span class="hint">${nLocal} valores locales o del catálogo sin fuente verificada para su país: revíselos (etiqueta naranja).</span>` : "") +
    `<div class="legend">${[["ok", "ok"], ["calc", "calc"], ["local", "local"], ["req", "todo"], ["assume", "assume"], ["edited", "edited"], ["model", "model"]].map(([c, k]) => `<span class="ktag ${c}">${TAGS[k]}</span>`).join(" ")}</div>`;
  for (const det of document.querySelectorAll("#form details.group")) {   // recuento visible con el grupo cerrado
    let sum = det.querySelector("summary .gcount");
    if (!sum) { sum = document.createElement("span"); sum.className = "gcount"; det.querySelector("summary").appendChild(sum); }
    const nr = det.querySelectorAll(".field .ktag.req").length, nl = det.querySelectorAll(".field .ktag.local").length;
    sum.innerHTML = (nr ? ` <span class="ktag req">${nr} por completar</span>` : "") + (nl ? ` <span class="ktag local">${nl} por revisar</span>` : "");
  }
  box.querySelectorAll("a[data-goto]").forEach((a) => a.onclick = (ev) => {
    ev.preventDefault();
    const el = document.querySelector(`.field[data-key="${CSS.escape(a.dataset.goto)}"]`);
    if (!el) return;
    const det = el.closest("details"); if (det) det.open = true;
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    const inp = el.querySelector("input, select"); if (inp) inp.focus();
  });
}
function applyLocation(lid) {
  const loc = (state.catalog.locations || {})[lid];
  if (!loc) return;
  if (loc.grid) setFieldValue(fieldByKey("lca.grid"), loc.grid);
  fillOverrides(valOf("feedstock.id"), true);
  const n = [];
  for (const f of state.fields) if (f.kind === "local" && f.param) {
    const lp = locPrice(loc, f);
    setFieldValue(f, lp ? lp.value : defaultOf(f));
    if (lp) n.push(f.label);
  }
  toast(`Ubicación «${loc.name}»: red eléctrica cargada` + (n.length ? ` y ${n.length} precios locales con fuente.` :
    ". Aún no hay precios locales con fuente para este país: revise los marcados en naranja."), 8000);
}

function markEdited() {
  for (const f of state.fields) {
    const el = document.querySelector(`.field[data-key="${CSS.escape(f.key)}"]`);
    if (!el) continue;
    const v = readFieldValue(f);
    const edited = !same(v, refValue(f)) && !(f.kind === "feedstock" && v === undefined);
    el.classList.toggle("edited", edited);
    const [cls, txt] = tagFor(f, edited);
    const tg = el.querySelector(".ktag");
    if (tg) { tg.className = `ktag ${cls}`; tg.textContent = txt; }
    const bad = f.type !== "range" && f.type === "number" && v !== undefined &&
      ((f.min != null && v < f.min) || (f.max != null && v > f.max));
    const badR = f.type === "range" && Array.isArray(v) && (v[0] > v[1] || (f.min != null && v[0] < f.min) || (f.max != null && v[1] > f.max));
    el.classList.toggle("bad", !!(bad || badR));
  }
  renderTodo();
}

// ------------------------------------------------------------------ casos de validación
// Los casos vienen de catalog().cases (circula/cases.py): nada de ellos está escrito aquí.
const snapshotForm = () => Object.fromEntries(state.fields.map((f) => [f.key, clone({ v: readFieldValue(f) }).v]));
const fmtVal = (v, unit) => {
  if (Array.isArray(v)) return v.map(fmtNum).join(" – ") + (unit ? ` ${unit}` : "");
  if (typeof v === "boolean") return v ? "sí" : "no";
  if (typeof v === "number") return fmtNum(v) + (unit ? ` ${unit}` : "");
  return v == null ? "—" : String(v);
};
function citeHtml(c) {
  return esc(c).replace(/\*([^*]+)\*/g, "<i>$1</i>")
    .replace(/(https?:\/\/[^\s<]+)/g, (u) => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`);
}

function buildCaseSelector() {
  const sel = $("case-select");
  for (const [id, c] of Object.entries(state.catalog.cases || {})) {
    sel.appendChild(Object.assign(document.createElement("option"), { value: id, textContent: `${c.short}: ${c.title}` }));
  }
  sel.disabled = !state.ready;
  sel.onchange = () => (sel.value ? applyCase(sel.value) : clearCase());
}

function renderCaseCard() {
  const card = $("case-card"), c = state.caseId && state.catalog.cases[state.caseId];
  if (!c) { card.hidden = true; card.innerHTML = ""; return; }
  const units = Object.fromEntries(state.fields.map((f) => [f.key, f.unit]));
  const art = c.provenance.filter((p) => p.origin === "article").length;
  const shown = (p) => {   // en los campos de selección (residuo, red) se muestra el nombre, no el id
    const f = state.fields.find((x) => x.key === p.key);
    const o = f && f.type === "select" ? optionsFor(f).find((x) => String(x.value) === String(p.value)) : null;
    return o ? o.label : p.value;
  };
  const sl = state.catalog.status_labels || {};
  const chip = (p) => p.param_status ? ` <span class="tag ok">${esc(sl[p.param_status] || p.param_status)}</span>` : "";
  const rows = c.provenance.map((p) => `<tr><td>${esc(p.label)}</td><td class="num">${esc(fmtVal(shown(p), units[p.key] || ""))}</td>
    <td>${p.origin === "article" ? `Artículo: ${esc(p.source)}` : "Supuesto de CIRCULA"}${chip(p)}</td><td>${esc(p.note || "")}</td></tr>`).join("");
  const bp = Object.values(state.catalog.backed_params || {});
  const brows = bp.map((q) => `<tr><td>${esc(q.label)}</td><td class="num">${esc(fmtVal(q.value, q.unit))}</td>
    <td><span class="tag ok">${esc(sl[q.status] || q.status)}</span></td><td>${esc(q.source)}</td></tr>`).join("");
  card.innerHTML = `<h3>${esc(c.short)}</h3>
    <p>${esc(c.title)}</p>
    <p class="cite">${citeHtml(c.citation)}<br>DOI: <a href="https://doi.org/${esc(c.doi)}" target="_blank" rel="noopener">${esc(c.doi)}</a>
      · <span class="tag ${c.verified ? "ok" : "no"}">${c.verified ? "cifras publicadas contrastadas con el PDF" : "cifras publicadas sin contrastar con el PDF"}</span></p>
    <p>${esc(c.description)}</p>
    <b>Diferencias de alcance</b><ul>${c.scope_notes.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
    <details><summary>Procedencia de los parámetros (${art} del artículo, ${c.provenance.length - art} supuestos de CIRCULA)</summary>
      <div class="tbl"><table><thead><tr><th>Parámetro</th><th>Valor cargado</th><th>Origen</th><th>Nota</th></tr></thead><tbody>${rows}</tbody></table></div></details>
    <details><summary>Parámetros del modelo calibrados con datos publicados o de literatura (${bp.length}; comunes a todos los casos)</summary>
      <div class="tbl"><table><thead><tr><th>Parámetro</th><th>Valor</th><th>Estado</th><th>Fuente</th></tr></thead><tbody>${brows}</tbody></table></div></details>
    <p class="hint">Se comparan ${c.reported.length} resultados publicados (factor de tolerancia ${esc(c.tolerance)} en las métricas de magnitud).</p>`;
  card.hidden = false;
}

function syncCaseUI() {
  const c = state.caseId && state.catalog.cases[state.caseId];
  $("case-select").value = c ? state.caseId : "";
  const m = $("case-mod");
  m.hidden = !(c && state.caseModified);
  if (c) m.innerHTML = `<b>Caso modificado.</b> Configuración basada en el caso ${esc(c.short)}, modificada por el usuario: los resultados se compararán con el artículo, pero la comparación no se presentará como validación.`;
  renderCaseCard();
}

function refreshCaseModified() {
  if (!state.caseId || !state.snapshot) return;
  const cur = snapshotForm();
  state.caseModified = state.caseFlag || state.fields.some((f) => JSON.stringify(cur[f.key]) !== JSON.stringify(state.snapshot[f.key]));
  syncCaseUI();
}

function applyCase(id) {
  const c = state.catalog.cases[id];
  if (!c) return;
  state.caseId = id; state.caseFlag = false; state.caseModified = false;
  applyCfg(clone(c.config));
  state.snapshot = snapshotForm();
  syncCaseUI(); markEdited();
  state.validation = null; saveLocal(); requestValidate(false); updateButtons();
  toast(`Caso «${c.short}» cargado: se aplicaron todos los parámetros de su artículo.`);
}

function clearCase() {
  state.caseId = null; state.caseModified = false; state.caseFlag = false; state.snapshot = null;
  syncCaseUI(); markEdited(); saveLocal();
  toast("Configuración propia: se conservan los valores del formulario sin caso de validación.");
}

// aplica una configuración completa (importada, guardada o por defecto), restaurando el caso si lo trae
// configuraciones guardadas antes de config_version 2: el caudal era siempre tal como se recibe (base húmeda);
// misma regla que pipeline._migrate_feed_basis
function migrateCfg(cfg) {
  if (!cfg || cfg.config_version == null || Number(cfg.config_version) >= 2) return cfg;
  cfg = clone(cfg);
  cfg.process = cfg.process || {};
  if (cfg.process.feed_basis === undefined) cfg.process.feed_basis = "wet";
  const dv = state.catalog.defaults && state.catalog.defaults.config_version;
  if (dv != null) cfg.config_version = dv;
  return cfg;
}

function restoreCfg(cfg) {
  cfg = migrateCfg(cfg);
  const id = cfg && cfg.case_id, c = id && state.catalog.cases[id];
  if (c) {
    applyCfg(clone(c.config));
    state.caseId = id; state.snapshot = snapshotForm(); state.caseFlag = false;
    applyCfg(mergeDeep(clone(c.config), cfg));   // lo guardado solo trae lo que difiere del caso
    state.caseFlag = !!cfg.case_modified;
    state.caseModified = state.caseFlag;
    refreshCaseModified();
  } else {
    applyCfg(cfg || {});
    state.caseId = null; state.caseModified = false; state.caseFlag = false; state.snapshot = null;
  }
  syncCaseUI(); markEdited();
}

// ------------------------------------------------------------------ eventos del formulario
function onFieldInput(ev) {
  const key = ev.target.dataset && ev.target.dataset.key;
  if (key === "feedstock.id" && ev.type === "change") fillOverrides(ev.target.value);
  if (key === "lca.grid" && ev.type === "change") fillOverrides(getPath(collectCfg(), "feedstock.id"), true);
  if (key === "location" && ev.type === "change") applyLocation(ev.target.value);
  if (key && ev.type === "change" && !(key === "location" && !ev.target.value)) touch(key);
  refreshCaseModified();
  markEdited();
  state.validation = null;
  updateButtons();
  saveLocal();
  clearTimeout(state.vtimer);
  if (state.ready) state.vtimer = setTimeout(() => requestValidate(false), 700);
}

// campos que fijan el contexto de los demás (residuo, ubicación, red): se guardan siempre
const LS_ALWAYS = new Set(["feedstock.id", "location", "lca.grid"]);
function localCfg() {
  const cfg = collectCfg();
  for (const f of state.fields) {
    if (LS_ALWAYS.has(f.key) || state.touched.has(f.key)) continue;
    if (same(readFieldValue(f), refValue(f))) delPath(cfg, f.key);
  }
  return cfg;
}
function saveLocal() {
  clearTimeout(state.stimer);
  state.stimer = setTimeout(() => { try { localStorage.setItem(LS_KEY, JSON.stringify(localCfg())); } catch (_) { /* sin almacenamiento */ } }, 400);
}
// v1 guardaba todos los campos, sin distinguir los editados: se descartan los valores del catálogo (parámetros con
// fuente, precios, red y composición del residuo) y se conservan residuo, ubicación, rangos, objetivos y datos de planta
function fromV1(cfg) {
  let n = 0;
  for (const f of state.fields) {
    const drop = (f.kind === "model" || f.kind === "local" || f.kind === "feedstock") &&
      (f.param || f.key.startsWith(OVR) || f.key.startsWith(GOVR));
    if (drop && getPath(cfg, f.key) !== undefined) { delPath(cfg, f.key); n++; }
  }
  if (n) toast("Se actualizaron los parámetros del modelo, los precios y la composición del residuo a la versión actual del " +
    "catálogo; la configuración guardada en este navegador era de una versión anterior. Se conservan el residuo, la ubicación, " +
    "los rangos y los objetivos.", 12000);
  return cfg;
}
function loadLocal() {
  try {
    const s = localStorage.getItem(LS_KEY);
    if (s) return JSON.parse(s);
    const s1 = localStorage.getItem(LS_KEY_V1);
    if (!s1) return null;
    localStorage.removeItem(LS_KEY_V1);
    return fromV1(JSON.parse(s1));
  } catch (_) { return null; }
}

// ------------------------------------------------------------------ estado de los botones
function updateButtons() {
  const ready = state.ready, busy = state.busy;
  const hasErr = state.validation && !state.validation.ok;
  for (const id of ["b-defaults", "b-export-cfg", "b-validate"]) $(id).disabled = !ready || busy;
  $("f-cfg").disabled = !ready || busy;
  $("b-run").disabled = !ready || busy || !!hasErr;
  $("b-docx").disabled = !ready || busy || !state.hasResults;
  $("b-supp").disabled = !ready || busy || !state.hasResults;
  $("b-zip").disabled = !ready || busy || !state.hasResults;
  $("b-reg").disabled = !ready || busy || !state.hasResults;
  $("b-run").title = hasErr ? "Corrija los errores de validación para ejecutar" : "";
}
function setBusy(b) { state.busy = b; updateButtons(); }

// ------------------------------------------------------------------ validación
function requestValidate(explicit) {
  if (!state.ready) return;
  state.explicitValidate = explicit;
  worker.postMessage({ cmd: "validate", cfg: collectCfg() });
}
function showValidation(r) {
  state.validation = r;
  const box = $("vbox");
  let h = "";
  if (r.errors && r.errors.length) h += `<div class="warn err"><b>Errores (${r.errors.length}):</b><ul>${r.errors.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></div>`;
  if (r.warnings && r.warnings.length) h += `<div class="warn"><b>Avisos (${r.warnings.length}):</b><ul>${r.warnings.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></div>`;
  if (r.ok && !(r.errors && r.errors.length)) h = `<p class="ok-msg">La configuración es válida.</p>` + h;
  box.innerHTML = h;
  updateButtons();
}

// ------------------------------------------------------------------ resultados
function renderValidation(v) {
  const box = $("validation");
  if (!v) { box.innerHTML = ""; return; }
  const verdict = (r) => r.within === true ? `<span class="vok">✓ dentro</span>` : r.within === false ? `<span class="vno">✗ fuera</span>` : `<span class="vna">sin veredicto</span>`;
  const crit = (r) => r.kind === "min_share" ? "participación ≥ umbral publicado" : r.kind === "top_stage" ? "etapa de mayor impacto"
    : `razón dentro de un factor ${fmtNum(r.tolerance ?? v.tolerance)}`;
  const rows = v.rows.map((r) => `<tr><td>${esc(r.label)}${r.like_for_like ? "" : " <i>(no equivalente)</i>"}</td>
    <td class="num">${esc(fmtNum(r.circula))}</td><td class="num">${esc(fmtNum(r.published))}</td><td>${esc(r.unit)}</td>
    <td class="num">${r.ratio == null ? "—" : esc(fmtNum(r.ratio))}</td><td>${verdict(r)}<br><small>${esc(crit(r))}${r.detail ? `: ${esc(r.detail)}` : ""}</small></td>
    <td class="eq">${esc(r.equivalence)}</td><td>${esc(r.page)}</td></tr>`).join("");
  box.innerHTML = `<div class="validation"><h3>CIRCULA frente al estudio publicado: ${esc(v.short)}</h3>
    <div class="banner ${v.modified ? "mod" : ""}">${esc(v.message)}</div>
    <div class="tbl"><table><thead><tr><th>Métrica (base indicada)</th><th>CIRCULA</th><th>Publicado</th><th>Unidad</th><th>Razón</th><th>Veredicto</th><th>Equivalencia</th><th>Página</th></tr></thead><tbody>${rows}</tbody></table></div>
    <b>Avisos de alcance</b><ul>${v.scope_notes.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
    <p class="hint">${citeHtml(v.citation)}</p></div>`;
}

function showResults(m) {
  const s = m.summary;
  state.hasResults = true;
  $("s-results").hidden = false;
  $("kpis").innerHTML = (s.kpis || []).map((k) => {
    const ci = Array.isArray(k.ci95) ? `<small>Intervalo de incertidumbre 95 %: ${fmtNum(k.ci95[0])} a ${fmtNum(k.ci95[1])}</small>` : "";
    return `<div class="kpi"><span>${esc(k.label)}</span><b>${esc(fmtNum(k.value))} <small style="display:inline">${esc(k.unit || "")}</small></b>${ci}</div>`;
  }).join("");
  const b = s.balance;
  $("balance").innerHTML = b ? `<div class="balance ${b.closed ? "" : "open"}"><b class="${b.closed ? "ok" : "no"}">${b.closed ? "Balances cerrados" : "Balances NO cerrados"}</b>
    · error de masa ${fmtNum(b.mass_error_pct)} % · error de energía ${fmtNum(b.energy_error_pct)} %
    ${(b.messages || []).length ? `<ul>${b.messages.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div>` : "";
  // Avisos: los tres primeros visibles, el resto plegado
  const ws = [...new Set(s.warnings || [])];
  const wHtml = (arr) => arr.map((w) => `<div class="warn">${esc(w)}</div>`).join("");
  $("warnings").innerHTML = wHtml(ws.slice(0, 3))
    + (ws.length > 3 ? `<details><summary>Ver los otros ${ws.length - 3} avisos</summary>${wHtml(ws.slice(3))}</details>` : "");
  // Tablas: las largas (inventario y parámetros) se muestran plegadas
  const tblHtml = (t) => `<table><thead><tr>${t.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
    <tbody>${t.rows.map((r) => `<tr>${r.map((c) => `<td class="${typeof c === "number" ? "num" : ""}">${esc(typeof c === "number" ? fmtNum(c) : c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  renderValidation(s.validation);
  // la Table 5 (validación) se muestra arriba con el veredicto; no se repite
  $("tables").innerHTML = Object.entries(s.tables || {}).filter(([k]) => !(k === "table5_validation" && s.validation)).map(([k, t]) => t.rows.length > 15
    ? `<details class="tbl"><summary>${esc(t.title || k)} (${t.rows.length} filas)</summary>${tblHtml(t)}</details>`
    : `<div class="tbl"><h3>${esc(t.title || k)}</h3>${tblHtml(t)}</div>`).join("");
  state.figUrls.forEach((u) => URL.revokeObjectURL(u));
  state.figUrls = [];
  $("gallery").innerHTML = "";
  for (const [name, data] of Object.entries(m.figures || {})) {
    const url = URL.createObjectURL(new Blob([data], { type: "image/png" }));
    state.figUrls.push(url);
    const fig = document.createElement("figure");
    fig.innerHTML = `<a href="${url}" target="_blank" rel="noopener"><img src="${url}" alt="${esc(name)}"></a>
      <figcaption><span>${esc(name)}</span><a href="${url}" download="${esc(name.replace(/\.png$/i, ""))}.png">PNG</a></figcaption>`;
    $("gallery").appendChild(fig);
  }
  const txt = s.text || {};
  $("texts").innerHTML = Object.entries(txt).map(([k, v]) => `<details><summary>${esc(k === "title" ? "Título propuesto (edítelo en el .docx)" : k === "methods" ? "Borrador de Métodos" : k === "results" ? "Borrador de Resultados" : k)}</summary><div class="run-text">${esc(v)}</div></details>`).join("");
  $("s-results").scrollIntoView({ behavior: "smooth" });
}

function showError(m) {
  const box = $("errbox");
  box.hidden = false;
  box.innerHTML = `<b>Error:</b> ${esc(m.msg)}${m.trace ? `<details><summary>Detalles técnicos</summary><div class="trace">${esc(m.trace)}</div></details>` : ""}`;
  toast("Error: " + m.msg, 10000);
  console.error(m.trace || m.msg);
}

// ------------------------------------------------------------------ mensajes del worker
worker.onmessage = ({ data: m }) => {
  switch (m.type) {
    case "progress":
      if (!state.ready) { $("env-msg").textContent = m.msg; setBar("env-bar", m.p); }
      else { setBar("bar", m.p); $("pmsg").textContent = m.msg; }
      break;
    case "ready": {
      state.catalog = m.catalog; state.ready = true;
      $("env").classList.add("ready");
      $("env-msg").textContent = `Entorno listo (CIRCULA ${m.version})`;
      buildForm();
      buildCaseSelector();
      restoreCfg(loadLocal() || {});
      updateButtons();
      requestValidate(false);
      break;
    }
    case "validated":
      showValidation(m.result);
      break;
    case "results":
      setBusy(false);
      $("stage").textContent = "Análisis terminado";
      setBar("bar", 1);
      showResults(m);
      updateButtons(); // hasResults ya es true: habilita las descargas
      break;
    case "file":
      setBusy(false);
      download(m.name, m.data, m.mime);
      break;
    case "error":
      setBusy(false);
      showError(m);
      break;
  }
};
worker.onerror = (e) => showError({ msg: "El worker se detuvo: " + (e.message || "error desconocido"), trace: "" });

// ------------------------------------------------------------------ botones
$("b-validate").onclick = () => requestValidate(true);
$("b-run").onclick = () => {
  $("errbox").hidden = true;
  $("run-status").hidden = false;
  $("stage").textContent = "Ejecutando el análisis…";
  setBar("bar", 0); $("pmsg").textContent = "";
  setBusy(true);
  worker.postMessage({ cmd: "run", cfg: collectCfg() });
};
$("b-docx").onclick = () => { setBusy(true); worker.postMessage({ cmd: "docx" }); };
$("b-supp").onclick = () => { setBusy(true); worker.postMessage({ cmd: "supp" }); };
$("b-zip").onclick = () => { setBusy(true); worker.postMessage({ cmd: "zip" }); };
$("b-reg").onclick = () => { setBusy(true); worker.postMessage({ cmd: "registro" }); };
$("b-defaults").onclick = () => {
  state.touched = new Set();
  try { localStorage.removeItem(LS_TOUCHED); } catch (_) { /* sin almacenamiento */ }
  restoreCfg({});
  state.validation = null; saveLocal(); requestValidate(false);
  toast("Valores por defecto restablecidos.");
};
$("b-export-cfg").onclick = () => download("config.json", JSON.stringify(collectCfg(), null, 2), "application/json");
$("f-cfg").onchange = async (ev) => {
  const file = ev.target.files[0];
  ev.target.value = "";
  if (!file) return;
  try {
    const cfg = JSON.parse(await file.text());
    if (typeof cfg !== "object" || cfg === null || Array.isArray(cfg)) throw new Error("no es un objeto JSON");
    restoreCfg(cfg);
    state.validation = null; saveLocal(); requestValidate(false);
    toast("Configuración importada.");
  } catch (e) { toast("No se pudo importar config.json: " + e.message, 9000); }
};

updateButtons();
worker.postMessage({ cmd: "init" });
