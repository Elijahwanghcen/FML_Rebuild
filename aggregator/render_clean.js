// One plain page load in a fresh, cookie-free context of the shared scrape Chrome: node render_clean.js <url> <out.html>
// For sites that answer plain scripts with 403 but load in a browser (Elijah, 2026-12-15). Firm limits: no saved
// clearance, no user-agent override, no retry, no waiting on a challenge. Exit 7 = refusal or bot check; nothing is written.
require('./orphan_worker');
const { chromium } = require('playwright');
const RX = /just a moment|attention required|access denied|pardon our interruption|robot check|verify(ing)? you are (a )?human|performing security verification|checking your browser|captcha-delivery|_Incapsula_Resource|px-captcha|cf_chl_opt|unusual traffic/i;
(async () => {
  const [url, out] = process.argv.slice(2);
  const b = await chromium.connectOverCDP('http://127.0.0.1:' + (process.env.FML_SHARED_PORT || '9335'), { timeout: 70000 });
  const c = await b.newContext({ viewport: { width: 1440, height: 900 }, locale: 'en-US', serviceWorkers: 'block' });
  const quit = async code => { await c.close().catch(() => {}); await b.close().catch(() => {}); process.exit(code); };
  setTimeout(() => { console.error('ERR watchdog 80 s', url); quit(3); }, 80000).unref();
  try {
    const p = await c.newPage(), r = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    let h = await p.content();
    const bad = () => !r || r.status() >= 400 || r.headers()['cf-mitigated'] || RX.test(h);
    if (bad()) { console.error('STOPPED refusal or bot check', r && r.status(), url); return quit(7); }
    await p.waitForTimeout(3500);
    for (let i = 0; i < 4; i++) { await p.mouse.wheel(0, 2500); await p.waitForTimeout(500); }
    h = await p.content();
    if (bad()) { console.error('STOPPED bot check after load', url); return quit(7); }
    require('fs').writeFileSync(out, h); return quit(0);
  } catch (e) { console.error('ERR', e.message.slice(0, 200)); return quit(2); }
})();
