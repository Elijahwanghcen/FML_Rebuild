"""enrich_site in two groups: complexes with every path probe; single pages of local managers once, no guessed sub-paths. Run through guard.py."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path[:0] = [str(D.parents[1] / "aggregator"), str(D)]
import enrich_site as E
from common import campus
cfg = campus("michigan_state"); R = json.load(open(D / next((a for a in sys.argv[1:] if a.endswith(".json")), "roster_enrich.json")))
LOCAL = ("cronmgt.com", "ccmleasing.com", "hrirentals.com", "hudginsrealty.com", "mth.appfolio.com", "mthmgt.com", "primehousinggroup.com", "spartan.coop", "cuddebackrealestate.com", "victoryeastlansing.com", "thegillespiecompany.com", "morleighinc.com", "bgcommunities.com", "redoakmanagement.com")
B = [b for b in R if b.get("website") and any(h in b["website"] for h in LOCAL)]; A = [b for b in R if b.get("website") and b not in B]
def one(b):
    s = E.slugify(b["canonical_name"]); f = D / "raw" / s / "meta.json"
    if f.exists() and json.load(open(f)).get("status") == "ok": return
    try: m = E.crawl(cfg, b); print(m["slug"], m["status"], sorted(m["pages"]), m["platforms"], flush=True)
    except Exception as e: print("ERR", b["canonical_name"], str(e)[:150], flush=True)
def small(b):
    s = E.slugify(b["canonical_name"]); rd = D / "raw" / s; rd.mkdir(parents=True, exist_ok=True)
    if (rd / "meta.json").exists() and json.load(open(rd / "meta.json"))["status"] == "ok": return
    try: h = PG.get(b["website"]) or get("pg_" + s, b["website"])
    except Exception as e: h = ""; print("ERR", s, str(e)[:100], flush=True)
    if isinstance(h, tuple): h = h[0]
    PG[b["website"]] = h
    ok = len(E.to_text(h, b["website"])) > 300 if h else False
    if ok: (rd / "home.html").write_text(h)
    (rd / "meta.json").write_text(json.dumps({"slug": s, "seed": b["website"], "pages": {"home": b["website"]} if ok else {}, "platforms": sorted(set(E.fingerprint(h))) if ok else [], "status": "ok" if ok else "blocked_or_empty"}, indent=1)); print(s, "ok" if ok else "blocked_or_empty", flush=True)
from get import get
PG = {}
print(len(A), len(B), flush=True)
if "B" not in sys.argv:
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, A))
for b in B: small(b)
print("DONE", flush=True)
