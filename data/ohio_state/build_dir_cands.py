"""OSU directory lead list -> cand_ocp.json (named in-network owners that are buildings; fam rcp) and
cand_manual.json (street addresses where the directory lists 3+ apartment units = a small apartment building).
Lead list only: name, address, coordinates, owner. Coordinates: the directory's own map marker for that address,
else the Google pin of a same-name Places candidate (lat/lng kept only in this gitignored cache-derived file), else
none (merge_candidates.locate uses the NAD address point)."""
import json, re, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
from common import campus, haversine_m, norm_name, name_sim

cfg = campus("ohio_state")
D = cfg["dir"]
rows = json.load(open(D / "cache" / "osu_dir_rows.json"))
owners = json.load(open(D / "cache" / "osu_dir_owners.json"))
places = json.load(open(D / "cand_places.json"))
cw = set(cfg["city_words"])

def street(a):
    return re.sub(r"\s*(\(Sublet\)|,?\s*(Unit|Apt|#|Suite)\b.*|-\s*\w+$)$", "", a, flags=re.I).strip()

# building-named owners (hand-picked from the 98 in-network owners; companies, people and LLCs are not buildings)
NAMED = {"8th and High Apartments", "Altitude Columbus", "Blume On 16th", "Founders Apartments", "Grandview Apartments",
         "Harrison Park Apartments", "Kendall Park", "Lane Lofts", "Langham", "Lark Columbus", "LUMEN ON NINTH", "Luxe 88",
         "Luxe Belle", "Makley Place", "One at the Peninsula", "Peer on 7th", "Ravine Ridge Apartments LLC / Here & There Around Campus LLC",
         "Somerset Square Apartments", "Stadium View Apartments", "StateHouse Varsity", "Steel House", "The Aubrey", "The Ave",
         "The District at Tuttle", "The Griff", "The Urban", "The View on Pavey Square", "Tribeca Columbus", "Uncommon  Columbus",
         "University Village Apartments", "Weinland Park - A Thrive Community", "Wilson Place", "Intro Columbus"}
CLEAN = {"LUMEN ON NINTH": "Lumen on Ninth", "Ravine Ridge Apartments LLC / Here & There Around Campus LLC": "Ravine Ridge Apartments",
         "Uncommon  Columbus": "Uncommon Columbus", "Weinland Park - A Thrive Community": "Weinland Park Apartments"}
ocp, manual = [], []
for o in owners:
    if o["name"] not in NAMED:
        continue
    nm = CLEAN.get(o["name"], o["name"])
    c = o["contact"]
    addr = None
    if c and re.match(r"^\d+\s", c[0]) and len(c) > 1 and re.search(r",\s*OH", c[1], re.I):
        addr = f"{c[0]}, {c[1].replace('Columbubs', 'Columbus')}"
    lat = lng = None
    # same-name Google place near campus
    best = max(((name_sim(norm_name(nm, cw), norm_name(p["name"] or "", cw)), p) for p in places), key=lambda t: t[0])
    if best[0] >= 85:
        lat, lng = best[1]["lat"], best[1]["lng"]
        addr = addr or best[1]["address"]
    if lat is None:
        own = [r for r in rows if r["owner"] == o["name"]]
        if own and addr and street(own[0]["address"]).split()[0] == addr.split()[0]:
            lat, lng = own[0]["lat"], own[0]["lng"]
    rec = {"name": nm, "address": addr, "lat": lat, "lng": lng, "type": "Apartment Building", "manager": None,
           "rent_style": "unit", "url": None, "floorplans": [], "feature_strings": [], "images": [],
           "dist_m": round(haversine_m(*cfg["center"], lat, lng)) if lat else None,
           "sources": ["campus_directory_osu_owner_list"]}
    (ocp if lat is not None else manual).append(rec)
g = collections.defaultdict(list)
for x in rows:
    if x["type"] in ("Apartment", "Studio/Efficiency", "Condominium"):
        g[street(x["address"]).lower()].append(x)
for k, v in g.items():
    if len(v) < 3:
        continue
    s = re.sub(r"\s+", " ", street(v[0]["address"])).strip()
    manual.append({"name": s, "address": f"{s}, {v[0]['csz'] or 'Columbus, OH'}", "lat": v[0]["lat"], "lng": v[0]["lng"],
                   "type": "apartment", "url": None, "manager": v[0]["owner"], "units_listed": len(v),
                   "sources": ["campus_directory_osu_multiunit"]})
(D / "cand_ocp.json").write_text(json.dumps(ocp, indent=1))
(D / "cand_manual.json").write_text(json.dumps(manual, indent=1))
print("ocp named", len(ocp), "manual", len(manual))
for r in ocp + manual[:0]: print(" ", r["name"], "|", r["address"], "|", r["dist_m"])
print("no coords:", [m["name"] for m in manual if m["lat"] is None])
