"""Last step of run_msu_roster.sh: alias hygiene, clean addresses, pins from the county parcel where the footprint match moved or doubled them."""
import json, re, sys
sys.path.insert(0, "../../aggregator")
from common import norm_addr, haversine_m, campus
I = json.load(open("cache/parcel_index.json")); c = campus("michigan_state")["center"]
BADAL = re.compile(r"campus community management|foundation \||\||\bllc\b|\binc\b|msu|east lansing, mi|^the (cottages|vista)$|e\. lansing|lease by the bedroom", re.I)
DROP = {"The Tower": ["Campus View Apartments"], "Vesta Co-op": ["Beal House Cooperative"], "1410 Old Canton": ["Old Canton Apartments"], "Brookport Apartments": ["North Pointe Apartments"], "Victory on Burcham": ["Victory East Lansing"], "Stonehouse Village": ["Stonehouse Village 2"], "Treehouse West": ["Treehouse West 2"], "The View on Collins": ["Volaris Lansing"]}
ADD = {"Stonehouse Village II": ["Stonehouse Village 2"], "Treehouse West II": ["Treehouse West 2"], "The View on Collins": ["Volaris"], "25 East": ["Abbott Place", "Abbot Place", "25East"],   # names students use, settled in reddit_verdicts.json
       "Landmark on Grand River": ["Landmark", "The Landmark", "Landmark Apartments"], "The Landings at Chandler Crossings": ["The Landings", "Landings at Chandler", "Chandler Landings", "Melrose Apartments"],
       "The Club at Chandler Crossings": ["The Club at Chandler", "Club at Chandler", "The Club"], "The Village at Chandler Crossings": ["Village at Chandler", "The Village at Chandler"], "The Rocks": ["Chandler Crossing the Rocks"],
       "Orion Co-op": ["Orion"], "Bowie Co-op": ["Bowie"], "Vesta Co-op": ["Vesta"], "Phoenix Co-op": ["Phoenix"], "Montie House": ["Montie"], "Bower Co-op": ["Bower"], "Beal Co-op": ["Beal"],
       "St. Anne Lofts": ["St Ann Lofts"], "University Edge": ["Uni Edge"], "The Quarters East Lansing": ["The Quarters on Abbot"], "Victory on Burcham": ["731 Burcham"], "Waterbury Place": ["Waterbury Apartments", "Waterbury"], "Hannah Lofts and Townhomes": ["Hannah Lofts"]}
GIL = "https://www.thegillespiecompany.com/development-portfolio/"   # the developer-manager's own page names all three with unit counts
FIX = {"Avenue Flats": {"website": GIL, "manager": "The Gillespie Company", "units_est": 13}, "The Venue": {"website": GIL, "manager": "The Gillespie Company", "units_est": 42}, "Provident Place": {"website": GIL, "manager": "The Gillespie Company", "units_est": 33},
       "The View on Collins": {"manager": "Greystar"}, "Hidden Tree Apartments": {"website": "https://www.hiddentreeapartments.com/"}, "Brookport Apartments": {"website": "https://www.brookportapartments.com/", "manager": "DTN Management"}}
MO = "https://www.morleighinc.com/properties-1/"   # manager of the Groesbeck buildings (double check 2026-12-16)
for _n, _p in {"MadGrey Apartments": "madgrey-apartments", "Amber Square Apartments & Townhomes": "amber-square-apartments", "White House Apartments": "white-house-apartments", "Woodruff House Apartments": "woodruff-house-apartments", "Senate Place Apartments": "senate-place-apartments"}.items():
    FIX[_n] = {"website": MO + _p, "manager": "Morleigh Inc."}
