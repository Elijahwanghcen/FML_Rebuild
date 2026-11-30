// Screenshot a page for extractor verification.
// Usage: NODE_PATH=$(npm root -g) node screenshot.js <url> <outfile.png> [waitSelector]
const { chromium } = require('playwright');
const UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36';

(async () => {
  const [url, out, waitSel] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ userAgent: UA, viewport: { width: 1440, height: 2400 } })).newPage();
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  if (waitSel) { try { await page.waitForSelector(waitSel, { timeout: 25000 }); } catch (e) {} }
  await page.waitForTimeout(5000);
  await page.screenshot({ path: out, fullPage: false });
  console.log('saved', out);
  await browser.close();
})();
