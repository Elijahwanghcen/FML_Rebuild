"""enrich_site with (1) one page cache for the whole campus (40 buildings share one manager site) and (2) a render timeout
counted as a failed page, not a crashed run (12-15: load 350 on the shared machine made render.js pass 120 s)."""
import sys, json, subprocess, urllib.error
sys.path.insert(0, '../../aggregator')
import enrich_site as E
from common import http_get
real = E.fetch_html; SH = None; T = []; NEG = set()
def fh(u, cdir, render="auto"):
    if "${" in u or "%7B" in u: return None      # unrendered script template taken as a link (riverton.org/${t6(e)})
    if (u, render) in NEG: return None           # a path that 404s is probed once per campus, not once per building
    if render == "auto":                        # a plain 404/410 is final: no browser render of it (shared machine)
        try: http_get(u, 'cache/site/_shared', timeout=25)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): NEG.add((u, render)); return None
        except Exception: pass
    try: h = real(u, 'cache/site/_shared', render=render)
    except subprocess.TimeoutExpired: T.append(u); h = None
    if not h: NEG.add((u, render))
    return h
E.fetch_html = fh
_T = E.ThreadPoolExecutor; E.ThreadPoolExecutor = lambda n: _T(3)     # at most 3 renders at once (shared Chrome)
_l = E.links; E.links = lambda *a, **k: [x for x in _l(*a, **k) if '${' not in x[0] and '%7B' not in x[0]]
if __name__ == "__main__":
    only = sys.argv[1].split('|') if len(sys.argv) > 1 else None
    E.main('minnesota', 'roster_enrich.json', only)
    print('render timeouts', len(T), T[:20])
