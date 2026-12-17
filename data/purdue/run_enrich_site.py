"""enrich_site in two passes: complexes first with every path probe, then single pages of local managers without guessed paths
(a manager page like weidaapartments.com/271-s-river-road-photos has no floor-plan sub-pages; probing 13 paths each took hours)."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path[:0] = [str(D.parents[1] / "aggregator"), str(D)]
import enrich_site as E
from common import campus
cfg = campus("purdue"); R = json.load(open(D / "roster_enrich.json"))
pins = {p["property_name"] for p in json.load(open(D / "manager_pins.json"))}
own = {"Odyssey Apartments", "Luna Flats", "The Pines", "Scholar Place", "4UP", "Park Place on Chauncey", "River Cross Apartments", "Winfield Farms", "Lahr Apartments"}
A = [b for b in R if b["canonical_name"] not in pins - own]; B = [b for b in R if b["canonical_name"] in pins - own]
def one(b):
    try: m = E.crawl(cfg, b); print(m["slug"], m["status"], sorted(m["pages"]), m["platforms"], flush=True)
    except Exception as e: print("ERR", b["canonical_name"], str(e)[:150], flush=True)
print(len(A), len(B))
if "B" not in sys.argv:
    with ThreadPoolExecutor(5) as ex: list(ex.map(one, A))
# single page of a local manager: one curl fetch, no sub-page probing
from mgr_pages import page
def small(b):
    s = E.slugify(b["canonical_name"]); rd = D / "raw" / s; rd.mkdir(parents=True, exist_ok=True)
    if (rd / "meta.json").exists(): return
    h = page("home", b["website"]); ok = len(E.to_text(h, b["website"])) > 300 if h else False
    if ok: (rd / "home.html").write_text(h)
    m = {"slug": s, "seed": b["website"], "pages": {"home": b["website"]} if ok else {}, "platforms": sorted(set(E.fingerprint(h))) if ok else [], "status": "ok" if ok else "blocked_or_empty"}
    (rd / "meta.json").write_text(json.dumps(m, indent=1)); print(s, m["status"], flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(small, B))
print("DONE")
