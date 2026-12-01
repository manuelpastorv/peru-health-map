const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const datasetUrl = 'https://www.datosabiertos.gob.pe/dataset/data-hist%C3%B3rica-del-registro-de-camas-diarias-disponibles-y-ocupadas-del-formato-f5002-v2';
const datasetId = 'c51d26c5-46f0-453b-9947-22a99b6562b7';

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const result = { contract: 'PHA-020', source: datasetUrl, datasetId, attemptedAt: new Date().toISOString(), attempts: 1 };
  const anchors = async p => p.locator('a').evaluateAll(nodes => nodes.map(a => ({ text: (a.innerText || a.getAttribute('aria-label') || '').trim(), href: a.href })).filter(a => a.href && /camas|f500|diccionario|definiciones|download|descarga/i.test(a.text + ' ' + a.href)));
  try {
    const response = await page.goto(datasetUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(3000);
    result.catalog = { status: response && response.status(), title: await page.title(), url: page.url() };
    result.catalogLinks = await anchors(page);
    const api = await context.request.get('https://www.datosabiertos.gob.pe/api/3/action/package_show?id=' + datasetId, { timeout: 20000 }).catch(e => null);
    if (api) {
      result.catalogApi = { status: api.status(), contentType: api.headers()['content-type'] || '' };
      if (api.ok() && /json/i.test(result.catalogApi.contentType)) {
        const meta = await api.json();
        result.apiResult = meta.success === true;
        result.resources = (meta.result && meta.result.resources || []).map(r => ({ id: r.id, name: r.name, format: r.format, url: r.url, last_modified: r.last_modified, size: r.size, mimetype: r.mimetype }));
      }
    }
    const candidate = result.resources?.find(r => !/diccionario|definiciones/i.test(r.name || '') && /f500|cama/i.test(r.name || '')) ||
      result.catalogLinks.find(a => /f500|camas/i.test(a.text) && !/diccionario|definiciones/i.test(a.text));
    if (candidate) {
      let target = candidate.url || candidate.href;
      result.selectedResource = { name: candidate.name || candidate.text, format: candidate.format || '', url: target };
      if (!/\.(csv|xlsx|xls|zip|json|parquet)(\?|$)/i.test(target)) {
        const rr = await page.goto(target, { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => null);
        if (rr) result.resourcePage = { status: rr.status(), title: await page.title(), url: page.url() };
        result.resourceLinks = await anchors(page).catch(() => []);
        const direct = result.resourceLinks.find(a => /\.(csv|xlsx|xls|zip|json|parquet)(\?|$)/i.test(a.href)) ||
          result.resourceLinks.find(a => /descargar|download/i.test(a.text));
        if (direct) target = direct.href;
      }
      result.downloadUrl = target;
      const fileResponse = await context.request.get(target, { timeout: 120000, headers: { referer: datasetUrl } });
      const type = fileResponse.headers()['content-type'] || '';
      const disposition = fileResponse.headers()['content-disposition'] || '';
      result.download = { status: fileResponse.status(), contentType: type, contentDisposition: disposition, finalUrl: fileResponse.url() };
      if (fileResponse.ok() && !/text\/html/i.test(type)) {
        const bytes = await fileResponse.body();
        const ext = /\.xlsx/i.test(disposition + target) ? 'xlsx' : /\.csv/i.test(disposition + target) ? 'csv' : /\.zip/i.test(disposition + target) ? 'zip' : 'bin';
        const file = 'candidate/susalud_f5002_v2.' + ext;
        fs.writeFileSync(file, bytes);
        result.download.file = file;
        result.download.bytes = bytes.length;
        result.download.sha256 = crypto.createHash('sha256').update(bytes).digest('hex');
      }
    }
  } catch (error) {
    result.error = String(error && error.message || error);
  }
  await page.screenshot({ path: 'candidate/pha020_susalud_catalog.png', fullPage: true }).catch(() => {});
  fs.writeFileSync('candidate/pha020_susalud_source_audit.json', JSON.stringify(result, null, 2));
  await browser.close();
})();
