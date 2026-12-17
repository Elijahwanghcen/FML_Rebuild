"""coord_overrides.json for UMN: geo.geocode() (NAD) drops the quadrant, so "800 University Ave SE" can land on 800 University Ave NE. Every merged
Minneapolis row gets the footprint under the city's licence point, else under the Google pin. Run after run_merge, before select_roster."""
import json, sys, re
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
import geo
from common import campus, haversine_m
from run_merge import key, LIC
import gen_resolutions as G
cfg = campus("minnesota"); out = {}; src = {"licence": 0, "google": 0, "footprint": 0}
for b in json.load(open(D / "roster_merged.json")):
    pt = LIC.get(key(b.get("address"))); 
    if pt: src["licence"] += 1
    elif b.get("place_id") or "rcp" in b["source_families"]: pt = (b["pin_lat"], b["pin_lng"]); src["google"] += 1
    else: continue
    fp = geo.footprint(cfg, *pt)
    if fp and haversine_m(*pt, fp["lat"], fp["lng"]) < 120: pt = (fp["lat"], fp["lng"]); src["footprint"] += 1
    out[b["canonical_name"]] = {"lat": round(pt[0], 6), "lng": round(pt[1], 6)}
(D / "coord_overrides.json").write_text(json.dumps(out, indent=0)); print(src)
