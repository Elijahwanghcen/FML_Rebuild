// Public ShowcaseIDX search of a brokerage site, read by map box: rented units (with rent and date) and units for rent.
// node showcaseidx_area.js <search page> <south,west,north,east> <out.json> [delay_s=10] [max_price=7000]
// Loads the page once in a browser and repeats the page's own search request; no login. Facts and image links only (no agent, office, remarks).
// Any answer that is not 200 stops the run with an error; a refusal is never retried; a network failure is retried once.
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const [url, box, out, d, mp] = process.argv.slice(2); const delay = (+d || 10) * 1000, max_price = +mp || 7000;
  const [s, w, n, e] = box.split(',').map(Number);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1470, height: 800 } });
  let tpl = null; p.on('request', r => { if (/search\/results/.test(r.url())) tpl = tpl || { u: r.url(), b: r.postData() }; });
  const r0 = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }); if (r0.status() !== 200) throw new Error('page ' + r0.status());
  await p.waitForTimeout(10000); if (!tpl) throw new Error('no search request seen');
  const KEEP = ['address', 'unit_number', 'city', 'zip', 'subdivision', 'building', 'status', 'sale_type', 'property_type', 'price', 'bedrooms', 'bathrooms', 'halfbaths', 'sqft', 'year_built', 'latitude', 'longitude', 'close_date', 'orig_mls_number', 'public_mls_id', 'image', 'images', 'images_total'];
  const rows = {}, stats = {}; let keys = null;
  const ask = async (sale_type, bx, page) => {
    const body = { ...JSON.parse(tpl.b), page, sale_type, max_price, bounds: bx.join(','), use_bounds: true, map_center: { lat: (bx[0] + bx[2]) / 2, lng: (bx[1] + bx[3]) / 2, lon: (bx[1] + bx[3]) / 2 }, map_zoom: 14 };
    await p.waitForTimeout(delay);
    const go = () => p.evaluate(async ([u, b]) => { const r = await fetch(u, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) }); return { s: r.status, t: await r.text() }; }, [tpl.u, body]);
    const a = await go().catch(async e => { if (!/Failed to fetch/.test(e.message)) throw e; console.log('network blip, one retry in 60 s'); await p.waitForTimeout(60000); return go(); });
    if (a.s !== 200) throw new Error('search answered ' + a.s + ' ' + a.t.slice(0, 200)); return JSON.parse(a.t);
  };
  const save = () => fs.writeFileSync(out, JSON.stringify({ source: url, listing_url: new URL('listing/', url.endsWith('/') ? url : url + '/').href + 'SEF/{mls}/{city}/{slug}', box, read: new Date().toISOString(), stats, keys, rows: Object.values(rows) }, null, 0));
  const walk = async (st, bx, depth) => {
    let page = 1, seen = 0, total = 0;
    while (true) {
      const j = await ask(st, bx, page); total = j.total;
      if (page === 1 && total > 400 && depth < 5) { // split a full box in four
        const [N, W, S, E] = bx, cy = (N + S) / 2, cx = (E + W) / 2;
        console.log('split', st, total); for (const q of [[N, W, cy, cx], [N, cx, cy, E], [cy, W, S, cx], [cy, cx, S, E]]) await walk(st, q, depth + 1); return; }
      const L = j.results || []; if (!keys && L[0]) keys = Object.keys(L[0]);
      for (const x of L) { const o = {}; for (const k of KEEP) if (x[k] !== undefined) o[k] = x[k]; rows[(x.orig_mls_number || x.address) + st] = o; }
      seen += L.length; stats[st + ' ' + bx.map(v => v.toFixed(4)).join(',')] = { total, seen }; save(); console.log(st, 'page', page, seen + '/' + total, 'kept', Object.keys(rows).length);
      const old = L.length && L.every(x => x.close_date && new Date(x.close_date) < Date.now() - 750 * 864e5);   // newest first
      if (!L.length || seen >= total || page >= 40 || old) break; page++;
    }
  };
  // the site writes a box as north,west,south,east
  const full = [n, w, s, e];
  for (const st of ['Sold', 'For Rent']) await walk(st, full, 0);
  save(); await b.close(); process.exit(0);
})().catch(e => { console.error('FAILED', e.message); process.exit(2); });
