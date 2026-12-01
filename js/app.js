// CIRCULA — interfaz (hilo principal). El trabajo pesado ocurre en js/worker.js.
// El formulario se construye desde catalog().groups / catalog().fields: no hay campos del modelo codificados aquí.
const $ = (id) => document.getElementById(id);
const worker = new Worker(new URL("./worker.js?v=0.1.0", import.meta.url), { type: "module" });
const OVR = "feedstock.overrides.", GOVR = "lca.grid_overrides.";
const LS_KEY = "circula.cfg.v1";
const state = { catalog: null, fields: [], extra: {}, ready: false, busy: false, validation: null,
  hasResults: false, figUrls: [], vtimer: null, stimer: null };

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
  const unit = f.unit ? ` <span class="unit">(${esc(f.unit)})</span>` : "";
  const help = `<span class="help">${esc(f.help || "")}${f.source ? ` <i>Fuente: ${esc(f.source)}</i>` : ""}</span>`;
  const attrs = (extra = "") => `data-key="${esc(f.key)}" ${f.min != null ? `min="${f.min}"` : ""} ${f.max != null ? `max="${f.max}"` : ""} ${f.step != null ? `step="${f.step}"` : 'step="any"'} ${extra}`;
  let ctl = "";
  if (f.type === "range") {
    ctl = `<span class="pair"><input type="number" ${attrs('data-idx="0" aria-label="mínimo"')}><input type="number" ${attrs('data-idx="1" aria-label="máximo"')}></span>`;
  } else if (f.type === "select") {
    ctl = `<select data-key="${esc(f.key)}">${optionsFor(f).map((o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join("")}</select>`;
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
  const gid = getPath(cfg, "lca.grid") ?? getPath(cat.defaults || {}, "lca.grid");
  for (const f of state.fields) {
    let v = getPath(cfg, f.key);
    if (v === undefined && f.key.startsWith(OVR) && cat.feedstocks[id]) v = cat.feedstocks[id].props[f.key.slice(OVR.length)];
    if (v === undefined && f.key.startsWith(GOVR) && cat.grids[gid]) v = cat.grids[gid].props[f.key.slice(GOVR.length)];
    setFieldValue(f, v !== undefined ? v : defaultOf(f));
  }
  markEdited();
}

function fillOverrides(id) {
  const cat = state.catalog;
  const fs = cat.feedstocks[id];
  const gp = cat.grids[getPath(collectCfg(), "lca.grid")];
  for (const f of state.fields) {
    if (f.key.startsWith(OVR) && fs) setFieldValue(f, fs.props[f.key.slice(OVR.length)]);
    else if (f.key.startsWith(GOVR) && gp) setFieldValue(f, gp.props[f.key.slice(GOVR.length)]);
  }
}

function markEdited() {
  const d = state.catalog.defaults || {};
  for (const f of state.fields) {
    const el = document.querySelector(`.field[data-key="${CSS.escape(f.key)}"]`);
    if (!el) continue;
    const v = readFieldValue(f), dv = defaultOf(f);
    el.classList.toggle("edited", dv !== undefined && dv !== null && JSON.stringify(v) !== JSON.stringify(dv));
    const bad = f.type !== "range" && f.type === "number" && v !== undefined &&
      ((f.min != null && v < f.min) || (f.max != null && v > f.max));
    const badR = f.type === "range" && Array.isArray(v) && (v[0] > v[1] || (f.min != null && v[0] < f.min) || (f.max != null && v[1] > f.max));
    el.classList.toggle("bad", !!(bad || badR));
  }
}

// ------------------------------------------------------------------ eventos del formulario
function onFieldInput(ev) {
  const key = ev.target.dataset && ev.target.dataset.key;
  if (key === "feedstock.id" && ev.type === "change") fillOverrides(ev.target.value);
  if (key === "lca.grid" && ev.type === "change") fillOverrides(getPath(collectCfg(), "feedstock.id"));
  markEdited();
  state.validation = null;
  updateButtons();
  saveLocal();
  clearTimeout(state.vtimer);
  if (state.ready) state.vtimer = setTimeout(() => requestValidate(false), 700);
}

function saveLocal() {
  clearTimeout(state.stimer);
  state.stimer = setTimeout(() => { try { localStorage.setItem(LS_KEY, JSON.stringify(collectCfg())); } catch (_) { /* sin almacenamiento */ } }, 400);
}
function loadLocal() {
  try { const s = localStorage.getItem(LS_KEY); return s ? JSON.parse(s) : null; } catch (_) { return null; }
}

// ------------------------------------------------------------------ estado de los botones
function updateButtons() {
  const ready = state.ready, busy = state.busy;
  const hasErr = state.validation && !state.validation.ok;
  for (const id of ["b-defaults", "b-export-cfg", "b-validate"]) $(id).disabled = !ready || busy;
  $("f-cfg").disabled = !ready || busy;
  $("b-run").disabled = !ready || busy || !!hasErr;
  $("b-docx").disabled = !ready || busy || !state.hasResults;
  $("b-zip").disabled = !ready || busy || !state.hasResults;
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
  $("tables").innerHTML = Object.entries(s.tables || {}).map(([k, t]) => t.rows.length > 15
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
  $("texts").innerHTML = Object.entries(txt).map(([k, v]) => `<details><summary>${esc(k === "methods" ? "Borrador de Métodos" : k === "results" ? "Borrador de Resultados" : k)}</summary><div class="run-text">${esc(v)}</div></details>`).join("");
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
      applyCfg(loadLocal() || {});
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
$("b-zip").onclick = () => { setBusy(true); worker.postMessage({ cmd: "zip" }); };
$("b-defaults").onclick = () => {
  applyCfg({});
  markEdited(); state.validation = null; saveLocal(); requestValidate(false);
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
    applyCfg(cfg);
    state.validation = null; saveLocal(); requestValidate(false);
    toast("Configuración importada.");
  } catch (e) { toast("No se pudo importar config.json: " + e.message, 9000); }
};

updateButtons();
worker.postMessage({ cmd: "init" });
