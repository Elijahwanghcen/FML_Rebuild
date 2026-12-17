"""enrich_site with (1) one page cache for the whole campus (40 buildings share one manager site) and (2) a render timeout
counted as a failed page, not a crashed run (12-15: load 350 on the shared machine made render.js pass 120 s)."""
import os, sys, json, subprocess, urllib.error
sys.path.insert(0, '../../aggregator')
import enrich_site as E
from common import http_get
CD = os.environ.get('SITE_CACHE', 'cache/site/_shared'); real = E.fetch_html; SH = None; T = []; NEG = set(); RST = {}
# 12-15: guessed addresses made other campuses' sites refuse us: three guesses on a building's own domain, none on a manager's site
E.FP_PATHS = ["floor-plans/", "floorplans/", "availability/"]
def fh(u, cdir, render="auto"):
    if "${" in u or "%7B" in u: return None      # unrendered script template taken as a link (riverton.org/${t6(e)})
    h0 = u.split("/")[2] if u.count("/") > 1 else ""
    if RST.get(h0, 0) >= 2: return None          # host cut the connection twice: leave it alone for this run (no browser route round it)
    if (u, render) in NEG: return None           # a path that 404s is probed once per campus, not once per building
    if render == "auto":                        # a plain 404/410 is final: no browser render of it (shared machine)
        try: http_get(u, CD, timeout=25)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): NEG.add((u, render)); return None
        except Exception as e:
            if "reset" in str(e).lower(): RST[h0] = RST.get(h0, 0) + 1; NEG.add((u, render)); return None
    try: h = real(u, CD, render=render)
    except subprocess.TimeoutExpired: T.append(u); h = None
    if not h: NEG.add((u, render))
    return h
import threading, time
from urllib.parse import urlparse
_lk = threading.Lock(); _next = {}
_fh = fh
def fh(u, cdir, render="auto"):      # one request per 2.5 s per host: Duda hosts reset the connection after a burst
    h = urlparse(u).netloc
    with _lk: t = max(time.time(), _next.get(h, 0)); _next[h] = t + 2.5
    time.sleep(max(0, t - time.time())); return _fh(u, cdir, render)
E.fetch_html = fh
_T = E.ThreadPoolExecutor; E.ThreadPoolExecutor = lambda n: _T(3)     # at most 3 renders at once (shared Chrome)
_l = E.links; E.links = lambda *a, **k: [x for x in _l(*a, **k) if '${' not in x[0] and '%7B' not in x[0]]
from collections import Counter
MG = Counter(urlparse(b.get("website") or "").netloc for b in json.load(open("roster_enrich.json")))
_uj = E.urljoin
def uj(a, t): return "http://x/${skip}" if t in E.FP_PATHS + ["amenities/"] and MG[urlparse(a).netloc] > 1 else _uj(a, t)
E.urljoin = uj
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ''; only = json.load(open(a[1:])) if a[:1] == '@' else a.split('|') if a else None
    E.main('washington', 'roster_enrich.json', only)
    print('reset hosts', RST); print('render timeouts', len(T), T[:20])
