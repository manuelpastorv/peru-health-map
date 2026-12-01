const { chromium } = require('playwright');
const fs = require('node:fs');

const reportUrl = 'https://www.minsa.gob.pe/reunis/?niv=3&op=3&tbl=2';

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const audit = { contract: 'PHA-026', attemptedAt: new Date().toISOString(), rawRowsRetained: false, rawFilesRetainedInArtifact: false };
  try {
    const response = await page.goto(reportUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.waitForTimeout(15000);
    audit.page = { status: response?.status() ?? null, title: await page.title(), finalUrl: page.url().split('?')[0] };
    audit.pageContent = await page.locator('body').evaluate(body => {
      const text = (body.innerText || '').replace(/\\s+/g, ' ').trim();
      const links = [...document.querySelectorAll('a[href]')].map(a => ({
        label: (a.innerText || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 100),
        host: (() => { try { return new URL(a.href).hostname; } catch { return null; } })(),
        path: (() => { try { return new URL(a.href).pathname; } catch { return null; } })()
      })).filter(x => x.label || x.host).slice(0, 80);
      const tables = [...document.querySelectorAll('table')].map(t => ({
        rows: t.querySelectorAll('tr').length,
        columns: [...(t.querySelector('tr')?.querySelectorAll('th,td') || [])].map(c => (c.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 80))
      })).slice(0, 20);
      const controls = [...document.querySelectorAll('button,[role="button"],[role="menuitem"]')].map(n =>
        (n.getAttribute('aria-label') || n.getAttribute('title') || n.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 100)
      ).filter(Boolean).slice(0, 80);
      return {
        textLength: text.length,
        hasBedTerms: /camas|hospitalizaci[oó]n|uci/i.test(text),
        hasAvailabilityTerms: /disponib|ocupad|operativ/i.test(text),
        linkHosts: links.map(x => x.host).filter(Boolean), tableShapes: tables.map(t => ({ rows: t.rows, columns: t.columns.length })), exportControlLabels: controls.filter(x => /export|descargar|download|csv|excel|xlsx/i.test(x))
      };
    });
    audit.frames = [];
    for (const frame of page.frames()) {
      try {
        const data = await frame.locator('body').evaluate(body => {
          const text = (body.innerText || '').replace(/\\s+/g, ' ').trim();
          const tables = [...body.querySelectorAll('table')].map(t => ({
            rows: t.querySelectorAll('tr').length,
            columns: [...(t.querySelector('tr')?.querySelectorAll('th,td') || [])].map(c => (c.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 80))
          })).slice(0, 20);
          const controls = [...body.querySelectorAll('button,[role="button"],[role="menuitem"]')].map(n =>
            (n.getAttribute('aria-label') || n.getAttribute('title') || n.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 100)
          ).filter(Boolean).slice(0, 80);
          return { textLength: text.length, hasBedTerms: /camas|hospitalizaci[oó]n|uci/i.test(text), hasAvailabilityTerms: /disponib|ocupad|operativ/i.test(text), tableShapes: tables.map(t => ({ rows: t.rows, columns: t.columns.length })), exportControlLabels: controls.filter(x => /export|descargar|download|csv|excel|xlsx/i.test(x)) };
        });
        const u = new URL(frame.url());
        audit.frames.push({ host: u.hostname, path: u.pathname, ...data });
      } catch {}
    }
    const allText = JSON.stringify([audit.pageContent, audit.frames]).toLowerCase();
    audit.exportControlVisible = /export|descargar|download|csv|excel|xlsx/.test(allText);
    audit.dataFileDownloaded = false;
    audit.status = audit.exportControlVisible ? 'report-exposes-potential-export-control-needs-manual-semantic-validation' : 'report-no-explicit-data-export-found';
  } catch (error) {
    audit.status = 'report-audit-error';
    audit.error = String(error && error.message || error);
  }
  fs.writeFileSync('candidate/pha026_reunis_bed_report_audit.json', JSON.stringify(audit, null, 2));
  console.log(JSON.stringify(audit, null, 2));
  await browser.close();
})();
