"""Live test of the auto-detected complex pins; prints rows to judge by eye."""
import guard; guard.install()
import sys, json; sys.path.insert(0, "../../aggregator")
import refresh_listings, listing_adapters as LA, listing_adapters_extra as X
from concurrent.futures import ThreadPoolExecutor
D = json.load(open("complex_pins.json")); want = sys.argv[1:]
def one(p):
    try: return p, X.HX.EXTRACTORS[p["backend"]](p["url"], LA._abs_params(dict(p["params"]))), None
    except Exception as e: return p, [], f"{type(e).__name__} {str(e)[:150]}"
out = {}
with ThreadPoolExecutor(3) as ex:
    for p, r, e in ex.map(one, [p for p in D if not want or p["property_name"] in want]):
        out[p["property_name"]] = r; print("##", p["property_name"], p["backend"], len(r), e or "", flush=True)
        for q in r[:9 if len(r) < 25 else 4]: print("   ", str(q.get("unit_or_floorplan_label"))[:45], "|", q.get("beds"), q.get("baths"), q.get("sqft"), "|", q.get("base_rent"), q.get("price_basis"), "|", str(q.get("availability"))[:45], "|", "img" if q.get("layout_image_url") else "-")
json.dump(out, open("cache/complex_rows.json", "w"), indent=1)
