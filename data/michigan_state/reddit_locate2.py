"""One Places text search per Reddit name nobody on my lists explains -> private/reddit_places.json (Google results stay in private/)."""
import json, sys; sys.path.insert(0, "../../aggregator"); from common import campus, places_post, places_spend, haversine_m
cfg = campus("michigan_state"); c = cfg["center"]; CAP = 30.0
N = """821 East Shiawassee|Artist Avenue|Walter French|Reo Gateway|Walnut Park|Capitol Park|Willow's Pond Townhomes|The Quarry DeWitt|900 West Townhomes|Delta Square|Stone Crest Townhomes|Whispering Pines Holt|Redwood|900 Long Blvd""".split("|"); out = {}
for n in N:
    if places_spend(cfg) > CAP - 12: print("stop: keep room for walks and ratings"); break
    q = n + ("" if n[0].isdigit() or "House" in n else " Apartments") + " Lansing MI"
    r = places_post(cfg, "searchText", {"textQuery": q, "pageSize": 5, "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 15000}}}, "places.id,places.displayName,places.formattedAddress,places.location,places.websiteUri,places.userRatingCount,places.businessStatus")
    L = [(p["displayName"]["text"], p.get("formattedAddress"), round(haversine_m(c[0], c[1], p["location"]["latitude"], p["location"]["longitude"])), p.get("websiteUri"), p.get("userRatingCount"), p.get("businessStatus")) for p in r.get("places", [])]
    out[n] = L; print(n, "->", [(a[:40], (b or "")[:40], d, (w or "")[:45], rc) for a, b, d, w, rc, _ in L[:2]])
json.dump(out, open("private/reddit_places2.json", "w"), indent=1); print(f"spent so far ${places_spend(cfg):.2f}")
