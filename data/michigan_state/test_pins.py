"""Run every manager pin once (live) and print rows / priced rows; details to manager_pins_test.json."""
import json, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import guard; guard.install()
import listing_adapters as LA, listing_adapters_extra as X
out = {}
for p in json.load(open(D / "manager_pins.json")):
    try: rows = X.HX.EXTRACTORS[p["backend"]](p["url"], LA._abs_params(p["params"])) or []
    except Exception as e: rows = []; print("ERR", p["property_name"], str(e)[:120])
    pr = [r for r in rows if r["base_rent"] not in ("", None)]
    out[p["property_name"]] = [[r["unit_or_floorplan_label"], r["beds"], r["baths"], r["sqft"], r["base_rent"], r["availability"]] for r in rows]
    print(p["backend"][:8], p["property_name"], len(rows), len(pr), sorted({str(r["base_rent"]) for r in pr})[:6], flush=True)
json.dump(out, open(D / "manager_pins_test.json", "w"), indent=0)
