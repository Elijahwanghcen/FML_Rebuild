"""After the 16:10-16:25 shared-Chrome outage and the guard 404 bug: crawl again every building whose saved pages are missing, thin or were cut short. One pass, 2 workers."""
import guard; guard.install()
import json, glob, os, sys, shutil, time; from concurrent.futures import ThreadPoolExecutor; sys.path.insert(0, "../../aggregator")
import enrich_site as E; from webtext import to_text; from common import campus; from urllib.parse import urlparse
cfg = campus("michigan_state"); R = json.load(open("roster_enrich.json")); P = {p["property_name"] for p in json.load(open("manager_pins.json"))}
cleared = {h for h, v in json.load(open("cache/guard_404_review.json")).items() if v["cleared"]}; todo = []; import re as _re
done = set(_re.findall(r"'slug': '([^']+)'", open('cache/reread_part1.log').read()))
ln = lambda s: {os.path.basename(x)[:-5]: len(to_text(open(x, errors="ignore").read(), "x", keep_links=False)) for x in glob.glob(f"raw/{s}/*.html")}
SHARED = ("thegillespiecompany", "bgcommunities", "cuddebackrealestate", "mthmgt", "morleighinc", "redoakmanagement", "victoryeastlansing")
for b in R:
    w = b.get("website") or ""
    if not w or b["canonical_name"] in P or guard.blocked(w) or any(x in w for x in SHARED): continue
    s = E.slugify(b["canonical_name"])
    if s in done: continue
    f = f"raw/{s}/meta.json"; m = json.load(open(f)) if os.path.exists(f) else {}; L = ln(s)
    if m.get("status") != "ok" or guard.dom(w) in cleared or not any(k.startswith("floorplans") for k in L) or min(L.values(), default=0) < 400: todo.append((b, s, m.get("status"), L))
def one(x):
    b, s, st, L = x; old = f"cache/raw_before/{s}"; os.makedirs("cache/raw_before", exist_ok=True)
    if os.path.exists(f"raw/{s}") and not os.path.exists(old): shutil.move(f"raw/{s}", old)
    try: m = E.crawl(cfg, b)
    except Exception as e: print("ERR", s, str(e)[:120], flush=True); m = {"status": "ERR"}
    N = ln(s); new = sorted(set(N) - set(L)); lost = sorted(set(L) - set(N))
    if not N and L: shutil.rmtree(f"raw/{s}", ignore_errors=True); shutil.copytree(old, f"raw/{s}")
    r = dict(slug=s, before=st, after=m["status"], gained=new, lost=lost, grew=[k for k in N if k in L and N[k] > L[k] * 1.3]); print(r, flush=True); return r
print(len(todo), flush=True)
with ThreadPoolExecutor(2) as ex: res = list(ex.map(one, todo))
json.dump(res, open("cache/reread_report.json", "w"), indent=1)
print("DONE", len(res), "changed", sum(bool(r["gained"] or r["grew"] or r["before"] != r["after"]) for r in res))
