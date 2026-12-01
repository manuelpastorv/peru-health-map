const { chromium } = require('playwright');
const fs = require('node:fs');
const crypto = require('node:crypto');

const archiveUrl = 'https://www.datosabiertos.gob.pe/dataset/data-hist%C3%B3rica-del-registro-de-camas-diarias-disponibles-y-ocupadas-superintendencia-0';

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const audit = { contract: 'PHA-022', attemptedAt: new Date().toISOString(), attempts: 1, sourceRequeriedByPHA020: false, packageShowCalled: false, packageSearchCalled: false, rawFileRetainedInArtifact: false };
  try {
    const response = await page.goto(archiveUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(1500);
    audit.archivePage = { status: response?.status() ?? null, finalUrl: page.url(), title: await page.title() };
    const links = await page.locator('a[href]').evaluateAll(nodes => nodes.map(a => ({
      text: (a.innerText || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 180),
      href: a.href
    })).filter(a => a.href));
    audit.archiveLinks = links.filter(a => /cama|f500|resource|recurso|download|descarga|file/i.test(a.text + ' ' + a.href)).slice(0, 50);
    const canonicalArchive = new URL(archiveUrl);
    canonicalArchive.hash = '';
    const sameArchivePage = href => {
      try { const candidate = new URL(href); candidate.hash = ''; return candidate.href === canonicalArchive.href; }
      catch { return false; }
    };
    const dataLinks = links.filter(a =>
      !sameArchivePage(a.href) &&
      /cama|f500/i.test(a.text + ' ' + a.href) &&
      !/diccionario|definicion|definition/i.test(a.text + ' ' + a.href) &&
      (/\/sites\/default\/files\//i.test(a.href) || /\/dataset\/.+\/resource\//i.test(a.href) || /\.csv(?:[?#]|$)/i.test(a.href) || /\.xlsx?(?:[?#]|$)/i.test(a.href))
    );
    const dataLink = dataLinks[0];
    if (dataLink) {
      audit.resourceCandidate = { text: dataLink.text, url: dataLink.href };
      const resourceResponse = await page.goto(dataLink.href, { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(e => { audit.resourceNavigationError = String(e.message || e); return null; });
      audit.resourcePage = { status: resourceResponse?.status() ?? null, finalUrl: page.url(), title: await page.title() };
      const resourceLinks = await page.locator('a[href]').evaluateAll(nodes => nodes.map(a => ({
        text: (a.innerText || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 180),
        href: a.href
      })).filter(a => a.href && /cama|f500|download|descarga|file|csv|xlsx|xls|zip/i.test(a.text + ' ' + a.href)).slice(0, 50)).catch(() => []);
      audit.resourceLinks = resourceLinks;
      const direct = resourceLinks.find(a => /\.(csv|xlsx|xls|zip|json|parquet)(?:[?#]|$)/i.test(a.href)) ||
        resourceLinks.find(a => /sites\/default\/files\//i.test(a.href) && !/definicion|diccionario/i.test(a.href)) ||
        resourceLinks.find(a => /download|descarga|file/i.test(a.href) && !/definicion|diccionario/i.test(a.href)) ||
        dataLink;
      audit.selectedFileLink = { text: direct.text, url: direct.href };
      const file = await context.request.get(direct.href, { timeout: 120000, headers: { referer: archiveUrl } });
      const headers = file.headers();
      const contentType = headers['content-type'] || '';
      const disposition = headers['content-disposition'] || '';
      audit.download = { status: file.status(), contentType, contentDisposition: disposition, finalUrl: file.url() };
      const bytes = file.ok() ? await file.body() : Buffer.alloc(0);
      const isPdf = /application\/pdf/i.test(contentType) || bytes.subarray(0, 5).toString() === '%PDF-';
      const isZip = /spreadsheetml|application\/zip/i.test(contentType) || bytes.subarray(0, 2).toString() === 'PK';
      const isCsv = /text\/csv|application\/csv/i.test(contentType) || /\.csv(?:[?#]|$)/i.test(disposition + direct.href);
      const dataFile = file.ok() && !isPdf && !/text\/html|application\/json/i.test(contentType) && (isZip || isCsv || /ms-excel/i.test(contentType));
      if (dataFile) {
        const ext = /\.xlsx/i.test(disposition + direct.href) || /spreadsheetml/i.test(contentType) ? 'xlsx' :
          /\.xls/i.test(disposition + direct.href) || /ms-excel/i.test(contentType) ? 'xls' :
          /\.csv/i.test(disposition + direct.href) || /csv/i.test(contentType) ? 'csv' : 'zip';
        const path = 'candidate/pha022_f5002_archive.' + ext;
        fs.writeFileSync(path, bytes);
        audit.download.fileName = path;
        audit.download.bytes = bytes.length;
        audit.download.sha256 = crypto.createHash('sha256').update(bytes).digest('hex');
        audit.download.retainedForInspectionOnly = true;
      } else {
        audit.download.noDataFile = true;
        audit.download.ignoredPdf = isPdf;
      }
    } else {
      audit.status = 'no-data-link-in-archive-record';
    }
  } catch (error) {
    audit.error = String(error && error.message || error);
  }
  fs.writeFileSync('candidate/pha022_susalud_archive_audit.json', JSON.stringify(audit, null, 2));
  await browser.close();
})();