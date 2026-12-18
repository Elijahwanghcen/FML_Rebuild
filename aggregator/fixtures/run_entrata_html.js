// Run entrata_pp's page parser (the function dom_extract.js evaluates in the browser)
// against a saved HTML file. No Chromium: jsdom supplies the DOM. The page's own
// scripts are stripped so only the parser runs. Usage: node run_entrata_html.js <html> [page-url]
// NODE_PATH must include jsdom.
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
const domJs = path.resolve(__dirname, '../../reference/legacy_ut_scraper/extractors/dom_extract.js');
const src = fs.readFileSync(domJs, 'utf8');
const cut = src.lastIndexOf('(async () => {');
const wrapped = src.slice(0, cut) + '\nmodule.exports = { PARSERS, normalize, IMG_HELPER };';
const m = { exports: {} };
vm.runInNewContext(wrapped, {
  console, require, module: m, exports: m.exports, process, Buffer, URL, setTimeout, clearTimeout,
});
const { PARSERS, normalize, IMG_HELPER } = m.exports;
const htmlPath = process.argv[2];
const pageUrl = process.argv[3] || 'https://www.1883atx.com/austin/1883-at-cameron/student/';
// Drop the page's own scripts (analytics, Entrata bundles). The floor-plan cards are
// server-rendered; running those scripts pulls third-party chunks and is not the parser.
const html = fs.readFileSync(htmlPath, 'utf8').replace(/<script\b[\s\S]*?<\/script>/gi, '');
const dom = new JSDOM(html, { url: pageUrl, runScripts: 'dangerously' });
const script = dom.window.document.createElement('script');
script.textContent = `${IMG_HELPER}\nglobalThis.__parsed = (${PARSERS.entrata_pp.toString()})();`;
dom.window.document.documentElement.appendChild(script);
const data = dom.window.__parsed;
const rows = normalize('entrata_pp', data);
process.stdout.write(JSON.stringify({ variant: data.variant, rows }));
