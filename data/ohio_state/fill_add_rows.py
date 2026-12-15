"""OSU-local: give ADD rows (resolutions.json) the fields build_json reads (lat/lng from NAD/footprint, dist, tier...).
Run after include_pinned."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
import geo
from common import campus, haversine_m
cfg = campus("ohio_state")
TYPES = json.load(open(cfg["dir"] / "type_overrides.json"))["types"] if (cfg["dir"] / "type_overrides.json").exists() else {}
from enrich_site import slugify
for fn in ("roster_final.json", "roster_enrich.json"):
    p = cfg["dir"] / fn
    rows = json.load(open(p))
    for b in rows:
        s = slugify(b["canonical_name"])
        if s in TYPES:
            b["building_type_before"] = b["building_type"]; b["building_type"] = TYPES[s]
        if "lat" in b:
            continue
        pin = (b["pin_lat"], b["pin_lng"])
        fp = geo.footprint(cfg, *pin)
        b["lat"], b["lng"] = (fp["lat"], fp["lng"]) if fp else pin
        b["coord_method"] = "osu_directory_marker+footprint_centroid" if fp else "osu_directory_marker"
        b["coord_review"] = False
        b["pin_vs_final_m"] = round(haversine_m(*pin, b["lat"], b["lng"]))
        if fp:
            fl = fp["floors"] or (max(1, round(fp["height"] / 3.2)) if fp.get("height") else None)
            b["footprint_m2"], b["floors_est"] = fp["area_m2"], fl
            b["units_est"] = round(fp["area_m2"] * (fl or 2) * 0.8 / 75) if fp["area_m2"] else None
        b["dist_campus_m"] = round(haversine_m(*cfg["center"], b["lat"], b["lng"]))
        b.setdefault("student_score", 3.0); b.setdefault("tier", "B"); b.setdefault("rank", 999)
        b.setdefault("reddit_threads", 0); b.setdefault("other_urls", [u for u in [b.get("website")] if u])
        b.setdefault("sources", ["campus_directory_osu_owner_list"]); b.setdefault("n_records", 1)
        print(fn, b["canonical_name"], b["lat"], b["lng"], b["dist_campus_m"], b["coord_method"])
    p.write_text(json.dumps(rows, indent=1))
