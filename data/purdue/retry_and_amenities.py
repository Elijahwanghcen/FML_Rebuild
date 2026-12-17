"""1) re-crawl complexes whose pages failed in the 02:20-02:55 network drop / clogged Chrome (3 at a time); 2) amenities:
LLM + list read for complexes, list/phrase read only (no LLM) for small manager buildings, whose pages print plain amenity lists."""
import json, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path[:0] = [str(D.parents[1] / "aggregator"), str(D)]
import enrich_site as E, enrich_amenities as AM
from common import campus
from webtext import to_text
cfg = campus("purdue"); R = json.load(open(D / "roster_enrich.json")); by = {E.slugify(b["canonical_name"]): b for b in R}
pins = {p["objectID"] for p in json.load(open(D / "manager_pins.json"))}
for s in ["the-press", "john-purdue-block", "barrington-west-apartments", "yugo-west-lafayette-river-market", "montage-west-lafayette"]:
    if (D / "raw" / s / "retried").exists(): continue
    shutil.rmtree(D / "raw" / s, ignore_errors=True); shutil.rmtree(D / "cache/site" / s, ignore_errors=True)
todo = [s for s in by if not (D / "raw" / s / "meta.json").exists()]
def one(s):
    try: m = E.crawl(cfg, by[s]); (D / "raw" / s / "retried").touch(); print("site", s, m["status"], len(m["pages"]), flush=True)
    except Exception as e: print("ERR", s, str(e)[:120], flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(one, todo))
# phrases the local managers use -> taxonomy term (checked against assets/taxonomy.json at start)
PH = json.load(open(D / "amenity_phrases.json")); miss = set(PH) - set(AM.TERMS); assert not miss, miss
def small(s):
    rd = D / "raw" / s; o = rd / "amenities.json"; meta = json.loads((rd / "meta.json").read_text())
    if o.exists() or meta["status"] != "ok": return None
    f = {}
    for k, u in meta["pages"].items():
        h = (rd / f"{k}.html").read_text(errors="replace"); t = to_text(h, u, keep_links=False, limit=60000)
        items = AM.list_items(h) + [x.strip() for m in re.findall(r"(?:Amenities|Appliances|Utilities Included):\s*(.{3,400}?)(?=\s+(?:Amenities|Appliances|Utilities|Pet Policy|Rental Terms|View Details|Apply)\b|\n|$)", t) for x in m.split(",")]
        for it in items:
            for term in AM.ALIAS.get(AM.norm_string(it), []):
                if term in AM.TERMS and term not in f: f[term] = {"status": AM.qualifier(it), "evidence": it[:140], "evidence_type": "stated", "source_url": u, "method": "alias_map"}
        for term, rx in PH.items():
            m = term not in f and re.search(r"(?<!no )(?<!not )\b(?:" + rx + ")", t, re.I)
            if m: f[term] = {"status": "present", "evidence": " ".join(t[max(0, m.start() - 30):m.end() + 40].split())[:140], "evidence_type": "stated", "source_url": u, "method": "phrase"}
    o.write_text(json.dumps({"slug": s, "amenities": f, "features": {L: sorted(x for x in f if AM.LAYER.get(x) == L) for L in ("apartment", "community", "premium")}, "n": len(f), "pages_read": list(meta["pages"])}, indent=1)); return len(f)
n = [x for x in map(small, [s for s in by if s in pins]) if x is not None]; print("small:", len(n), "median", sorted(n)[len(n) // 2] if n else 0, flush=True)
big = [s for s in by if s not in pins and json.loads((D / "raw" / s / "meta.json").read_text())["status"] == "ok"]
def llm(s): r = AM.extract(cfg, s); print("amen", s, r["n"], "LLM_FAILED" if r.get("llm_failed") else "", flush=True)
with ThreadPoolExecutor(2) as ex: list(ex.map(llm, big))
print("DONE")
