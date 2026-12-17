import json, sys; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); import listing_adapters as LA, listing_adapters_extra
def t(p):
    r, s = LA._run({"backend": p["backend"], "url": p["url"], "params": p["params"]}); pr = [x for x in r if x.get("base_rent") or x.get("total_price_with_mandatory_fees")]
    print(p["objectID"][:26], p["backend"], len(r), len(pr), [(x["unit_or_floorplan_label"][:24], x["beds"], x["baths"], x["base_rent"] or x.get("total_price_with_mandatory_fees")) for x in (pr or r)[:3]], "" if s == "ok" else str(s)[:80], flush=True)
P = [p for p in json.load(open(D / "complex_pins.json")) if len(sys.argv) < 2 or p["objectID"] in sys.argv[1:]]
with ThreadPoolExecutor(3) as ex: list(ex.map(t, P))
print("DONE")
