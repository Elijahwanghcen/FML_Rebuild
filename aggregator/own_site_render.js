// Own-site photo pass with a real (headless) browser: for galleries that load with JavaScript, which the saved
// crawl pages (building_photos.py) cannot see. Reads only. Never a listing site (the queue holds own/manager sites).
//
//   NODE_PATH=$(npm root -g) node own_site_render.js <queue.json> <out.json> [concurrency]
//
// queue: [{i, campus, id, name, url}]. For each building: open its page, scroll, collect every image (img currentSrc,
// largest srcset entry, data-src/data-lazy, CSS backgrounds, og:image) with its rendered size; then follow up to 4
// same-site links that name the building (name words, or street number + street word) or are gallery/photos pages.
// On a manager hub page (a list of many buildings) only the links that name this building are followed.
// out: {"campus/id": {pages:[...], imgs:[{src, w, h, alt, page}]}}. Size checks and the eye check come after.
const { chromium } = require('playwright');
const fs = require('fs');
const [, , qf, of, conc = '6'] = process.argv;
const Q = JSON.parse(fs.readFileSync(qf, 'utf8'));
const STOP = new Set(['apartments', 'apartment', 'apts', 'the', 'at', 'of', 'and', 'condominiums', 'condominium', 'condo',
  'st', 'ave', 'street', 'avenue', 'rd', 'road', 'dr', 'se', 'ne', 'nw', 'sw', 'n', 's', 'e', 'w', 'east', 'west', 'i', 'ii']);
function keys(name) {
  const num = (name.match(/^\d+(-\d+)?/) || [''])[0].split('-')[0];
  const words = name.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(w => w && !STOP.has(w) && !/^\d+$/.test(w));
  return { num, words };
}
function names(link, k) {
  const s = (link.href + ' ' + link.text).toLowerCase();
  if (k.num) return s.includes(k.num) && (!k.words.length || k.words.some(w => s.includes(w)));
  return k.words.length && k.words.every(w => s.includes(w));
}
const COLLECT = () => {
  const out = [], seen = new Set();
  const add = (src, w, h, alt) => { if (!src || src.startsWith('data:')) return; try { src = new URL(src, location.href).href } catch (e) { return }
    if (seen.has(src)) return; seen.add(src); out.push({ src, w, h, alt: (alt || '').slice(0, 120) }); };
  const og = document.querySelector('meta[property="og:image"]'); if (og) add(og.content, 0, 0, 'og:image');
  for (const im of document.querySelectorAll('img')) {
    add(im.currentSrc || im.src, im.naturalWidth, im.naturalHeight, im.alt);
    const ss = im.getAttribute('srcset') || im.getAttribute('data-srcset');
    if (ss) { const best = ss.split(',').map(x => x.trim().split(/\s+/)).sort((a, b) => parseInt(b[1] || 0) - parseInt(a[1] || 0))[0]; if (best) add(best[0], 0, 0, im.alt); }
    for (const a of ['data-src', 'data-lazy', 'data-lazy-src', 'data-original', 'data-full', 'data-large_image']) { const v = im.getAttribute(a); if (v) add(v, 0, 0, im.alt); }
  }
  for (const a of document.querySelectorAll('a[href]')) if (/\.(jpe?g|png|webp)(\?|$)/i.test(a.href)) add(a.href, 0, 0, a.title || a.textContent);
  for (const el of document.querySelectorAll('div,section,figure,li,a,span')) {
    const bg = getComputedStyle(el).backgroundImage; const m = bg && bg.match(/url\(["']?([^"')]+)/); if (m) add(m[1], el.clientWidth, el.clientHeight, el.getAttribute('aria-label') || '');
  }
  const links = [...document.querySelectorAll('a[href]')].map(a => ({ href: a.href.split('#')[0], text: (a.textContent || '').trim().slice(0, 80) }));
  return { imgs: out, links, title: document.title };
};
async function visit(ctx, url) {
  const p = await ctx.newPage();
  try {
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await p.waitForTimeout(2500);
    for (let y = 0; y < 8; y++) { await p.mouse.wheel(0, 1500); await p.waitForTimeout(400); }
    await p.waitForTimeout(1200);
    return await p.evaluate(COLLECT);
  } catch (e) { return { imgs: [], links: [], title: '', error: String(e).slice(0, 160) }; }
  finally { await p.close(); }
}
(async () => {
  const br = await chromium.launch();
  const ctx = await br.newContext({ viewport: { width: 1400, height: 1000 } });
  const res = {}; let idx = 0;
  async function worker() {
    while (idx < Q.length) {
      const b = Q[idx++]; const k = keys(b.name); const host = new URL(b.url).host.replace(/^www\./, '');
      const r = { pages: [], imgs: [] };
      const first = await visit(ctx, b.url);
      r.pages.push({ url: b.url, title: first.title, error: first.error, n: first.imgs.length });
      const same = (first.links || []).filter(l => { try { return new URL(l.href).host.replace(/^www\./, '') === host } catch (e) { return false } });
      const named = same.filter(l => names(l, k));
      const hub = same.filter(l => /\/(property|properties|listing|listings|unit|residence|building|community)\b/i.test(l.href)).length > 8;
      const pageNamesIt = names({ href: b.url, text: first.title || '' }, k);
      if (!hub || pageNamesIt) for (const im of first.imgs) r.imgs.push({ ...im, page: b.url });
      const gal = hub && !pageNamesIt ? [] : same.filter(l => /gallery|photos?\b|tour/i.test(l.href + ' ' + l.text));
      const follow = [...new Set([...named, ...gal].map(l => l.href))].filter(u => u !== b.url).slice(0, 4);
      for (const u of follow) {
        const v = await visit(ctx, u);
        r.pages.push({ url: u, title: v.title, error: v.error, n: v.imgs.length });
        for (const im of v.imgs) r.imgs.push({ ...im, page: u });
      }
      r.hub = hub; r.named_links = named.length;
      res[`${b.campus}/${b.id}`] = r;
      console.log(`${b.i}\t${b.campus}/${b.id}\thub=${hub}\tnamed=${named.length}\tpages=${r.pages.length}\timgs=${r.imgs.length}`);
      fs.writeFileSync(of, JSON.stringify(res));
    }
  }
  await Promise.all(Array.from({ length: +conc }, worker));
  await br.close();
})();
