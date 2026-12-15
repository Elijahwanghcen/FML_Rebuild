// RealPage Online Leasing (oll-leasing.*/oll/?siteId=N#!/oll/search-floorplan): slow Angular app behind DataDome.
// node dom_realpage_oll.js <url>  -> JSON [{name, info, price, avail, img}] on stdout. Waits up to 90 s for the cards.
require('./shared_browser');   // attach to the one long-lived scrape Chrome (FML_SHARED_BROWSER=0: off)
const { chromium } = require('playwright');
(async () => {
  const url = process.argv[2];
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage();
  let out = [];
  try {
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForFunction(() => /\(\d+\) Available|Check Availability/.test(document.body.innerText), null, { timeout: 90000 });
    for (let i = 0; i < 5; i++) { await p.mouse.wheel(0, 2000); await p.waitForTimeout(800); }
    await p.waitForTimeout(3000);
    out = await p.evaluate(() => {
      const res = [];
      const heads = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && /^The\s|^\S/.test((e.innerText || '').trim())
        && /\d+\s*Baths?\s*\|\s*[\d,]+\s*sq ft/i.test((e.parentElement && e.parentElement.innerText || '')));
      // card = smallest ancestor holding one "sq ft" line and one price or availability line
      const cards = new Set();
      document.querySelectorAll('*').forEach(e => {
        const t = e.innerText || '';
        if ((t.match(/sq ft/g) || []).length === 1 && /\$[\d,]+/.test(t) && /Available|Check Availability/.test(t)) cards.add(e);
      });
      const minimal = [...cards].filter(c => ![...cards].some(o => o !== c && c.contains(o)));
      for (const c of minimal) {
        const lines = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
        const info = lines.find(l => /sq ft/.test(l)) || '';
        const name = lines[lines.indexOf(info) - 1] || '';
        const price = lines.find(l => /\$[\d,]+/.test(l)) || '';
        const avail = lines.find(l => /Available|Check Availability/.test(l)) || '';
        let img = '';
        c.querySelectorAll('*').forEach(e => { const bg = getComputedStyle(e).backgroundImage; if (!img && bg && /dimg\//.test(bg)) img = bg.match(/url\("?([^")]+)/)[1]; });
        if (!img) { const i = c.querySelector('img[src*="dimg"]'); if (i) img = i.src; }
        res.push({ name, info, price, avail, img });
      }
      return res;
    });
  } catch (e) { console.error('ERR', e.message); process.exitCode = 2; }
  process.stdout.write(JSON.stringify(out));
  await b.close();
})();
