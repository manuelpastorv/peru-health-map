const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const out = path.join('candidate', 'pha019_reunis_probe.json');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ acceptDownloads: true, viewport: { width: 1440, height: 1000 } });
  const requests = [];
  page.on('request', request => {
    const url = new URL(request.url());
    if (/powerbi|reunis|sismed|digemid/i.test(url.hostname + url.pathname)) {
      requests.push({ method: request.method(), host: url.hostname, path: url.pathname, resource: request.resourceType() });
    }
  });
  const result = { contract: 'PHA-019', source: 'https://www.minsa.gob.pe/Reunis/?niv=5&op=3', attemptedAt: new Date().toISOString(), attempts: 1 };
  try {
    const response = await page.goto(result.source, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(5000);
    result.landing = { status: response && response.status(), title: await page.title(), url: page.url() };
    const links = await page.locator('a').evaluateAll(nodes => nodes.map(a => ({ text: (a.innerText || a.getAttribute('aria-label') || '').trim(), href: a.href })).filter(a => /powerbi|disponibilidad|medicamento/i.test(a.text + ' ' + a.href)));
    result.reportLinks = links;
    const report = links.find(a => /disponibilidad.*(eess|establecimiento|ipress)/i.test(a.text)) || links.find(a => /powerbi/i.test(a.href));
    if (!report) throw new Error('No se encontró enlace Power BI de disponibilidad en el portal REUNIS');
    await page.goto(report.href, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.waitForTimeout(15000);
    result.report = { title: await page.title(), url: page.url(), frames: page.frames().map(f => ({ name: f.name(), url: f.url().split('?')[0] })) };
    result.visible = [];
    for (const frame of page.frames()) {
      try {
        const text = await frame.locator('body').innerText({ timeout: 5000 });
        const buttons = await frame.locator('button,[role="button"],[role="menuitem"]').evaluateAll(nodes => nodes.slice(0, 100).map(n => ({ role: n.getAttribute('role'), label: (n.getAttribute('aria-label') || n.innerText || n.title || '').trim().slice(0, 140) })));
        result.visible.push({ frameUrl: frame.url().split('?')[0], text: text.slice(0, 5000), controls: buttons });
      } catch {}
    }
    await page.screenshot({ path: 'candidate/pha019_reunis_report.png', fullPage: true }).catch(() => {});
    const exportControl = page.getByRole('button', { name: /export data|exportar datos/i }).first();
    if (await exportControl.count()) {
      await exportControl.click({ timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(1500);
      result.exportMenu = await page.locator('body').innerText().catch(() => '');
      result.exportMenu = result.exportMenu.slice(-2500);
    }
    result.network = [...new Map(requests.map(r => [r.method + ' ' + r.host + r.path, r])).values()].slice(0, 200);
  } catch (error) {
    result.error = String(error && error.message || error);
    result.network = [...new Map(requests.map(r => [r.method + ' ' + r.host + r.path, r])).values()].slice(0, 200);
  }
  fs.writeFileSync(out, JSON.stringify(result, null, 2));
  await browser.close();
})();
