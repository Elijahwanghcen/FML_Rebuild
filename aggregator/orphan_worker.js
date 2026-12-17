// A service worker whose private tab has closed can stay in the shared Chrome with no browser context. Playwright then
// throws "Assertion error ... targetInfo" on every connectOverCDP, so every browser read fails (2026-12-15, from
// andreahillsapartments.com; closing or stopping the worker over CDP did not work). Playwright ignores targets of type
// "browser", so such a worker is handed to it as one. Only this node process is affected; the Chrome is not touched.
if (!JSON.__fmlOrphanWorker) {
  const parse = JSON.parse;
  JSON.parse = function (text, reviver) {
    const o = parse(text, reviver);
    if (o && o.method === 'Target.attachedToTarget') {
      const t = o.params && o.params.targetInfo;
      if (t && t.type === 'service_worker' && !t.browserContextId) t.type = 'browser';
    }
    return o;
  };
  Object.defineProperty(JSON, '__fmlOrphanWorker', { value: true });
}
