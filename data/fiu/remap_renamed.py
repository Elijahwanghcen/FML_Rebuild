"""After a rename round in condo_names.json: move pins, rent rows and price files to the new objectIDs.  python3 remap_renamed.py <old name -> new name json>"""
import json, sys, hashlib
sys.path.insert(0, "/Users/elijahwangchen/FML_rebuild/aggregator")
from enrich_site import slugify
M = json.load(open(sys.argv[1])); I = {slugify(a): (slugify(b), b) for a, b in M.items()}
def walk(x):
    n = 0
    if isinstance(x, dict):
        for k in ("property_objectID", "objectID"):
            v = x.get(k)
            if isinstance(v, str):
                base, sep, rest = v.partition("__")
                if base in I:
                    x[k] = I[base][0] + sep + rest; n += 1
                    if "property_name" in x: x["property_name"] = I[base][1]
        for v in x.values(): n += walk(v)
    elif isinstance(x, list):
        for v in x: n += walk(v)
    return n
for f in ("listing_config.json", "out/units_2026-12-16.json", "out/advertised_prices_2026-12-16.json", "out/advertised_prices_2026-12-16.unit_ids.json"):
    d = json.load(open(f)); n = walk(d)
    if f == "listing_config.json":
        for p in d["properties"]:
            if p["backend"] in ("florida_lux_rentals", "realvista_rentals"):
                p["params"]["community"] = p["property_name"]; p["source_id"] = "src_" + hashlib.sha1(json.dumps([p["backend"], p["property_name"]], sort_keys=True).encode()).hexdigest()[:8]
        ids = [p["objectID"] for p in d["properties"]]; assert len(ids) == len(set(ids)), "duplicate pin ids"
    json.dump(d, open(f, "w"), indent=1); print(f, n)

# site and price status come from raw/<slug>/, photos from out/photos.json keyed by slug
import os
p = json.load(open("out/photos.json")); q = {I[k][0] if k in I else k: v for k, v in p.items()}; assert len(p) == len(q)
json.dump(q, open("out/photos.json", "w"), indent=1); mv = 0
for a, (b, _) in I.items():
    if os.path.isdir("raw/" + a) and not os.path.exists("raw/" + b): os.rename("raw/" + a, "raw/" + b); mv += 1
print("photos keys", sum(k in I for k in p), "raw folders moved", mv)
