"""Blank Google ratings that are not this building (read name by name 2026-12-15; addresses from the cached Places records). Old value kept as rejected_match. Re-run after places_enrich.py."""
import json
from pathlib import Path
P = Path(__file__).resolve().parent / "private/places_enrich.json"; d = json.loads(P.read_text())
REJ = {"924-17th-ave-se": "Happy Rentals = the manager", "9th-street-lofts": "Ninth Street Soccer = a business", "yale-townhomes": "Yale Place, 48 27th Ave SE = a neighbour of the same manager (has its own row)",
 "elmwood-apartments-823-15th-ave": "Elmwood Apartments, 1420 Rollins Ave SE = the manager's office listing", "elmwood-apartments-837-15th-ave": "same manager office listing", "elmwood-apartments-rollins": "same manager office listing (real_estate_agency at 1420 Rollins)",
 "dinnaken-house": "Dinnaken Housing / UMFREA = the owner's office for four houses", "accolade-minneapolis": "University Flats, 2600 University Ave SE = other name, not a confirmed rename", "river-terrace-apartments": "East River Terrace, 68 m away = not confirmed as the same buildings", "milton-square": "the shopping complex (business_center), not the apartments"}
n = 0
for k, why in REJ.items():
    v = d.get(k)
    if not v or v.get("google_rating") is None or (v.get("google_name") or "x").split()[0] not in why: continue
    v["rejected_match"] = {x: v.pop(x) for x in ("google_name", "google_rating", "google_rating_count", "place_id", "rating_match") if x in v}; v["rejected_match"]["why"] = why; v["google_rating"] = None; v["google_rating_count"] = None; n += 1
P.write_text(json.dumps(d, indent=1)); print("rejected now", n, "| rejected", sum(1 for v in d.values() if v.get("rejected_match")), "| rated", sum(1 for v in d.values() if v.get("google_rating") is not None))
