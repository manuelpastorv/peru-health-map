#!/usr/bin/env node
// PHA-017 bounded browser export. Diagnostic UI evidence is retained even on
// failure; no response bodies, headers, cookies, query strings, or personal records.
const fs = require('node:fs');
const { chromium } = require('playwright');
const PAGE = 'https://censos2025.inei.gob.pe/resultados/descarga-de-datos/cuadros-estadisticos/cuadros-interactivos';
const OUT = 'candidate/inei_cpv2025_insurance_district.xlsx';
const DIAG = 'candidate/pha017_browser_probe.json';
const SHOT = 'candidate/pha017_browser_probe.png';

async function chooseControl(page, text) {
  const selects = page.locator('select');
  for (let i = 0; i < await selects.count(); i++) {
    const select = selects.nth(i);
    const options = await select.locator('option').allTextContents().catch(() => []);
    if (options.some(option => option.replace(/\\s+/g, ' ').trim() === text)) {
      await select.selectOption({ label: text }, { timeout: 7000 });
      return;
    }
  }
  const matches = page.getByText(text, { exact: true });
  const count = await matches.count();
  for (let i = 0; i < count; i++) {
    const item = matches.nth(i);
    if (await item.isVisible().catch(() => false)) {
      await item.click({ timeout: 7000 });
      return;
    }
  }
  throw new Error('Control or select option not found: ' + text);
}

async function inspect(page, status) {
  return await page.evaluate((httpStatus) => {
    const norm = el => (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '').replace(/\s+/g, ' ').trim().slice(0, 140);
    return {
      page_http_status: httpStatus,
      title: document.title,
      document_state: document.readyState,
      visible_text_excerpt: (document.body?.innerText || '').replace(/\s+/g, ' ').slice(0, 1800),
      buttons: [...document.querySelectorAll('button,[role=button]')].slice(0, 100).map(norm).filter(Boolean),
      selects: [...document.querySelectorAll('select')].slice(0, 20).map(s => ({
        label: s.labels?.[0]?.innerText || s.getAttribute('aria-label') || s.name || s.id || '',
        options: [...s.options].slice(0, 40).map(o => o.text.trim().slice(0, 100))
      })),
      tables: [...document.querySelectorAll('table')].slice(0, 10).map(t => ({
        rows: t.querySelectorAll('tr').length,
        headers: [...t.querySelectorAll('th')].slice(0, 40).map(norm)
      }))
    };
  }, status);
}

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ acceptDownloads: true });
  page.setDefaultTimeout(12000);
  const requests = new Map();
  page.on('request', request => {
    try {
      const u = new URL(request.url());
      if (u.hostname === 'censos2025.inei.gob.pe' || u.hostname.endsWith('.inei.gob.pe')) {
        const key = request.method() + ' ' + u.hostname + u.pathname;
        requests.set(key, { method: request.method(), host: u.hostname, path: u.pathname, resource_type: request.resourceType() });
      }
    } catch {}
  });
  let responseStatus = null;
  try {
    const response = await page.goto(PAGE, { waitUntil: 'domcontentloaded', timeout: 60000 });
    responseStatus = response?.status() ?? null;
    await page.waitForTimeout(10000);
    const initial = await inspect(page, responseStatus);
    const probe = {
      contract:'PHA-017', source_url:PAGE, inspected_at_utc:new Date().toISOString(),
      initial, first_party_request_metadata:[...requests.values()].slice(0,150),
      note:'UI labels and request metadata only; no query values or response bodies.'
    };
    fs.writeFileSync(DIAG, JSON.stringify(probe,null,2)+'\n');
    await page.screenshot({ path:SHOT, fullPage:true }).catch(() => {});
    console.log('PHA017_INITIAL_DIAGNOSTIC=' + JSON.stringify(probe));
    for (const label of ['Distrital','Población','Tipo de seguro de salud','Generar cuadro']) {
      await chooseControl(page,label);
      await page.waitForTimeout(1200);
    }
    await page.waitForFunction(() => {
      const body = document.body?.innerText || '';
      return body.includes('Resultados de la consulta') && !body.includes('Seleccione los filtros y una variable');
    }, null, { timeout:30000 });
    const resultEvidence = await inspect(page,responseStatus);
    if (!resultEvidence.tables.some(t => t.rows > 1)) throw new Error('Generated result has no visible table rows.');
    const downloadPromise = page.waitForEvent('download',{timeout:30000});
    await chooseControl(page,'Descargar Excel');
    const download = await downloadPromise;
    await download.saveAs(OUT);
    if (!fs.existsSync(OUT) || fs.statSync(OUT).size===0) throw new Error('Downloaded workbook is empty.');
    const finalReport = {
      ...probe, result:resultEvidence, downloaded_filename:download.suggestedFilename(),
      downloaded_bytes:fs.statSync(OUT).size, raw_file:OUT, decision:'temporary source candidate; not published'
    };
    fs.writeFileSync(DIAG,JSON.stringify(finalReport,null,2)+'\n');
    console.log(JSON.stringify({page_http_status:responseStatus,title:initial.title,controls:initial.buttons,table_count:resultEvidence.tables.length,downloaded_filename:download.suggestedFilename(),downloaded_bytes:fs.statSync(OUT).size}));
  } catch (error) {
    const failure = {
      contract:'PHA-017', source_url:PAGE, inspected_at_utc:new Date().toISOString(),
      page_http_status:responseStatus, first_party_request_metadata:[...requests.values()].slice(0,150),
      error_name:String(error?.name||'Error'), error_message:String(error?.message||error).split('\n')[0].slice(0,240),
      decision:'no values published'
    };
    fs.writeFileSync(DIAG,JSON.stringify(failure,null,2)+'\n');
    await page.screenshot({path:SHOT,fullPage:true}).catch(()=>{});
    console.error(JSON.stringify({error_name:failure.error_name,error_message:failure.error_message}));
    process.exitCode=1;
  } finally {
    await browser.close();
  }
})();
