// Playwright render fallback: node render.js <url> <out.html> [--headed]
require('./shared_browser');   // attach to the one long-lived scrape Chrome (FML_SHARED_BROWSER=0: off)
const { chromium } = require('playwright');
(async () => {
  const [url, out, flag] = process.argv.slice(2);
  const browser = await chromium.launch({ headless: flag !== '--headed' });
  const ctx = await browser.newContext({ locale: 'en-US', viewport: { width: 1440, height: 900 },
    userAgent: process.env.FML_UA || 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36' });
  const page = await ctx.newPage();
  // Callers kill this process at 120 s (SIGKILL), which leaked its tab into the shared Chrome: 185 open tabs stalled
  // every campus on 2026-12-15. Close the tab and stop on our own before that.
  setTimeout(async () => {
    console.error('ERR render watchdog 90 s', url);
    setTimeout(() => process.exit(3), 5000);
    await browser.close().catch(() => {});
    process.exit(3);
  }, 90000).unref();
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await page.waitForTimeout(3500);
    // Opt-in. A SiteGround check that a browser clears on its own needs the floor-plan node, not a 3.5 s dump.
    // Unset, this is the same 3.5 s wait as before. An interactive "complete the captcha" page is left as-is.
    const sel = process.env.RENDER_SELECTOR || '';
    const extra = parseInt(process.env.RENDER_WAIT_MS || '0', 10);
    if (sel) {
      try { await page.waitForSelector(sel, { timeout: extra || 25000 }); } catch (e) { /* dump whatever loaded */ }
      await page.waitForTimeout(800);
    } else if (extra) {
      await page.waitForTimeout(extra);
    }
    for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 2500); await page.waitForTimeout(500); }
    require('fs').writeFileSync(out, await page.content());
  } catch (e) { console.error('ERR', e.message); process.exitCode = 2; }
  await browser.close();
})();
