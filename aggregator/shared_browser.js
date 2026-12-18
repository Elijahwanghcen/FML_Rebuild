// One long-lived scrape browser instead of a fresh Chromium per page (Elijah, 2026-12-14).
// Every chromium.launch() / launchPersistentContext() in a node process that loads this file attaches to ONE plain
// Google Chrome (not automation-launched) on 127.0.0.1:9335 with the profile ~/.fml_scrape_profile. Each script works in
// its own tabs and closes only those; the window, its cookies and any Cloudflare clearance stay between pages, sites,
// runs and campuses. If the shared Chrome can't be reached or started, the original launch runs (old behaviour).
// Loaded for every node child of the Python pipeline through NODE_OPTIONS (common.py) and required by the
// Rebuild-owned scripts (render.js, fingerprint.js, dom_rentcafe_cards.js); the byte copy dom_extract.js is covered by
// NODE_OPTIONS. Off: FML_SHARED_BROWSER=0. Port/profile: FML_SHARED_PORT, FML_SHARED_PROFILE.
// Kill the window: pkill -f fml_scrape_profile (it restarts on the next launch).
// The Reddit window (reddit_fetch.js, port 9333, ~/.fml_reddit_profile) is separate and not touched by this.
require('./orphan_worker');   // a leftover service worker must not break every attach
const os = require('os'), path = require('path');
const SHARED = process.env.FML_SHARED_BROWSER !== '0';
const PORT = process.env.FML_SHARED_PORT || '9335';
const PROFILE = process.env.FML_SHARED_PROFILE || path.join(os.homedir(), '.fml_scrape_profile');
// A normal Chrome, not Playwright's automated headless build. SiteGround's proof-of-work finishes here and
// falls through to /.well-known/captcha/ under --enable-automation. Mac path first, then the Linux box.
const CHROME_CANDIDATES = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/google-chrome',
];
function chromeBin() {
  const fs = require('fs');
  return CHROME_CANDIDATES.find((p) => fs.existsSync(p)) || '';
}

function install(pw) {
  const bt = pw && pw.chromium;
  if (!SHARED || !bt || bt.__fmlShared) return pw;
  bt.__fmlShared = true;
  const origLaunch = bt.launch.bind(bt), origPersistent = bt.launchPersistentContext.bind(bt);

  async function connect() {
    const cdp = 'http://127.0.0.1:' + PORT;
    let b = await bt.connectOverCDP(cdp, { timeout: 70000 }).catch(() => null);
    const fs = require('fs');
    const bin = chromeBin();
    if (!b && bin) {
      // Several workers race here on a cold start: only the one that takes the spawn lock starts Chrome, the rest wait
      // and attach. A lock older than 60 s is stale (its owner died) and is taken over.
      const lock = PROFILE + '.spawnlock';
      try { if (Date.now() - fs.statSync(lock).mtimeMs > 60000) fs.rmdirSync(lock); } catch (e) { /* no lock */ }
      let mine = false;
      try { fs.mkdirSync(lock); mine = true; } catch (e) { /* another worker is starting it */ }
      const args = ['--user-data-dir=' + PROFILE, '--remote-debugging-port=' + PORT,
        '--no-first-run', '--no-default-browser-check', '--window-size=1440,900', 'about:blank'];
      if (process.platform !== 'darwin') args.unshift('--no-sandbox', '--disable-dev-shm-usage');
      if (mine) require('child_process').spawn(bin, args, { detached: true, stdio: 'ignore' }).unref();
      for (let i = 0; i < 60 && !b; i++) {
        await new Promise(r => setTimeout(r, 500));
        b = await bt.connectOverCDP(cdp, { timeout: 70000 }).catch(() => null);
      }
      if (mine) try { fs.rmdirSync(lock); } catch (e) { /* gone */ }
    }
    return b;
  }

  // The shared default context, seen through a wrapper: newPage() records the tab, close() closes only those tabs
  // and then disconnects (a CDP-connected Browser.close() leaves the Chrome process running).
  function wrapCtx(b, opts, pages) {
    const ctx = b.contexts()[0];
    const vp = opts && opts.viewport;
    return new Proxy(ctx, {
      get(t, k) {
        if (k === 'newPage') return async () => {
          const p = await t.newPage(); pages.push(p);
          if (vp) await p.setViewportSize(vp).catch(() => {});
          return p;
        };
        if (k === 'close') return async () => {
          for (const p of pages.splice(0)) await p.close().catch(() => {});
          await b.close().catch(() => {});
        };
        if (k === 'pages') return () => pages.filter(p => !p.isClosed());
        const v = t[k];
        return typeof v === 'function' ? v.bind(t) : v;
      },
    });
  }

  function wrapBrowser(b) {
    const pages = [];
    return new Proxy(b, {
      get(t, k) {
        if (k === 'newContext') return async (opts) => wrapCtx(t, opts, pages);
        if (k === 'newPage') return async (opts) => wrapCtx(t, opts, pages).newPage();
        if (k === 'contexts') return () => [wrapCtx(t, {}, pages)];
        if (k === 'close') return async () => {
          for (const p of pages.splice(0)) await p.close().catch(() => {});
          await t.close().catch(() => {});
        };
        const v = t[k];
        return typeof v === 'function' ? v.bind(t) : v;
      },
    });
  }

  bt.launch = async (opts) => {
    const b = await connect();
    return b ? wrapBrowser(b) : origLaunch(opts);
  };
  bt.launchPersistentContext = async (dir, opts) => {
    const b = await connect();
    return b ? wrapCtx(b, opts, []) : origPersistent(dir, opts);
  };
  return pw;
}

// Patch 'playwright' however it gets loaded (plain require, NODE_PATH, or --require ua_preload.js on top).
const Module = require('module');
if (!Module.__fmlSharedHook) {
  Module.__fmlSharedHook = true;
  const load = Module._load;
  Module._load = function (request, ...rest) {
    const mod = load.call(this, request, ...rest);
    return request === 'playwright' ? install(mod) : mod;
  };
}
module.exports = { install };
