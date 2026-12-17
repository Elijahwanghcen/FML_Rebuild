"""Google matches refused by eye (2026-12-16). Run after places_enrich.py. Clears rating and place for the building; the walk time stays."""
import json, collections
W = {"treehouse-west": "matched Treehouse West 2, the sister building", "albert-townhomes": "matched Albert Apartments (551 Albert, another building)", "mapletree-apartments": "matched Morleigh Inc., the manager's office", "masonic-temple-apartments": "matched the landmark listing, not the rentals"}
f = "private/places_enrich.json"; P = json.load(open(f)); B = {b["objectID"] for b in json.load(open("out/buildings.json"))}
P = {k: v for k, v in P.items() if k in B}
for k, why in W.items():
    if k in P: P[k].update(google_rating=None, google_rating_count=None, google_name=None, place_id=None, rating_match="refused by eye: " + why)
json.dump(P, open(f, "w"), indent=1, ensure_ascii=False)
c = collections.defaultdict(list)
for k, v in P.items():
    if v.get("place_id"): c[v["place_id"]].append(k)
print("shared places:", [v for v in c.values() if len(v) > 1]); print(len(P), "buildings; walk", sum(v.get("walk_min") is not None for v in P.values()), "| rated", sum(bool(v.get("google_rating")) for v in P.values()))
