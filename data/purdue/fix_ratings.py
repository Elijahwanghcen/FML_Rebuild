"""Run after places_enrich.py. Every rated building was compared by eye (google_name, cached place address, type, distance) with
the building's name and aliases, 2026-12-15. A rating stays only for the same building or a confirmed rename; the rest are blanked and
kept as rejected_match. Re-runnable: a rating that comes back under the same rejected name is blanked again."""
import json
from pathlib import Path
F = Path(__file__).parent / "private/places_enrich.json"
BAD = {  # id: (google name, rating, count, why)
 "north-by-northwest": ("Granite Student Living", 3.1, 825, "manager office"), "248-s-chauncey": ("Muinzer Close to Campus", 3.8, 163, "manager office"),
 "209-north-street": ("Evergreen Campus Rentals", 4.1, 285, "manager office"), "271-s-river-road": ("Williams Valley", 3.3, 4, "another property"),
 "historic-downtown-apartments-ii": ("BW Parks Property Management", 2.3, 85, "manager office"), "lhotse": ("120 Flats", 4.1, 18, "neighbour"),
 "hi-vine-apartments": ("Weida Apartments", 2.7, 125, "manager office (302 Vine St OFC)"), "crestview-north": ("Crestview Apartments", 2.4, 68, "manager"),
 "the-landing-apartments": ("GQT Wabash Landing 9", 4.2, 1468, "cinema"), "crestview-i": ("Crestview III", 2.5, 6, "sister building"),
 "419-vine-morris-rentals": ("Morris Rentals", 4.2, 120, "management company"), "centennial-vista": ("Centennial Neighborhood District", 4.7, 3, "neighbourhood")}
d = json.load(open(F)); r = d.get("buildings", d)
for k, (g, v, n, why) in BAD.items():
    x = r[k]
    if x.get("google_rating") is None or x.get("google_name") == g:
        x["rejected_match"] = {"google_name": g, "google_rating": v, "google_rating_count": n, "why": why}
        x.update(google_rating=None, google_rating_count=None, place_id=None, google_name=None, rating_match="rejected by eye: " + why)
json.dump(d, open(F, "w"), indent=1)
print("rated", sum(x.get("google_rating") is not None for x in r.values()), "rejected", sum("rejected_match" in x for x in r.values()), "of", len(r))
