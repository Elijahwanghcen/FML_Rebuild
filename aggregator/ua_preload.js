// node --require ./ua_preload.js dom_extract.js ...
// reference/legacy_ut_scraper/extractors/dom_extract.js must stay a byte copy of FML_Data's, and it hard-codes a
// Chrome/126 userAgent. Since 2026-12-13 SiteGround (35.209.150.94) resets every request with that UA. This hook
// replaces the userAgent of every Playwright context with FML_UA (aggregator/common.py UA) without touching the copy.
const UA = process.env.FML_UA;
if (UA) {
  const Module = require('module');
  const load = Module._load;
  const withUA = (opts) => Object.assign({}, opts || {}, { userAgent: UA });
  Module._load = function (request, ...rest) {
    const mod = load.call(this, request, ...rest);
    if (request === 'playwright' && mod && mod.chromium && !mod.chromium.__fmlUA) {
      const bt = mod.chromium;
      const launch = bt.launch.bind(bt);
      bt.launch = async (...a) => {
        const browser = await launch(...a);
        const newContext = browser.newContext.bind(browser), newPage = browser.newPage.bind(browser);
        browser.newContext = (opts) => newContext(withUA(opts));
        browser.newPage = (opts) => newPage(withUA(opts));
        return browser;
      };
      const persistent = bt.launchPersistentContext.bind(bt);
      bt.launchPersistentContext = (dir, opts) => persistent(dir, withUA(opts));
      bt.__fmlUA = true;
    }
    return mod;
  };
}
