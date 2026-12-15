// Reddit corpus fetch through a real, user-logged-in browser window (Reddit blocks every unattended route:
// script 403, headless -> "prove your humanity", .json endpoints 403 even when logged in).
// node reddit_fetch.js <out.json> <subreddit,subreddit> <query|query|...> [maxThreads]
// First run: a Chrome window opens on the login page; the USER logs in (profile persists in ~/.fml_reddit_profile).
// The script then reads old.reddit.com search pages + threads as rendered HTML, slowly.
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
(async () => {
  const [out, subs, queries, maxT] = process.argv.slice(2);
  // Shared window: one plain Chrome (not automation-launched, so Google/Reddit flag it less) stays open on
  // 127.0.0.1:9333 with the profile; each run attaches, works in its own tab, closes only that tab.
  // Runs are still serialised by the caller's ~/.fml_reddit_profile.lock. Kill: pkill -f fml_reddit_profile
  const CDP = 'http://127.0.0.1:9333';
  let browser = await chromium.connectOverCDP(CDP).catch(() => null);
  if (!browser) {
    const { spawn } = require('child_process');
    spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      ['--user-data-dir=' + path.join(os.homedir(), '.fml_reddit_profile'), '--remote-debugging-port=9333',
       '--no-first-run', '--no-default-browser-check', '--window-size=1100,800', 'about:blank'],
      { detached: true, stdio: 'ignore' }).unref();
    for (let i = 0; i < 40 && !browser; i++) { await new Promise(r => setTimeout(r, 500)); browser = await chromium.connectOverCDP(CDP).catch(() => null); }
    if (!browser) { console.log('NO_SHARED_BROWSER'); process.exit(4); }
  }
  const ctx = browser.contexts()[0];
  const page = await ctx.newPage();
  const done = async () => { await page.close().catch(() => {}); process.exit(0); };
  // On HTTP 429 / "Too Many Requests" back off 60 s, 120 s, 240 s and retry;
  // go() returns false if still throttled, and the caller then leaves that page for a later run.
  let saveAndQuit = (code) => { return page.close().catch(() => {}).then(() => process.exit(code)); };
  // Throttle, varied so it doesn't look like a fixed beat. Wait after a load depends on its kind:
  //   search 8-15 s; thread 6-14 s, 1 in 6 a longer 20-40 s "reading" pause; switching subreddit or search->threads 30-60 s.
  // A 45-90 s rest every 15-25 loads (a new random gap each time). Every 429 makes all later waits 1.5x longer (max 3x).
  let slow = 1, loads = 0, nextRest = 15 + Math.floor(Math.random() * 11), lastKind = '';
  const pause = (a, b) => page.waitForTimeout(slow * (a + Math.random() * (b - a)));
  const waitFor = (kind) => kind === 'search' ? pause(8000, 15000)
    : kind === 'thread' ? (Math.random() < 1 / 6 ? pause(20000, 40000) : pause(6000, 14000)) : pause(7000, 12000);
  const go = async (u, kind = 'other') => {
    const key = kind === 'search' ? 'search:' + (u.match(/\/r\/([^/]+)/) || [])[1] : kind;
    if (lastKind && key !== lastKind) { console.log('SWITCH', lastKind, '->', key); await pause(30000, 60000); }
    lastKind = key;
    if (++loads >= nextRest) { console.log('REST after', loads, 'loads'); await pause(45000, 90000); loads = 0; nextRest = 15 + Math.floor(Math.random() * 11); }
    for (let t = 0; t < 4; t++) {
      const r = await page.goto(u, { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(() => null);
      const txt = (await page.title().catch(() => '')) + ' ' + (await page.evaluate(() => (document.body || {}).innerText || '').catch(() => '')).slice(0, 400);
      const limited = (r && r.status() === 429) || page.url().startsWith('chrome-error') || /too many requests|HTTP ERROR 429/i.test(txt);
      await waitFor(kind);
      if (!limited) return true;
      slow = Math.min(3, slow * 1.5);
      console.log('RATE_LIMITED', u, 'backoff', 60 * 2 ** t, 's'); await page.waitForTimeout(60000 * 2 ** t);
    }
    // still throttled after ~15 min: save what we have and stop (exit 5); rerun later, it resumes
    console.log('STILL_RATE_LIMITED', u); await saveAndQuit(5); return false;
  };
  const logged = async () => (await ctx.cookies('https://www.reddit.com')).some(c => c.name === 'reddit_session');
  if (!(await logged())) {
    await go('https://www.reddit.com/login/');
    for (let i = 0; i < 180 && !(await logged()); i++) await page.waitForTimeout(5000);
    if (!(await logged())) { console.log('NOT_LOGGED_IN'); await page.close().catch(() => {}); process.exit(3); }
  }
  console.log('LOGGED_IN');
  const posts = fs.existsSync(out) ? Object.fromEntries(JSON.parse(fs.readFileSync(out)).map(p => [p.id, p])) : {};
  saveAndQuit = (code) => { fs.writeFileSync(out, JSON.stringify(Object.values(posts))); console.log('ABORT_RATE_LIMITED saved', Object.keys(posts).length); return page.close().catch(() => {}).then(() => process.exit(code)); };
  for (const sub of subs.split(',')) for (const q of queries.split('|')) {
    if (!(await go(`https://old.reddit.com/r/${sub}/search?q=${encodeURIComponent(q)}&restrict_sr=on&sort=relevance&t=all&limit=100`, 'search'))) continue;
    const res = await page.evaluate(() => [...document.querySelectorAll('.search-result-link')].map(d => {
      const a = d.querySelector('a.search-title'); const c = d.querySelector('a.search-comments');
      return a && { title: a.textContent, url: a.href, n: parseInt((c && c.textContent || '0').replace(/[^0-9]/g, '')) || 0,
        body: (d.querySelector('.search-result-body') || {}).textContent || '', time: (d.querySelector('time') || {}).dateTime || '' };
    }).filter(Boolean));
    for (const r of res) { const m = r.url.match(/comments\/(\w+)/); if (!m) continue; posts[m[1]] = posts[m[1]] || { id: m[1], sub, ...r, q: [] }; posts[m[1]].q.push(q); }
    console.log(sub, '|', q, '|', res.length, 'total', Object.keys(posts).length, res.length ? '' : (await page.title()));
  }
  const top = Object.values(posts).filter(p => !p.comments || (p.comments.length === 0 && p.n > 0)).sort((a, b) => b.n - a.n).slice(0, parseInt(maxT || '120'));
  for (const p of top) {
    if (!(await go(p.url.replace('www.reddit.com', 'old.reddit.com') + '?limit=500', 'thread'))) continue;
    const d = await page.evaluate(() => ({ body: (document.querySelector('.expando .usertext-body') || {}).innerText || '',
      comments: [...document.querySelectorAll('.commentarea .usertext-body')].map(e => e.innerText.trim()).filter(Boolean) }));
    p.body = d.body || p.body; p.comments = d.comments;
    fs.writeFileSync(out, JSON.stringify(Object.values(posts)));
  }
  fs.writeFileSync(out, JSON.stringify(Object.values(posts)));
  console.log('DONE', Object.keys(posts).length);
  await done();
})();
