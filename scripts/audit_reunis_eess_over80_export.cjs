const { chromium } = require('playwright');
const fs = require('node:fs');
const crypto = require('node:crypto');

const reportUrl = 'https://app.powerbi.com/view?r=eyJrIjoiYjZkMzFkN2ItZWNlOC00MGNkLTgyMDYtMDhiOTNlODdhMzczIiwidCI6Ijc5MDVjMWZjLTkzM2MtNDUyYS04YjgzLWIyZTU2NDU1ZDE2YSIsImMiOjR9';

(async () => {
  fs.mkdirSync('candidate', { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const audit = { contract: 'PHA-025', attemptedAt: new Date().toISOString(), reportLabel: 'EESS con disponibilidad > 80%', distinctFromPHA019: true, distinctFromPHA024: true, rawFilesRetainedInArtifact: false };
  try {
    const response = await page.goto(reportUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.waitForTimeout(20000);
    audit.report = { status: response?.status() ?? null, title: await page.title(), finalUrl: new URL(page.url()).origin + new URL(page.url()).pathname };
    const frames = [];
    for (const frame of page.frames()) {
      try {
        const summary = await frame.locator('body').evaluate(body => {
          const text = (body.innerText || '').toLowerCase();
          const controls = [...body.querySelectorAll('button,[role="button"],[role="menuitem"]')].map(n =>
            (n.getAttribute('aria-label') || n.getAttribute('title') || n.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 100)
          ).filter(Boolean).slice(0, 100);
          return {
            title: document.title,
            textLength: text.length,
            hasAvailabilityTerms: /disponibilidad|availability|stock|abastec/.test(text),
            hasJurisdictionTerms: /jurisdic|disa|diresa|geresa|region|regi[oó]n/.test(text), hasFacilityTerms: /eess|establecimiento|facility/.test(text), hasOver80Threshold: /80\s?%|80 percent|mayor al 80/i.test(text),
            hasExportTerms: /export data|exportar datos|datos resumidos|summarized data/.test(text),
            controls
          };
        });
        const u = new URL(frame.url());
        frames.push({ host: u.hostname, path: u.pathname, ...summary });
      } catch {}
    }
    audit.frames = frames;
    const contexts = [page, ...page.frames()];
    let exportMenuOpened = false;
    let exportSurface = null;
    for (const surface of contexts) {
      const exportButton = surface.locator('button[aria-label*="Export data" i],button[aria-label*="Exportar datos" i],[role="button"][aria-label*="Export data" i],[role="button"][aria-label*="Exportar datos" i]').first();
      if (await exportButton.count().catch(() => 0)) {
        await exportButton.click({ timeout: 5000 }).catch(() => {});
        await page.waitForTimeout(1000);
        exportMenuOpened = true;
        exportSurface = surface;
        break;
      }
    }
    audit.exportMenuOpened = exportMenuOpened;
    if (exportMenuOpened) {
      audit.summarizedExportOptionVisible = await exportSurface.getByText(/summarized data|datos resumidos/i).count().catch(() => 0) > 0;
      const buttons = await exportSurface.locator('[role="menu"] *,[role="dialog"] *,[role="menuitem"]').evaluateAll(nodes =>
        nodes.map(n => (n.getAttribute('aria-label') || n.getAttribute('title') || n.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 100)
      ).filter(Boolean).slice(0, 80)).catch(() => []);
      audit.exportMenuLabels = buttons;
      const summaryOption = exportSurface.getByText(/summarized data|datos resumidos/i).first();
      if (audit.summarizedExportOptionVisible) {
        const downloadPromise = page.waitForEvent('download', { timeout: 20000 }).catch(() => null);
        await summaryOption.click({ timeout: 5000 }).catch(() => {});
        await page.waitForTimeout(800);
        const exportButton = exportSurface.getByRole('button', { name: /export|exportar/i }).last();
        if (await exportButton.count().catch(() => 0)) await exportButton.click({ timeout: 5000 }).catch(() => {});
        const download = await downloadPromise;
        if (download) {
          const suggested = download.suggestedFilename();
          const safeExt = /\\.(csv|xlsx|xls|json)$/i.exec(suggested)?.[1]?.toLowerCase() || 'bin';
          const file = 'candidate/pha025_reunis_eess_over80.' + safeExt;
          await download.saveAs(file);
          const bytes = fs.readFileSync(file);
          audit.download = { suggestedFilename: suggested.replace(/[^A-Za-z0-9._-]/g, '_'), fileName: file, bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex'), retainedForInspectionOnly: true };
        } else {
          audit.download = { status: 'no-download-event' };
        }
      }
    }
    audit.status = audit.download?.bytes ? 'summarized-export-downloaded' : 'no-summarized-export-downloaded';
  } catch (error) {
    audit.error = String(error && error.message || error);
    audit.status = 'report-audit-error';
  }
  fs.writeFileSync('candidate/pha025_reunis_eess_over80_audit.json', JSON.stringify(audit, null, 2));
  console.log(JSON.stringify(audit, null, 2));
  await browser.close();
})();