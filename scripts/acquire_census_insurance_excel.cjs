#!/usr/bin/env node
// PHA-017 source acquisition via the official INEI UI export.
// Raw file is an Actions artifact only; this script never publishes it.
const fs = require('node:fs');
const { chromium } = require('playwright');
const PAGE = 'https://censos2025.inei.gob.pe/resultados/descarga-de-datos/cuadros-estadisticos/cuadros-interactivos';
const OUT = 'candidate/inei_cpv2025_insurance_district.xlsx';

async function clickExactText(page, text) {
  const byButton = page.getByRole('button', { name: text, exact: true });
  if (await byButton.count()) return byButton.first().click();
  const byText = page.getByText(text, { exact: true });
  if (await byText.count()) return byText.first().click();
  throw new Error('Required official control not found: ' + text);
}

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ acceptDownloads: true });
  page.setDefaultTimeout(15000);
  const events = [];
  page.on('request', request => {
    try {
      const u = new URL(request.url());
      if (u.hostname === 'censos2025.inei.gob.pe' || u.hostname.endsWith('.inei.gob.pe')) {
        events.push({ method: request.method(), host: u.hostname, path: u.pathname, resource_type: request.resourceType() });
      }
    } catch {}
  });
  let report;
  try {
    const response = await page.goto(PAGE, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.getByText('Nivel de visualización', { exact: false }).waitFor({ state: 'visible' });
    await clickExactText(page, 'Distrital');
    await clickExactText(page, 'Población');
    await clickExactText(page, 'Tipo de seguro de salud');
    await clickExactText(page, 'Generar cuadro');
    await page.waitForFunction(() => {
      const text = document.body?.innerText || '';
      return text.includes('Resultados de la consulta') && !text.includes('Seleccione los filtros y una variable');
    }, null, { timeout: 30000 });
    const tableEvidence = await page.evaluate(() => {
      const tables = [...document.querySelectorAll('table')];
      return {
        table_count: tables.length,
        row_counts: tables.map(t => t.querySelectorAll('tr').length),
        header_cells: tables.flatMap(t => [...t.querySelectorAll('th')].map(x => (x.innerText || '').trim())).slice(0, 60),
        visible_text_markers: ['Distrital', 'Tipo de seguro de salud', 'Resultados de la consulta'].filter(s => (document.body?.innerText || '').includes(s))
      };
    });
    if (!tableEvidence.table_count || !tableEvidence.row_counts.some(n => n > 1)) {
      throw new Error('The official query produced no tabular result.');
    }
    const downloadPromise = page.waitForEvent('download', { timeout: 30000 });
    await clickExactText(page, 'Descargar Excel');
    const download = await downloadPromise;
    const suggested = download.suggestedFilename();
    await download.saveAs(OUT);
    if (!fs.existsSync(OUT) || fs.statSync(OUT).size === 0) throw new Error('Downloaded workbook is empty.');
    report = {
      contract: 'PHA-017',
      source_url: PAGE,
      retrieved_at_utc: new Date().toISOString(),
      page_http_status: response?.status() ?? null,
      selections: { geographic_level: 'Distrital', population_variable: 'Población', table: 'Tipo de seguro de salud', geography_filters: 'All available districts; no individual-level records' },
      downloaded_filename: suggested,
      downloaded_bytes: fs.statSync(OUT).size,
      table_evidence: tableEvidence,
      first_party_request_metadata: events.slice(0, 200),
      privacy: 'No cookies, headers, query values, response bodies, or individual records are recorded in the log.',
      decision: 'candidate download only; not published'
    };
    console.log(JSON.stringify(report));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error('PHA-017 official export failed:', String(error).slice(0, 500));
  process.exitCode = 1;
});
