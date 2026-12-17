"""coord_overrides.json: registration / county / Google point of the street address, snapped to the footprint it sits in (40 m)."""
import json
from base import D, hav
from common import campus
import geo
cfg = campus("washington"); out, n = {}, 0
for b in json.load(open(D / "roster_merged.json")):
    pt = (b["pin_lat"], b["pin_lng"]); fp = geo.footprint(cfg, *pt)
    if fp and hav(*pt, fp["lat"], fp["lng"]) < 45: pt = (fp["lat"], fp["lng"]); n += 1
    out[b["canonical_name"]] = {"lat": round(pt[0], 6), "lng": round(pt[1], 6), "fp": bool(fp)}
json.dump(out, open(D / "coord_overrides.json", "w"), indent=0); print("coords", len(out), "on footprint", n)