FIX["MadGrey Apartments"]["units_est"] = 48; FIX["Blue Spruce Apartments"] = {"manager": "Morleigh Inc.", "units_est": 36}; FIX["Senate Place Apartments"]["address"] = "2620 Senate Dr, Lansing, MI 48912"
FIX["Amber Square Apartments & Townhomes"]["website"] = "https://www.ambersquare.com/"
FIX["Cedarwood Townhomes"] = {"address": "2158-2198 Regency Dr, East Lansing, MI 48823", "website": None, "units_est": 21}; FIX["Arbor Forest Apartments"] = {"website": None}; FIX["River Glen Apartments"] = {"address": "5000 S Hagadorn Rd, East Lansing, MI 48823"}; FIX["College Towne Apartments"] = {"website": "https://www.collegetowneapartments.com/"}; FIX["Towne Square Apartments"] = {"website": "https://www.townesquareapartments.com/"}; FIX["The Lodges of East Lansing"] = {"website": "https://www.americancampus.com/student-apartments/mi/east-lansing/the-lodges-of-east-lansing"}
def clean(u):   # ad and click tags out of the saved link; the page is the same without them
    if not u or "?" not in u: return u
    h, q = u.split("?", 1); q = [x for x in q.split("&") if not re.match(r"utm_|switch_cls|rcstdid|gclid|y_source|dclid|fbclid", x)]
    return h + ("?" + "&".join(q) if q else "")
for m in __import__("glob").glob("raw/*/meta.json"):
    d = json.load(open(m)); n = "https://www.hiddentreeapartments.com/" if d.get("slug") == "hidden-tree-apartments" else None if d.get("slug") in ("arbor-forest-apartments", "cedarwood-townhomes") else clean(d.get("seed"))   # parked domain; another manager's site
    if n != d.get("seed"): d["seed"] = n; open(m, "w").write(json.dumps(d, indent=1))
for fn in ("roster_final.json", "roster_enrich.json"):
    R = json.load(open(fn)); names = {b["canonical_name"].lower() for b in R}
    for b in R:
        b.update(FIX.get(b["canonical_name"], {})); b["website"] = clean(b.get("website"))
        n = b["canonical_name"]; seen = {n.lower()}; al = []
        for a in b.get("aliases") or []:
            if BADAL.search(a) or a in DROP.get(n, []) or a.lower() in seen or a.lower() in names: continue
            seen.add(a.lower()); al.append(a)
        b["aliases"] = al + [a for a in ADD.get(n, []) if a.lower() not in {x.lower() for x in al}]
        if b.get("property_address"): b["address"] = b["property_address"]
        a = b.get("address")
        if a:
            a = re.sub(r"(Dr|Rd|St|Ave|Ln|Blvd|Way|Ct|Pl)\s*(?=(East )?Lansing)", r"\1, ", a); a = re.sub(r", ,|,,", ",", re.sub(r"(Dr|Rd|St|Ave|Ln|Blvd|Way|Ct|Pl) (?=(Okemos|Haslett|East Lansing|Lansing))", r"\1, ", a))
            b["address"] = re.sub(r"\s+", " ", a.replace(", USA", "")).strip(" ,")
        p = I.get(norm_addr((b.get("address") or "").split(",")[0])) or []
        if len(p) == 1 and b.get("canonical_name"):
            d = haversine_m(b["lat"], b["lng"], p[0][2], p[0][3])
            big = (p[0][7] or 0) > 3
            if b.get("coord_review") and d > 40 or d > (250 if big else 60): print("pin -> parcel", n, round(d), "m", b["address"]); b["lat"], b["lng"] = p[0][2], p[0][3]; b["coord_method"] = "county_parcel"; b["dist_campus_m"] = round(haversine_m(*c, b["lat"], b["lng"])); b["coord_review"] = False
    for i, a in enumerate(R):                # two buildings on one spot: each gets its own parcel point
        for b in R[i + 1:]:
            if haversine_m(a["lat"], a["lng"], b["lat"], b["lng"]) < 12:
                for x in (a, b):
                    p = I.get(norm_addr((x.get("address") or "").split(",")[0])) or []
                    if p: x["lat"], x["lng"] = p[0][2], p[0][3]; x["coord_method"] = "county_parcel"
                    else: x["lat"], x["lng"] = x["pin_lat"], x["pin_lng"]
                print("same spot", a["canonical_name"], "|", b["canonical_name"], "now", round(haversine_m(a["lat"], a["lng"], b["lat"], b["lng"])), "m")
    open(fn, "w").write(json.dumps(R, indent=1))
print(len(R), "rows; aliases:", [(b["canonical_name"], b["aliases"]) for b in R if b["aliases"]])
