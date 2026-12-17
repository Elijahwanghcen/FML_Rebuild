"""Run any aggregator script so that a bot check ends that site for good: python3 guard.py <script.py> [args].
Elijah's rule (brief 2, 2026-12-15): stop at any CAPTCHA / "just a moment" page; no waiting, no retry, no second route.
 - any HTTP answer that is a challenge page puts its domain in blocked_hosts.json; every later request or browser load to it is refused here;
 - render.js (does not test for a check) is replaced by render_clean.js (one plain load, stops at a refusal);
 - dom_*.js / fingerprint.js run only on hosts that answered a plain request or one clean load without a check."""
import fcntl, io, json, os, re, runpy, subprocess, sys, threading, time, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse
HERE = Path(__file__).resolve().parent; AG = HERE.parents[1] / "aggregator"; BF = HERE / "blocked_hosts.json"; OF = HERE / "cache" / "ok_hosts.json"
sys.path.insert(0, str(AG))
os.environ.update(FML_STOP_AT_CHALLENGE="1", FML_ALLOW_HEADED="0")
RX = re.compile(r"<title>\s*(just a moment|attention required|access denied|pardon our interruption|security check|robot)|cf_chl_opt|captcha-delivery|_Incapsula_Resource|px-captcha|performing security verification|verify(ing)? you are (a )?human", re.I)
SHARED = re.compile(r"(appfolio|prospectportal|residentportal|securecafe|rentcafe|entrata|managebuilding|myresman|rentmanager|wixsite|webflow|squarespace|weebly|sites\.google|amazonaws|cloudfront|rentvine|buildium|propertyware|mriprospectconnect|knockrentals|sightmap|realpage|loftliving)\.", re.I)
L = threading.RLock(); _open = urllib.request.urlopen; _run = subprocess.run
def dom(u):
    h = (urlparse(u if "//" in u else "//" + u).hostname or "").lower()
    return h if SHARED.search(h) else ".".join(h.split(".")[-2:])
def load(f): return json.loads(f.read_text()) if f.exists() else {}
def note(f, u, why):
    with L, open(HERE / "cache" / ".guard.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); d = load(f)
        if dom(u) not in d: d[dom(u)] = {"url": u, "why": why, "at": time.strftime("%F %H:%M")}; f.write_text(json.dumps(d, indent=1))
    if f is BF: print("BLOCKED", dom(u), why, flush=True)
def err(r): e = r.stderr or b""; return (e if isinstance(e, str) else e.decode("utf-8", "replace")).strip()[:160]
def missing(r): return bool(re.search(r"refusal or bot check (404|410) ", err(r)))   # a guessed path that does not exist is not a refusal; 403/429/5xx/challenge (or an unknown status) is
PLATFORM = re.compile(r'(^|\.)(securecafe|rentcafe)\.com$')   # the whole platform answers with a bot check (seen 2026-12-15 on a DTN portal): no subdomain is tried
GONE = set()   # plain HTTP said 404/410: no browser load for a page that does not exist
def blocked(u):
    h = (urlparse(u if '//' in u else '//' + u).hostname or '').lower()
    return bool(PLATFORM.search(h)) or dom(u) in load(BF)
def urlopen(req, *a, **k):
    u = req if isinstance(req, str) else req.full_url
    if blocked(u): raise urllib.error.URLError("bot check seen earlier, site left alone: " + dom(u))
    try: r = _open(req, *a, **k)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410): GONE.add(u)
        b = e.read(200000); t = b.decode("utf-8", "replace")
        if e.headers.get("cf-mitigated") or RX.search(t): note(BF, u, f"HTTP {e.code} bot check")
        raise urllib.error.HTTPError(u, e.code, e.reason, e.headers, io.BytesIO(b))
    return r
def run(cmd, *a, **k):
    urls = [c for c in cmd if isinstance(c, str) and re.match(r"https?://", c)] if isinstance(cmd, (list, tuple)) else []
    fail = lambda m: subprocess.CompletedProcess(cmd, 7, "" if k.get("text") else b"", m if k.get("text") else m.encode())
    if not urls: return _run(cmd, *a, **k)
    u = urls[0]
    if blocked(u): return fail("blocked: bot check seen earlier")
    if cmd[0] == "node" and u in GONE: return fail("no such page (404 over plain HTTP)")
    if cmd[0] == "node" and dom(u) == "andreahillsapartments.com": return fail("no browser load: this site leaves a service worker behind that breaks the shared Chrome for everyone")
    js = os.path.basename(str(cmd[1])) if cmd[0] == "node" and len(cmd) > 1 else ""
    if js == "render.js": cmd = ["node", str(AG / "render_clean.js")] + list(cmd[2:4]); k.setdefault("capture_output", not (k.get("stdout") or k.get("stderr")))
    elif js and dom(u) not in load(OF):
        p = HERE / "cache" / f"probe_{abs(hash(dom(u)))}.html"; r = _run(["node", str(AG / "render_clean.js"), u, str(p)], capture_output=True, timeout=120)
        if r.returncode == 7:
            if not missing(r): note(BF, u, "browser load refused or bot check " + err(r))
            return fail("refused or no such page")
        if r.returncode == 0: note(OF, u, "clean load")
    r = _run(cmd, *a, **k)
    if js == "render.js" and r.returncode == 7 and not missing(r): note(BF, u, "browser load refused or bot check " + err(r))
    if js == "render.js" and r.returncode == 0: note(OF, u, "clean load")
    if cmd[0] == "curl" and isinstance(r.stdout, (str, bytes)):
        t = r.stdout if isinstance(r.stdout, str) else r.stdout[:200000].decode("utf-8", "replace")
        if RX.search(t[:200000]): note(BF, u, "curl: bot check"); return fail("bot check")
    return r
def install():
    urllib.request.urlopen = urlopen; subprocess.run = run
    import common; o = common.http_get
    def http_get(url, *a, **k):
        h = o(url, *a, **k)
        if isinstance(h, str) and RX.search(h[:200000]): note(BF, url, "bot check in page"); raise urllib.error.URLError("bot check")
        return h
    common.http_get = http_get
if __name__ == "__main__":
    install(); s = sys.argv[1]; p = AG / s if (AG / s).exists() else Path(s); sys.argv = [str(p)] + sys.argv[2:]; sys.path.insert(0, str(p.resolve().parent)); sys.path.insert(0, str(AG))
    runpy.run_path(str(p), run_name="__main__")
