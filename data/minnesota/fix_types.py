"""UMN-local: apply_resolutions ignores building_type and property_address. Types: co_op from resolutions; student_housing from the site's own words (list below)."""
import json, sys, re
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
PBSH = {"Hub Minneapolis","University Commons","Fieldhouse Dinkytown","The Arrow Apartments","Yugo Minneapolis Edge","Yugo Minneapolis Sydney Hall","Yugo Minneapolis 412 Lofts","FloCo Fusion","The Knoll Dinkytown","UNCOMMON Dinkytown","Identity Dinkytown","Venue at Dinkytown","The Marshall","The Standard at Dinkytown","Radius at 15th","The Bridges Dinkytown","WaHu Apartments","The Quad on Delaware","University Village","Accolade Minneapolis","HERE Minneapolis","The Link Minneapolis","The Station on Washington","The 700 on Washington","Stadium Village Flats","GrandMarc Seven Corners","The Pavilion on Berry","Doyle Apartments","Solhaus Apartments & Tower"}
res = {r.get("canonical_name"): r for r in json.load(open(D / "resolutions.json"))["resolutions"] if r["status"] == "KEEP"}
p = D / "roster_final.json"; R = json.load(open(p)); n = 0
for b in R:
    t = (res.get(b["canonical_name"]) or {}).get("building_type") or ("student_housing" if b["canonical_name"] in PBSH else "apartment")
    if b["building_type"] != t: b["building_type_before"] = b["building_type"]; b["building_type"] = t; n += 1
p.write_text(json.dumps(R, indent=1)); print("types set", n)
O = json.load(open(D / "coord_overrides.json"))
for b in R:   # label what the override really is
    if b.get("coord_method") == "manual_rightclick": b["coord_method"] = "mpls_licence_or_google_pin+footprint_centroid"
p.write_text(json.dumps(R, indent=1))
import html
JUNK = re.compile(r"-{3,}|GRAD STUD|bedroom apartments?\b|\bapt \.|XL Classic|^Apartment\b|Duplex Rental|Available|\bRent\b|Off-Campus Housing|U of M Housing|^Happy Rentals$|^Go Gopher|^Cluster:|LLC$|\(Main Office\)| @ .*#\d|Unit\s*\d|UNIT \d", re.I)
k = 0
for b in R:   # directory ad titles, "name @ address #2" work names and manager brands are not building aliases
    al = list(dict.fromkeys(html.unescape(a).strip() for a in b.get("aliases") or [])); ok = [a for a in al if not JUNK.search(a) and a != b["canonical_name"]]; k += len(al) - len(ok); b["aliases"] = ok
p.write_text(json.dumps(R, indent=1)); print("junk aliases removed", k)

DEAD = {"The Cluster Dinkytown": "wix: domain no longer connected"}
for b in R:
    if b["canonical_name"] in DEAD: b["website"] = None
LC = {"301 University Ave SE": 3, "1010 15th Ave SE": 7, "1415 5th St SE": 8, "1503 8th St SE": 9, "401 9th St SE": 4, "525 University Ave SE": 5, "840 18th Ave SE": 6, "401 8th St SE": 12, "405 6th Ave SE": 13, "400 6th Ave SE": 30, "425 University Ave SE": 31, "427 4th St SE": 32}
for b in R:   # manager's page of this building instead of its property list
    if b["canonical_name"] in LC: b["website"] = f"https://livecloseminneapolis.com/property-details/?pid={LC[b['canonical_name']]}"; b["website_locked"] = True
p.write_text(json.dumps(R, indent=1))
import urllib.parse as U
for b in R:   # Google's websiteUri carries campaign tags
    w = b.get("website") or ""
    if "?" in w and re.search(r"utm_|switch_cls", w):
        a = U.urlsplit(w); b["website"] = U.urlunsplit(a._replace(query=U.urlencode([(k, v) for k, v in U.parse_qsl(a.query) if not k.startswith(("utm_", "switch_cls"))])))
p.write_text(json.dumps(R, indent=1))
for b in R:   # 12-15: 2600 University = University Flats (individually licensed condos), Accolade is 2650 (605-unit licence, Greystar page)
    if b["canonical_name"] == "Accolade Minneapolis": b.update(address="2650 University Ave SE, Minneapolis, MN", lat=44.972, lng=-93.21949); b["aliases"] = [a for a in b.get("aliases") or [] if a not in ("University Flats", "2600 University Ave SE", "2650 University Ave SE")]
    if b["canonical_name"] == "418 7th St SE": b["website"] = "https://uofmrentals.com/property/418-7th-st-se-apartments/"; b["website_locked"] = True
p.write_text(json.dumps(R, indent=1))

