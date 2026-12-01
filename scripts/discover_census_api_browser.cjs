#!/usr/bin/env node
// PHA-016 final bounded browser inspection. Store request metadata only: no query
// strings, headers, response bodies, cookies, API keys, or individual records.
const { chromium } = require('playwright');
const PAGE = 'https://censos2025.inei.gob.pe/resultados/descarga-de-datos/cuadros-estadisticos/cuadros-interactivos';
const allowed = (host) => host === 'inei.gob.pe' || host.endsWith('.inei.gob.pe');
const cleanUrl = (raw) => {
  try {
    const u = new URL(raw);
    if (!allowed(u.hostname)) return null;
    return { host: u.hostname, path: u.pathname };
  } catch { return null; }
};
(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ acceptDownloads: false });
  const requests = new Map();
  page.on('request', (request) => {
    const safe = cleanUrl(request.url());
    if (!safe) return;
    const key = request.method() + ' ' + safe.host + safe.path;
    if (!requests.has(key)) requests.set(key, { method: request.method(), ...safe, status: null, resource_type: request.resourceType() });
  });
  page.on('response', (response) => {
    const safe = cleanUrl(response.url());
    if (!safe) return;
    const key = response.request().method() + ' ' + safe.host + safe.path;
    const record = requests.get(key) || { method: response.request().method(), ...safe, resource_type: response.request().resourceType() };
    record.status = response.status();
    record.content_type = (response.headers()['content-type'] || '').split(';')[0];
    requests.set(key, record);
  });
  let report;
  try {
    const response = await page.goto(PAGE, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(12000);
    const initial = await page.evaluate(() => ({
      title: document.title,
      base: document.querySelector('base')?.getAttribute('href') || null,
      text: (document.body?.innerText || '').replace(/\\s+/g, ' ').slice(0, 1800),
      selects: [...document.querySelectorAll('select')].slice(0, 20).map((el, i) => ({
        index: i, label: (el.labels?.[0]?.innerText || el.getAttribute('aria-label') || el.name || el.id || '').slice(0, 160),
        options: [...el.options].slice(0, 80).map(o => ({ text: o.text.trim().slice(0, 120), value_present: Boolean(o.value), disabled: o.disabled }))
      })),
      buttons: [...document.querySelectorAll('button,[role=button]')].slice(0, 60).map(el => (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 140)).filter(Boolean)
    }));
    // Select the first real option in at most four native selectors to trigger
    // only the portal's own metadata requests, then record any resulting routes.
    const selectorCount = await page.locator('select').count();
    for (let i = 0; i < Math.min(selectorCount, 4); i++) {
      const options = await page.locator('select').nth(i).locator('option').evaluateAll(os => os.map(o => ({ value:o.value, disabled:o.disabled })));
      const candidate = options.find(o => o.value && !o.disabled);
      if (candidate) {
        await page.locator('select').nth(i).selectOption(candidate.value).catch(() => {});
        await page.waitForTimeout(900);
      }
    }
    await page.waitForTimeout(3500);
    report = {
      contract: 'PHA-016',
      source: PAGE,
      retrieved_at_utc: new Date().toISOString(),
      page_http_status: response?.status() ?? null,
      page_title: initial.title,
      base_href: initial.base,
      visible_text_excerpt: initial.text,
      native_selects: initial.selects,
      buttons: initial.buttons,
      first_party_requests: [...requests.values()].slice(0, 250),
      privacy: 'No URL query strings, request headers, cookies, response bodies, or census records retained.',
      decision: 'route discovery only; values not acquired or integrated'
    };
    console.log(JSON.stringify(report));
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error('PHA-016 browser inspection failed:', String(error).slice(0, 500));
  process.exitCode = 1;
});
