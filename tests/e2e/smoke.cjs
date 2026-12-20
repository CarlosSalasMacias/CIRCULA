// Prueba de humo en un navegador real (Chromium + Playwright): carga la aplicación, espera a que Pyodide esté
// listo, ejecuta el análisis por defecto y descarga el borrador Word, el paquete .zip y el registro interno. Después recorre los tres casos del
// selector (leiva2025, urbanowska2020, benavente2017): comprueba la tarjeta del caso, ejecuta y exige la tabla «CIRCULA
// frente al estudio publicado» con veredictos; edita un campo y comprueba el aviso de caso modificado.
//   node tests/e2e/smoke.cjs [carpeta_del_sitio]
// En CI usa el CDN de Pyodide y PyPI reales. Si se define PYODIDE_DIR (distribución completa de Pyodide 0.27.7) y
// WHEELS_DIR (rueda de python-docx), sirve ambos en local, sin red.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const REPO = path.resolve(process.argv[2] || '.');
const PYO = process.env.PYODIDE_DIR, WHEELS = process.env.WHEELS_DIR;
const OUT = process.env.E2E_OUT || fs.mkdtempSync(path.join(require('os').tmpdir(), 'circula-e2e-'));
fs.mkdirSync(OUT, { recursive: true });
const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.css': 'text/css',
  '.wasm': 'application/wasm', '.json': 'application/json', '.py': 'text/plain', '.whl': 'application/zip', '.zip': 'application/zip', '.tar': 'application/x-tar' };
