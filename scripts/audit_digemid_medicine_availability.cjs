const { chromium } = require('playwright');
const fs = require('node:fs');
const crypto = require('node:crypto');

const reportUrl = 'https://www.digemid.minsa.gob.pe/webDigemid/disponibilidad-de-productos-farmaceuticos/2026/disponibilidad-de-productos-farmaceuticos-octubre-2026/';
const jurisdictionPattern = /amazonas|ancash|apur[ií]mac|arequipa|ayacucho|cajamarca|callao|chincheros|cusco|huancavelica|hu[aá]nuco|ica|ja[eé]n|jun[ií]n|libertad|lambayeque|lima|loreto|madre de dios|moquegua|pasco|piura|puno|san mart[ií]n|tacna|tumbes|ucayali/i;

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  const audit = { contract: 'PHA-023', attemptedAt: new Date().toISOString(), sourceRequeriedByPHA019: false, rawFilesRetainedInArtifact: false, files: [] };
  try {
    const response = await page.goto(reportUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(1000);
    audit.reportPage = { status: response?.status() ?? null, finalUrl: page.url(), title: await page.title() };
    audit.heading = await page.locator('main h1, main h2, main h3').allTextContents().then(v => v.map(x => x.trim()).filter(Boolean).slice(0, 8));
    const pageUrl = new URL(reportUrl); pageUrl.hash = '';
    const anchors = await page.locator('main a[href]').evaluateAll(nodes => nodes.map(a => {
      const row = a.closest('tr');
      const parent = a.closest('li, p, div');
      return {
        text: (a.innerText || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 140),
        href: a.href,
        rowText: (row?.innerText || parent?.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 220)
      };
    }).filter(a => a.href));
    audit.bodyLinks = anchors.filter(a => {
      try {
        const u = new URL(a.href); u.hash = '';
        const same = u.href === pageUrl.href;
        const official = /(^|\\.)digemid\\.minsa\\.gob\\.pe$|(^|\\.)repositorio-digemid\\.minsa\\.gob\\.pe$/i.test(u.hostname);
        const file = /\\.(xlsx?|csv|zip|pdf)(?:[?#]|$)/i.test(a.href) || /\\/(?:download|files?|descarga)(?:\\/|$)/i.test(u.pathname);
        const named = jurisdictionPattern.test(a.text + ' ' + a.rowText + ' ' + u.pathname);
        return !same && official && (file || named);
      } catch { return false; }
    });
    const unique = [...new Map(audit.bodyLinks.map(a => [a.href, a])).values()];
    audit.resourceCount = unique.length;
    for (let i = 0; i < unique.length; i++) {
      const link = unique[i];
      const fileResponse = await context.request.get(link.href, { timeout: 120000, headers: { referer: reportUrl } }).catch(error => { audit.files.push({ text: link.text, row: link.rowText, url: link.href, error: String(error.message || error) }); return null; });
      if (!fileResponse) continue;
      const headers = fileResponse.headers();
      const contentType = headers['content-type'] || '';
      const disposition = headers['content-disposition'] || '';
      const item = { text: link.text, row: link.rowText, url: link.href, status: fileResponse.status(), finalUrl: fileResponse.url(), contentType, contentDisposition: disposition };
      if (!fileResponse.ok() || /text\\/html|application\\/json/i.test(contentType)) {
        item.downloaded = false;
        audit.files.push(item);
        continue;
      }
      const bytes = await fileResponse.body();
      const isPdf = /application\\/pdf/i.test(contentType) || bytes.subarray(0, 5).toString() === '%PDF-';
      const isZip = /spreadsheetml|application\\/zip|ms-excel/i.test(contentType) || bytes.subarray(0, 2).toString() === 'PK';
      const isCsv = /text\\/csv|application\\/csv/i.test(contentType) || /\\.csv(?:[?#]|$)/i.test(link.href);
      if (!isPdf && !isZip && !isCsv) {
        item.downloaded = false; item.unsupportedType = true;
        audit.files.push(item); continue;
      }
      const ext = isPdf ? 'pdf' : /\\.xlsx/i.test(disposition + link.href) || /spreadsheetml/i.test(contentType) ? 'xlsx' :
        /\\.xls/i.test(disposition + link.href) || /ms-excel/i.test(contentType) ? 'xls' :
        isCsv ? 'csv' : 'zip';
      const jurisdiction = (link.rowText || link.text || 'file').match(jurisdictionPattern)?.[0] || 'jurisdiction-' + (i + 1);
      const safe = jurisdiction.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      const path = 'candidate/pha023_digemid_' + safe + '.' + ext;
      fs.writeFileSync(path, bytes);
      item.downloaded = true; item.fileName = path; item.bytes = bytes.length;
      item.sha256 = crypto.createHash('sha256').update(bytes).digest('hex');
      item.rawDataKeptInRunnerOnly = true;
      audit.files.push(item);
    }
    audit.sourceUrls = unique.map(x => x.href);
    audit.status = audit.files.some(x => x.downloaded) ? 'source-files-downloaded-for-audit' : 'no-report-file-downloaded';
  } catch (error) {
    audit.error = String(error && error.message || error);
    audit.status = 'source-audit-error';
  }
  fs.writeFileSync('candidate/pha023_digemid_report_audit.json', JSON.stringify(audit, null, 2));
  console.log(JSON.stringify(audit, null, 2));
  await browser.close();
})();