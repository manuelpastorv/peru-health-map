const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  const result = { contract: 'PHA-021', attemptedAt: new Date().toISOString(), attempts: 1, source_requeried_by_PHA020: false };
  try {
    const searchUrl = 'https://www.datosabiertos.gob.pe/api/3/action/package_search?q=F500.2&rows=100';
    const response = await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    result.search = { status: response && response.status(), finalUrl: page.url(), title: await page.title() };
    const body = await page.locator('body').innerText();
    const payload = JSON.parse(body);
    result.search.success = payload.success === true;
    result.search.count = payload.result && payload.result.count;
    const packages = (payload.result && payload.result.results || []);
    const matches = packages.filter(p => /f500\.?2|camas/i.test((p.title || '') + ' ' + (p.name || '') + ' ' + (p.notes || '')));
    result.matches = matches.map(p => ({ id: p.id, name: p.name, title: p.title, metadata_modified: p.metadata_modified, resources: (p.resources || []).map(r => ({ id: r.id, name: r.name, format: r.format, url: r.url, last_modified: r.last_modified, size: r.size, mimetype: r.mimetype })) }));
    const selected = matches.find(p => /v\.?2/i.test((p.title || '') + ' ' + (p.name || ''))) || matches[0];
    if (selected) {
      result.selected = { id: selected.id, name: selected.name, title: selected.title, metadata_modified: selected.metadata_modified };
      const detailResponse = await context.request.get('https://www.datosabiertos.gob.pe/api/3/action/package_show?id=' + encodeURIComponent(selected.name), { timeout: 30000 });
      const detail = await detailResponse.json().catch(() => ({}));
      result.packageShow = { status: detailResponse.status(), success: detail.success === true };
      const resources = (detail.result && detail.result.resources) || selected.resources || [];
      result.resources = resources.map(r => ({ id: r.id, name: r.name, format: r.format, url: r.url, last_modified: r.last_modified, size: r.size, mimetype: r.mimetype }));
      result.referenceResources = resources.filter(r => /diccionario|definiciones/i.test(r.name || '')).map(r => ({ name: r.name, format: r.format, url: r.url }));
      const dataset = resources.find(r => /f500|camas/i.test(r.name || '') && !/diccionario|definiciones/i.test(r.name || '') && /v\.?2/i.test(r.name || '')) ||
        resources.find(r => /f500|camas/i.test(r.name || '') && !/diccionario|definiciones/i.test(r.name || ''));
      if (dataset && dataset.url) {
        result.selectedResource = { name: dataset.name, format: dataset.format, url: dataset.url };
        const fileResponse = await context.request.get(dataset.url, { timeout: 120000, headers: { referer: 'https://www.datosabiertos.gob.pe/' } });
        const contentType = fileResponse.headers()['content-type'] || '';
        const disposition = fileResponse.headers()['content-disposition'] || '';
        result.download = { status: fileResponse.status(), contentType, contentDisposition: disposition };
        if (fileResponse.ok() && !/text\/html/i.test(contentType)) {
          const bytes = await fileResponse.body();
          const ext = /\.xlsx/i.test(disposition + dataset.url) ? 'xlsx' : /\.csv/i.test(disposition + dataset.url) ? 'csv' : /\.zip/i.test(disposition + dataset.url) ? 'zip' : 'bin';
          const file = 'candidate/susalud_f5002_v2.' + ext;
          fs.writeFileSync(file, bytes);
          result.download.file = file;
          result.download.bytes = bytes.length;
          result.download.sha256 = crypto.createHash('sha256').update(bytes).digest('hex');
        }
      }
    }
  } catch (error) {
    result.error = String(error && error.message || error);
  }
  fs.writeFileSync('candidate/pha021_susalud_catalog_search.json', JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result));
  await browser.close();
})();
