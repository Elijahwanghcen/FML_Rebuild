// Run one dom_extract.js parser against a saved HTML file. No Chromium.
// Usage: node run_dom_html.js <backend> <html> [page-url]
// NODE_PATH must include jsdom. The page's own scripts are stripped.
const fs = require('fs');
const vm = require('vm');
const path = require('path');
const Module = require('module');

const orig = Module.prototype.require;
Module.prototype.require = function (id) {
  if (id === 'playwright') return { chromium: {} };
  return orig.apply(this, arguments);
};

const { JSDOM } = require('jsdom');
const backend = process.argv[2];
const htmlPath = process.argv[3];
const pageUrl = process.argv[4] || 'https://example.test/';
const domJs = path.resolve(__dirname, '../../reference/legacy_ut_scraper/extractors/dom_extract.js');
const src = fs.readFileSync(domJs, 'utf8');
const cut = src.lastIndexOf('(async () => {');
const wrapped = src.slice(0, cut) + '\nmodule.exports = { PARSERS, normalize, IMG_HELPER };';
const m = { exports: {} };
vm.runInNewContext(wrapped, {
  console, require, module: m, exports: m.exports, process, Buffer, URL, setTimeout, clearTimeout,
});
const { PARSERS, normalize, IMG_HELPER } = m.exports;
if (!PARSERS[backend]) {
  process.stderr.write('unknown backend ' + backend + '\n');
  process.exit(2);
}
const html = fs.readFileSync(htmlPath, 'utf8').replace(/<script\b[\s\S]*?<\/script>/gi, '');
const dom = new JSDOM(html, { url: pageUrl, runScripts: 'dangerously' });
const script = dom.window.document.createElement('script');
script.textContent = `${IMG_HELPER}\nglobalThis.__parsed = (${PARSERS[backend].toString()})();`;
dom.window.document.documentElement.appendChild(script);
const data = dom.window.__parsed;
const rows = normalize(backend, data);
process.stdout.write(JSON.stringify({ rows }));
