// CIRCULA — worker: Python (Pyodide) con el paquete circula/. Protocolo en docs/ARQUITECTURA.md.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.mjs";

const PY_FILES = ["__init__.py", "catalog.py", "model.py", "lca.py", "lcca.py", "optimizer.py",
  "uncertainty.py", "cases.py", "plotting.py", "report.py", "export.py", "pipeline.py", "diagnostics.py"];

let py = null;
const post = (type, data = {}, transfer = []) => self.postMessage({ type, ...data }, transfer);
const progress = (p, msg) => post("progress", { p, msg });

async function init() {
  progress(0.02, "Cargando Python en el navegador…");
  py = await loadPyodide();
  progress(0.25, "Cargando librerías científicas (numpy, scipy, pandas, matplotlib)…");
  await py.loadPackage(["numpy", "scipy", "pandas", "matplotlib", "lxml", "micropip"]);
  progress(0.7, "Instalando python-docx…");
  const micropip = py.pyimport("micropip");
  await micropip.install("python-docx");
  progress(0.9, "Cargando CIRCULA…");
  py.FS.mkdirTree("/home/pyodide/circula");
  const base = new URL("../circula/", import.meta.url);
  for (const f of PY_FILES) {
    const res = await fetch(new URL(f, base), { cache: "no-cache" });
    if (!res.ok) throw new Error(`No se pudo cargar circula/${f} (HTTP ${res.status})`);
    py.FS.writeFile(`/home/pyodide/circula/${f}`, await res.text());
  }
  await py.runPythonAsync(`
import sys, json, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/pyodide")
from circula import pipeline
S = pipeline.Session()
`);
  const version = py.runPython("json.dumps(__import__('circula').__version__)");
  const catalog = JSON.parse(py.runPython("json.dumps(S.catalog(), ensure_ascii=False, default=str)"));
  progress(1, "Listo");
  post("ready", { catalog, version: JSON.parse(version) });
}

// bytes de Python -> Uint8Array transferible
function pyBytes(code) {
  const b = py.runPython(code);
  const data = b.toJs();
  b.destroy();
  return data;
}

async function validate(cfg) {
  py.globals.set("_cfg", JSON.stringify(cfg));
  const out = py.runPython("json.dumps(S.validate(json.loads(_cfg)), ensure_ascii=False, default=str)");
  post("validated", { result: JSON.parse(out) });
}

async function run(cfg) {
  py.globals.set("_cfg", JSON.stringify(cfg));
  py.globals.set("_progress", (p, msg) => progress(Number(p), String(msg)));
  const out = py.runPython("json.dumps(S.run(json.loads(_cfg), _progress), ensure_ascii=False, default=str)");
  const summary = JSON.parse(out);
  progress(0.98, "Dibujando figuras…");
  const names = JSON.parse(py.runPython(`
_figs = S.figures(120)
json.dumps(list(_figs.keys()))`));
  const figures = {}, transfer = [];
  for (const n of names) {
    py.globals.set("_n", n);
    const data = pyBytes("_figs[_n]");
    figures[n] = data;
    transfer.push(data.buffer);
  }
  progress(1, "Análisis terminado");
  post("results", { summary, figures }, transfer);
}

async function fileFrom(code, name, mime) {
  const data = pyBytes(code);
  post("file", { name, data, mime }, [data.buffer]);
}

self.onmessage = async (ev) => {
  const { cmd } = ev.data;
  try {
    if (cmd === "init") await init();
    else if (cmd === "validate") await validate(ev.data.cfg);
    else if (cmd === "run") await run(ev.data.cfg);
    else if (cmd === "docx") await fileFrom("S.report_docx()", "CIRCULA_borrador.docx",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
    else if (cmd === "supp") await fileFrom("S.supplementary_docx()", "CIRCULA_material_suplementario.docx",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
    else if (cmd === "zip") await fileFrom("S.zip_package()", "CIRCULA_paquete.zip", "application/zip");
    else if (cmd === "registro") await fileFrom("S.internal_registry_docx()", "CIRCULA_registro_interno.docx",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
    else throw new Error(`Comando desconocido: ${cmd}`);
  } catch (e) {
    // Mensaje corto (última línea de la traza de Python) y traza completa aparte
    const trace = String(e.stack || e.message || e);
    let msg = String(e.message || e).trim().split("\n").filter(Boolean).pop() || "Error desconocido";
    msg = msg.replace(/^(?:\w+\.)*(?:ValueError|KeyError|RuntimeError|Exception|PythonError): /, "");
    post("error", { msg, trace: String(e.message || trace) });
  }
};
