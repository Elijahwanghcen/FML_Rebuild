// render_cdp.js <url> <out.html>: same job and same limits as aggregator/render_clean.js (one load, cookie-free context in the
// shared scrape Chrome on 9335, no waiting on or passing a bot check, exit 7 = refusal), but over plain CDP. Playwright's
// connectOverCDP asserts whenever the shared Chrome holds a service_worker target (2026-12-15: another campus's site left one).
// Closes only its own tab and context.
const RX = /just a moment|attention required|access denied|pardon our interruption|robot check|verify(ing)? you are (a )?human|performing security verification|checking your browser|captcha-delivery|_Incapsula_Resource|px-captcha|cf_chl_opt|unusual traffic/i;
const [url, out] = process.argv.slice(2), PORT = process.env.FML_SHARED_PORT || '9335';
(async () => {
  const v = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json();
  const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise((a, b) => { ws.onopen = a; ws.onerror = b; });
  let id = 0, ctx, tid; const wait = new Map(), ev = [];
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait.has(d.id)) { const [a, b] = wait.get(d.id); wait.delete(d.id); d.error ? b(new Error(d.error.message)) : a(d.result); } else ev.push(d); };
  const send = (method, params = {}, sessionId) => new Promise((a, b) => { const i = ++id; wait.set(i, [a, b]); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });
  const zz = ms => new Promise(r => setTimeout(r, ms));
  const quit = async code => { try { if (tid) await send('Target.closeTarget', { targetId: tid }); if (ctx) await send('Target.disposeBrowserContext', { browserContextId: ctx }); } catch (e) { } process.exit(code); };
  setTimeout(() => { console.error('ERR watchdog 80 s', url); quit(3); setTimeout(() => process.exit(3), 2000); }, 80000).unref();
  try {
    ctx = (await send('Target.createBrowserContext')).browserContextId;
    tid = (await send('Target.createTarget', { url: 'about:blank', browserContextId: ctx, width: 1440, height: 900 })).targetId;
    const s = (await send('Target.attachToTarget', { targetId: tid, flatten: true })).sessionId;
    const X = e => send('Runtime.evaluate', { expression: e, returnByValue: true }, s).then(r => r.result.value);
    await send('Network.enable', {}, s); await send('Page.enable', {}, s); await send('Page.setLifecycleEventsEnabled', { enabled: true }, s).catch(() => { });
    const nav = await send('Page.navigate', { url }, s);
    if (nav.errorText) { console.error('ERR', nav.errorText, url); return quit(2); }
    for (let i = 0; i < 90; i++) { await zz(500); if (ev.some(e => e.method === 'Page.domContentEventFired')) break; }
    const doc = ev.filter(e => e.method === 'Network.responseReceived' && e.params.type === 'Document' && e.params.frameId === nav.frameId).pop();
    const st = doc ? doc.params.response.status : 0, hd = doc ? Object.keys(doc.params.response.headers).map(k => k.toLowerCase()) : [];
    let h = await X('document.documentElement.outerHTML');
    const bad = () => !st || st >= 400 || hd.includes('cf-mitigated') || RX.test(h || '');
    if (bad()) { console.error('STOPPED refusal or bot check', st, url); return quit(7); }
    await zz(3500);
    for (let i = 0; i < 4; i++) { await X('window.scrollBy(0,2500)'); await zz(500); }
    h = await X('document.documentElement.outerHTML');
    if (bad()) { console.error('STOPPED bot check after load', url); return quit(7); }
    require('fs').writeFileSync(out, h); return quit(0);
  } catch (e) { console.error('ERR', e.message.slice(0, 200)); return quit(2); }
})().catch(e => { console.error('ERR', String(e.message || e).slice(0, 200)); process.exit(2); });