# 12-15 Reddit: select_roster's short-name rule credits "The Marshall" to the old Marshall co-op, "Stadium Village Flats" to Stadium Village Apartments and
# "The Station" to both Stations. Count again: a mention goes to the one building whose name or alias is the same words; the largest group = "at least this many threads".
low = lambda x: re.sub(r"^the |[^a-z0-9 ]", "", x.lower().replace("&", "and")).strip(); own = {}; cnt = {}; miss = []
for b in R:
    for x in [b["canonical_name"], *(b.get("aliases") or [])]: own.setdefault(low(x), set()).add(b["canonical_name"])
HAND = {"GrandMarc Seven Corners": "GrandMarc Seven Corners", "Stadium Village Flats": "Stadium Village Flats", "The Knoll": "The Knoll Dinkytown", "Solhaus": "Solhaus Apartments & Tower", "Link": "The Link Minneapolis",
        "Marcy Park Student Co-op": "Marcy Park Student Housing Co-op", "the Brownstones": "Gould Apartments", "Stone Arch Apts 1 & 2": "Stone Arch Apartments", "redmond apts": "Redmond Apartments"}   # read by hand
for m in json.load(open(D / "reddit_mentions.json")):
    t = set().union(*[own.get(low(v), set()) for v in [m["name"], *m["variants"]]])
    t = {HAND[m["name"]]} if m["name"] in HAND else t
    if len(t) == 1: n = t.pop(); cnt[n] = max(cnt.get(n, 0), m["threads"])
    else: miss.append((m["threads"], m["name"], sorted(t)))
cnt.update({"Stadium Village Flats": 16, "Stadium Village Apartments": 5, "GrandMarc Seven Corners": 11, "Seven Corners Apartments": 2, "The Station on Washington": 3, "Marcy Park Student Housing Co-op": 5, "Marcy Park Apartments": 2})   # groups that mixed two buildings, split by the spelling
for b in R:
    o, w = b.get("reddit_threads") or 0, cnt.get(b["canonical_name"], 0)
    if o != w: b["reddit_threads"] = w; b["student_score"] = round(b["student_score"] - min(o, 3) + min(w, 3), 1); b["tier"] = "A" if b["student_score"] >= 4 else "B" if b["student_score"] >= 2 else "C"
p.write_text(json.dumps(R, indent=1)); print("buildings named on r/uofmn", len(cnt)); print("mentions not credited:", miss)

# 12-15 managers confirmed by the city rental licence (deep_pass_a/b.json). A person's name is never stored: "individual owner"
MGR = {"310 Lofts": "Irving Properties", "Santiago Apartments": "Irving Properties", "624 4th Ave SE": "Irving Properties", "Campus East Apartments": "Twin Realty Invest", "Five15 on the Park": "Fine Associates", "22 on the River": "Fine Associates",
 "4th Street": "RightMove Properties", "Park Meadows": "RightMove Properties", "The Elmroe Apartments": "Lindum Realty", "Limelight Apartments": "Guardian Property Management", "The Rail Apartments": "Miles Group", "Archer Apartments": "The Stepping Stone Group",
 "St. Anthony Village Apartments": "At Home Apartments", "237 Cecil St SE": "Sylvester Properties", "Maple Oak Apartments": "Oasys Properties", "Alden Park Apartments": "KRC Apartments", "Como Apartments": "KRC Apartments", "Local15 Apartments": "Tareen Development Partners",
 "1215 4th St SE": "Matcom Property Management", "615 Ontario St SE": "Matcom Property Management", "1010 15th Ave SE": "Live Close Minneapolis", "405 6th Ave SE": "Live Close Minneapolis", "8th on Campus": "DMC Management", "11th on Campus": "DMC Management",
 "Thomas Place": "DMC Management", "Seven Corners Apartments": "Trellis Management", "Karinsplass Apartments": "Trellis Management", "924 17th Ave SE": "Happy Rentals", "326 6th Ave Apartments": "individual owner"}
names = {b["canonical_name"].lower(): b for b in R}
for k, v in MGR.items():
    b = names.get(k.lower())
    if b: b["manager"] = v
    else: print("MGR name not in roster:", k)
for b in R:
    if "326apartments.com" in (b.get("website") or ""): b["website"] = None   # hijacked domain
    b["other_urls"] = [u for u in b.get("other_urls") or [] if "326apartments.com" not in u]
p.write_text(json.dumps(R, indent=1))

for b in R:   # two buildings claimed the manager's brand
    if b["canonical_name"].startswith("Elmwood Apartments - "): b["aliases"] = [a for a in b["aliases"] if a.lower() != "elmwood apartments"]
p.write_text(json.dumps(R, indent=1))

NS = {x["objectID"] for f in ("deep_pass_a.json", "deep_pass_b.json") if (D / f).exists() for x in json.load(open(D / f)) if x["verdict"] == "not_searched"}
from enrich_site import slugify
for b in R:
    if b.get("publish_hold") and slugify(b["canonical_name"]) in NS: b["publish_hold"] = "not searched yet: no web search was available; licence data only"
p.write_text(json.dumps(R, indent=1))