const srv = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(REPO, p);
  if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
}).listen(8765);
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ acceptDownloads: true, viewport: { width: 1280, height: 900 } });
  const fileResp = (f) => ({ status: 200, body: fs.readFileSync(f), contentType: MIME[path.extname(f)] || 'application/octet-stream' });
  if (PYO) await ctx.route('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/**', (r) => {
    const name = new URL(r.request().url()).pathname.split('/').pop();
    const f = path.join(PYO, name); fs.existsSync(f) ? r.fulfill(fileResp(f)) : r.fulfill({ status: 404 });
  });
  const wheels = WHEELS ? fs.readdirSync(WHEELS) : [];
  if (WHEELS) await ctx.route('https://pypi.org/**', (r) => {
    const m = r.request().url().match(/pypi\/([^/]+)\/json/) || r.request().url().match(/simple\/([^/]+)/);
    const pkg = m ? m[1].toLowerCase().replace(/-/g, '_') : '';
    const w = wheels.find((x) => x.toLowerCase().startsWith(pkg + '-'));
    if (!w) return r.fulfill({ status: 404 });
    const ver = w.split('-')[1];
    r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ info: { name: pkg, version: ver },
      releases: { [ver]: [{ filename: w, url: 'https://files.pythonhosted.org/x/' + w, digests: {}, packagetype: 'bdist_wheel', yanked: false, requires_python: null }] },
      urls: [{ filename: w, url: 'https://files.pythonhosted.org/x/' + w, digests: {}, packagetype: 'bdist_wheel' }] }) });
  });
  if (WHEELS) await ctx.route('https://files.pythonhosted.org/**', (r) => r.fulfill(fileResp(path.join(WHEELS, r.request().url().split('/').pop()))));
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', (m) => logs.push(`[${m.type()}] ${m.text()}`));
  page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
  const t0 = Date.now();
  await page.goto('http://localhost:8765/');
  try {
    await page.waitForSelector('#env.ready', { timeout: 240000 });
  } catch (e) { console.log('NO READY'); console.log(logs.join('\n')); console.log(await page.locator('#env').innerText()); process.exit(1); }
  console.log('ready in', (Date.now() - t0) / 1000, 's');
  // ---- las opciones de los casos de verificación van aparte, en un optgroup al final de cada desplegable
  for (const [key, ids] of [['feedstock.id', ['benchmark_mix', 'urbanowska_digestate', 'tpomw_benavente']],
    ['location', ['ES', 'EU', 'SA']], ['lca.grid', ['ES', 'EU', 'SA', 'benchmark']]]) {
    const got = await page.locator(`select[data-key="${key}"] optgroup option`).evaluateAll((os) => os.map((o) => o.value));
    if (JSON.stringify(got) !== JSON.stringify(ids)) { console.log('FAIL: grupo de verificación', key, got); process.exit(1); }
  }
  await page.screenshot({ path: path.join(OUT, 'form.png'), fullPage: true });
  fs.writeFileSync(path.join(OUT, 'buttons.txt'), (await page.locator('button').allInnerTexts()).join('\n'));
  if (process.env.STOP_AT_FORM) { console.log(logs.join('\n')); await browser.close(); srv.close(); return; }
  const run = page.getByRole('button', { name: /Ejecutar/ });
  await page.waitForTimeout(2000);
  const t1 = Date.now();
  await run.click();
  try {
    await page.waitForFunction(() => document.querySelectorAll('#results img, .figs img, img[src^="blob:"], img[src^="data:"]').length >= 3, null, { timeout: 300000 });
  } catch (e) { console.log('NO RESULTS'); console.log(logs.slice(-30).join('\n')); await page.screenshot({ path: path.join(OUT, 'fail.png'), fullPage: true }); process.exit(1); }
  console.log('run in', (Date.now() - t1) / 1000, 's');
  await page.screenshot({ path: path.join(OUT, 'results.png'), fullPage: true });
  for (const [re, out] of [[/Word/, 'borrador.docx'], [/zip/, 'paquete.zip'], [/registro interno/, 'registro_interno.docx']]) {
    const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 120000 }), page.getByRole('button', { name: re }).click()]);
    const f = path.join(OUT, out); await dl.saveAs(f);
    const size = fs.statSync(f).size; console.log('downloaded', out, size);
    if (size < 10000) { console.log('FAIL: archivo demasiado pequeño'); process.exit(1); }
  }
  // ---- casos de validación (todo viene de catalog().cases): el selector tiene exactamente los tres casos
  const sel = page.locator('#case-select');
  const opts = await sel.locator('option').allInnerTexts();
  if (!opts.some((o) => /Ninguno/.test(o)) || opts.length !== 4 || !opts.some((o) => /Leiva/.test(o))
      || !opts.some((o) => /Urbanowska/.test(o)) || !opts.some((o) => /Benavente/.test(o))) { console.log('FAIL: selector de casos', opts); process.exit(1); }
  const CASES = [
    { id: 'leiva2025', short: /Leiva-González et al\. \(2025\)/, doi: '10.18686/cest493', feed: 300, minRows: 10 },
    { id: 'urbanowska2020', short: /Urbanowska et al\. \(2020\)/, doi: '10.3390/en13010262', feed: 1000, minRows: 4 },
    { id: 'benavente2017', short: /Benavente et al\. \(2017\)/, doi: '10.1016/j.jclepro.2016.11.013', feed: 1000, minRows: 10 },
  ];
  for (const C of CASES) {
    await sel.selectOption(C.id);
    await page.waitForSelector('#case-card:not([hidden])', { timeout: 10000 });
    const card = await page.locator('#case-card').innerText();
    if (!C.short.test(card) || !/Diferencias de alcance/.test(card) || !/Procedencia/.test(card) || !/calibrados con datos publicados/.test(card)) { console.log('FAIL: tarjeta del caso', C.id, card.slice(0, 400)); process.exit(1); }
    if (!(await page.locator(`#case-card a[href="https://doi.org/${C.doi}"]`).count())) { console.log('FAIL: DOI enlazado', C.id); process.exit(1); }
    if (await page.locator('#case-mod').isVisible()) { console.log('FAIL: el caso recién cargado figura como modificado', C.id); process.exit(1); }
    const feed = await page.locator('input[data-key="process.feed_kg_h"]').inputValue();
    if (Number(feed) !== C.feed) { console.log('FAIL: no se aplicó la alimentación del caso', C.id, feed); process.exit(1); }
    await page.locator('#case-card details summary').first().click();
    await page.screenshot({ path: path.join(OUT, `case_card_${C.id}.png`), fullPage: true });
    await page.waitForTimeout(1500);
    const t2 = Date.now();
    await run.click();
    try {
      await page.waitForFunction((short) => {
        const h = document.querySelector('#validation .validation h3');
        return h && h.innerText.includes(short) && document.querySelectorAll('#validation tbody tr').length > 0;
      }, C.short.source.includes('Leiva') ? 'Leiva' : C.short.source.includes('Urbanowska') ? 'Urbanowska' : 'Benavente', { timeout: 300000 });
    } catch (e) { console.log('NO VALIDATION TABLE', C.id); console.log(logs.slice(-30).join('\n')); await page.screenshot({ path: path.join(OUT, `fail_${C.id}.png`), fullPage: true }); process.exit(1); }
    console.log(C.id, 'run in', (Date.now() - t2) / 1000, 's');
    const nrows = await page.locator('#validation tbody tr').count();
    const marks = await page.locator('#validation .vok, #validation .vno').count();
    const vtxt = await page.locator('#validation').innerText();
    if (nrows < C.minRows || marks < C.minRows - 1 || !/dentro|fuera/.test(vtxt) || !/Equivalencia/.test(vtxt) || !/Avisos de alcance/.test(vtxt)) { console.log('FAIL: tabla de validación', C.id, nrows, marks); process.exit(1); }
    if (/modificada por el usuario/.test(vtxt)) { console.log('FAIL: caso sin modificar presentado como modificado', C.id); process.exit(1); }
    if (C.id === 'benavente2017' && (!/participación ≥ umbral publicado/.test(vtxt) || !/etapa de mayor impacto/.test(vtxt))) { console.log('FAIL: métricas de jerarquía sin criterio', vtxt.slice(0, 600)); process.exit(1); }
    console.log(C.id, 'validation table rows', nrows, 'with verdict', marks);
    await page.locator('#validation').scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(OUT, `validation_${C.id}.png`), fullPage: true });
    await page.locator('#validation').screenshot({ path: path.join(OUT, `validation_table_${C.id}.png`) });
    const [dl2] = await Promise.all([page.waitForEvent('download', { timeout: 120000 }), page.getByRole('button', { name: /Word/ }).click()]);
    const f2 = path.join(OUT, `borrador_${C.id}.docx`); await dl2.saveAs(f2);
    console.log('downloaded', `borrador_${C.id}.docx`, fs.statSync(f2).size);
    // paquete generado en el navegador (CI lo reproduce en CPython con --estricto)
    const [dl3] = await Promise.all([page.waitForEvent('download', { timeout: 120000 }), page.getByRole('button', { name: /zip/ }).click()]);
    const f3 = path.join(OUT, `paquete_${C.id}.zip`); await dl3.saveAs(f3);
    console.log('downloaded', `paquete_${C.id}.zip`, fs.statSync(f3).size);
  }
  // el estado «calibrado» se muestra en los parámetros avanzados del formulario
  await page.evaluate(() => document.querySelectorAll('details.group').forEach((d) => (d.open = true)));
  const adv = await page.locator('.field[data-key="params.d1"]').innerText();
  if (!/calibrado con datos publicados/.test(adv)) { console.log('FAIL: estado calibrado de d1 no visible', adv); process.exit(1); }
  await sel.selectOption('leiva2025');
  await page.waitForSelector('#case-card:not([hidden])', { timeout: 10000 });
  // editar un campo marca el caso como modificado
  await page.evaluate(() => document.querySelectorAll('details.group').forEach((d) => (d.open = true)));
  await page.locator('input[data-key="process.feed_kg_h"]').fill('350');
  await page.waitForSelector('#case-mod:not([hidden])', { timeout: 5000 });
  console.log('modified notice:', (await page.locator('#case-mod').innerText()).slice(0, 80));
  await page.locator('#case-mod').scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(OUT, 'case_modified.png'), fullPage: false });
  console.log(logs.filter((l) => /error|warn/i.test(l)).slice(-20).join('\n'));
  console.log('OK, salidas en', OUT);
  await browser.close(); srv.close();
})().catch((e) => { console.error(e); process.exit(1); });
