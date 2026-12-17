"""Write resolutions.json from the hand review of every row of roster_ranked.json (after split_merged.py), 2026-12-15.
Rows from cand_manual.json are KEEP with their manager's page; all others are decided by name below. A row that matches nothing stops
the script, so a re-merge (Reddit corpus) cannot add a building nobody looked at."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
R = json.load(open(D / "roster_ranked.json")); M = {m["name"]: m for m in json.load(open(D / "cand_manual.json"))}
OK = "named community with its own site or Google listing at this address"
KEEP = {n.strip(): {} for n in """1016 Che|25 East Student Apartments|300 Grand Apartments|Abbott Pointe|Amber Square Apartments & Townhomes|Andrea Hills Apartments|
Arbor Forest Apartments|Arbor Glen Apartments|Arrowtree Apartments|Ashton Lake Apartments|Beaumont|Beechwood Apartments|Beech Townhomes|Berrytree|Block 36|Blue Spruce Apartments|
Burnt Tree|Cambria Townhomes|Campus Hill Apartments|Campus View Apartments|Campus Village|Capitol Villa Apartments|Carriage Hill East|
Cedar Creek Apartments|Cedar East Apartments|Cedar Greens|Cedar Street Apartments|Cedar Village Apartments|Cedarwood Townhomes|Club Meridian Apartments|College Manor Apartments|
College Park Apartments|College Towne Apartments|Collingwood Apartments|Coolidge Arms Apartments|Coolidge Place|Countryway East Apartments|Courtyard Flatlets Apartments|
Delta Arms Apartments|East Knolls|Eastpoint Townlets|Eastwind|Eden Roc Apartments|Forestview Apartments|Gateway Lofts Lansing|Glenwood|Hamilton Trace Apartments|
Hannah Townhomes & Lofts|Haslett Arms Apartments|Hidden Tree Apartments and Townhomes|Hillcrest Village|Holiday Townhomes|Homestead Apartments|Hub On Campus East Lansing|
Hull Flats|Hunters Ridge Apartments & Townhomes|Kimberly House Apartments|Kimberly Square Apartments|Lake of the Hills Apartments|Lakeview Apartments|Landmark on Grand River|
MRD Apartments|MadGrey Apartments (Madison)|Midtown Lansing Apartments|Milford Apartments|Montgomery Court Apartments|Montie House|Nemoke Trails Apartments|Newton Place Apartments|
Oakridge Apartments|Oakwood Apartments|Okemos Grand Reserve|Okemos Station Apartments|Okemos Village Apartments|Olde Farm II|Pacific Flatz Apartments|Park Place Apartments|
Pine Lane Estates|Provident Place|Raleigh House Apartments|River Glen Apartments|River House Apartments|River Park Apartments|Riverwalk|Senate Place Apartments|Skyvue MI|Solo MSU|
Stoddard Student Living Center|Stoneridge|Studio House Apartments|The Abbot|The Club Chandler Crossings|The Cottages East Lansing|The Hamptons|
The Landings at Chandler Crossings|The Linden|The Lodges|The Lodges of East Lansing|The Oaks Apartments|The Pines|The Quarters East Lansing|The Rocks|The Uptowne Apartments|
The Venue|The Village at Chandler Crossings|The Vista at the Heights|Timber Lake Apartments|Towne Square Apartments Townhomes|Trowbridge Lofts Apartments|
Trowbridge Manor Apartments|Union Place Apartments|University Edge|University Terrace|Valley Forge|Waterbury Place|Waters Edge Apartments|Wedgewood Apartment|West Village|
White House Apartments|Woodbrook Village|Woodmar Apartments & Townhomes|Woodmere Apartments|Woodruff House Apartments|Woodside South|Avenue Flats""".replace("\n", "").split("|")}
CITY = ", East Lansing, MI 48823"
KEEP.update({
 "1016 Che": {"canonical_name": "1016 Chester", "aliases_remove": ["1016 Che"]},
 "25 East Student Apartments": {"canonical_name": "25 East", "aliases_add": ["25 East Student Apartments"]},
 "300 Grand Apartments": {"canonical_name": "300 Grand", "aliases_add": ["300 Grand Apartments"]},
 "Americana Apartments - A": {"canonical_name": "Americana Apartments", "aliases_remove": ["Americana Apartments - A", "Americana Apartments - B"]},
 "Auburn Place": {}, "Authentix Okemos": {}, "Ambassador Apartments": {}, "Brentwood Place": {"canonical_name": "Wilshire Apartments", "aliases_remove": ["Brentwood Place"], "reason": "county parcels 3225 and 3227 Holiday Dr, owner Wilshire 23 LLC; the Google pin name Brentwood Place has no rating and no other source"},
 "Campus Hill Apartments": {"property_address": "4965 Campus Hill Dr, East Lansing, MI 48823"},
 "Campus Village": {"aliases_remove": ["Campus Village - E. Lansing"]},
 "Campus View Apartments": {"property_address": "324 E Michigan Ave" + CITY, "aliases_remove": ["east lansing, mi :: apartments and rentals"], "reason": "DTN's Campus View, 324 E Michigan; not Foundation's older 'Campus View' (The Tower / The Manor)"},
 "Skyvue MI": {"canonical_name": "SkyVue", "aliases_remove": ["Skyvue MI"], "aliases_add": ["Skyvue Apartments"]},
 "Gateway Lofts Lansing": {"canonical_name": "Gateway Lofts", "aliases_add": ["Gateway Lofts Lansing"]},
 "Hidden Tree Apartments and Townhomes": {"canonical_name": "Hidden Tree Apartments", "aliases_add": ["Hiddentree"]},
 "Hannah Townhomes & Lofts": {"canonical_name": "Hannah Lofts and Townhomes", "aliases_add": ["Hannah Lofts"], "aliases_remove": ["Sue's Apartment", "Hannah Townhomes & Lofts"]},
 "Hub On Campus East Lansing": {"canonical_name": "Hub on Campus East Lansing"},
 "MadGrey Apartments (Madison)": {"canonical_name": "MadGrey Apartments"},
 "Midtown Lansing Apartments": {"canonical_name": "Midtown Apartments", "aliases_add": ["Midtown Lansing Apartments"]},
 "Montie House": {"building_type": "co_op", "reason": "Montie House Cooperative Inc. owns 548 MAC (county parcel 201): independent student co-op, not Greek; own application not read yet"},
 "Olde Farm II": {"canonical_name": "Olde Farm Apartments", "aliases_add": ["Olde Farm II"], "property_address": "6180 Gossard Ave" + CITY},
 "Pacific Flatz Apartments": {"aliases_add": ["Beverly Place"], "aliases_remove": ["Pacific Flatz Apartments (Formerly Beverly Place)"]},
 "Pine Lane Estates": {"canonical_name": "Pine Lane"}, "The Club Chandler Crossings": {"canonical_name": "The Club at Chandler Crossings", "aliases_add": ["The Club Chandler Crossings"]},
 "The Landings at Chandler Crossings": {"aliases_remove": ["The Landings at Chandler Crossings - Lease by the Bedroom"]},
 "Towne Square Apartments Townhomes": {"canonical_name": "Towne Square Apartments"},
 "Masonic Temple Building (East Lansing, Michigan)": {"canonical_name": "Masonic Temple Apartments", "aliases_remove": ["Masonic Temple Building (East Lansing, Michigan)"], "website_url": "https://masonictempleapts.com/", "reason": "own site; 314 MAC"},
 "Wedgewood Apartment": {"canonical_name": "Wedgewood Apartments"},
 "Woodmar Apartments & Townhomes": {"canonical_name": "Woodmar Apartments"},
 "Woodside South": {"canonical_name": "Woodside Apartments", "aliases_add": ["Woodside North", "Woodside South"], "reason": "DTN's Woodside North and South, one site"},
 "Red Cedar Flats": {"website_url": "https://www.redcedarflats.com/", "property_address": "2875 Northwind Dr" + CITY, "aliases_remove": ["Red Cedar Flats, Phase II"]},
 "Cedar Village Apartments": {"property_address": "1000 Village Dr" + CITY}, "Campus Village": {"property_address": "1151 E Michigan Ave" + CITY},
 "The Lodges": {"property_address": "3120 Holiday Dr, Lansing, MI 48912"}, "Stoneridge": {"property_address": "1547 N Hagadorn Rd" + CITY},
 "The Lodges of East Lansing": {"property_address": "2700 Hannah Blvd" + CITY}, "Riverwalk": {"property_address": "232 S Clippert St, Lansing, MI 48912"},
 "The Vista at the Heights": {"aliases_add": ["The Heights at Eastwood"]},
 "Cedar East Apartments": {"reason": "two parcels of CEDAR(S) EAST APTS (124-140 Cedar St); no manager site found yet"},
 "College Manor Apartments": {"canonical_name": "College Manor"},
 "Stonehedge Apartments": {"property_address": "2210 Stonehedge Dr" + CITY, "website_url": "https://www.liveatstonehedgeapts.com/"},
})
ALIAS = {"Motorwheel Lofts": "Motor Wheel Lofts", "Arbor Glen": "Arbor Glen Apartments", "Olde Farm": "Olde Farm II", "The Heights At Eastwood": "The Vista at the Heights", "Parkside Apartments ( Parkside East Inc.)": "Parkside Apartments",
 "Norwood": "Norwood Apartments", "Orion House": "Orion Co-op", "Howland": "Howland Co-op", "Vesta House Cooperative": "Vesta Co-op", "2900 Place": "The Tower", "Foundation | The Gates": "The Gates", "Woodside Apartments": "Woodside South"}
SEN = "senior or 55+ housing: stays out (Elijah's default)"; INC = "income-restricted (limited-dividend housing owner or LIHTC operator): stays out (Elijah's default)"
CCM4 = "CCM's own unit list has fewer than 5 units here"; DT = "downtown / west of Pennsylvania Ave Lansing, over 5 km and outside the areas named for this campus; not in the university directory"
FAR = "over 6 km from campus and not in the university directory"
REJECT = {n: w for w, ns in {
 SEN: "Aurchid Skin|Friendship Manor Apartments|Grange Acres|Independence Village of East Lansing|Newman Lofts|StoryPoint Abbot Park|StoryPoint East Lansing|Marsh Pointe",
 INC: "Allen Place|Deerpath Apartments|East Glen|Edgewood Village Apartments|Meridian Stratford Place Apartments|Seventeen Seventy Seven|Woodward Way|Walden Pond Cooperative Homes|Lansing Housing Commission",
 CCM4: "Campus Community Management 114 Linden Street|Campus Community Management 122 Stoddard Avenue|Campus Community Management 325 Grove Street",
 DT: "BLOCK600 Lofts|Brick Row Apartments|Cherry Hill Apartments|Grand Vista place apartments|JI Case Lofts|Knapp's Centre|LansingLofts.com|Riverfront Apartments|Sparrow Landing|Stadium District Apartments|Tamara Apartments|The Arbaugh|The Outfield|The Willis Apartments|Metro job Tower on Grand|Pointe East Condominiums|Groesbeck Pines Apartments|Holmes St School Apartments|Crestwood Apartments",
 FAR: "Benson Hills Apartments & Townhomes|Lake Drive Apartments|Meridian Apartments|Meridian Meadows|Pine Lake Apartments|The Reserve at Falcon Pointe Apartments|The Falcon Pointe|Welcome to 16728 Eunice|Bella and Hazel's house",
 "owner-sold condominium association, no rental office": "Brentwood Park Condominiums|Emerald Lake Condominium Association|Hagadorn Hills Condo Associates|Hickory Hills Condo|Silverleaf Condos|White Birch Condominiums|Gaslight Village|Chateau Apartments",
 "single house, duplex or personal pin; residential parcel (401) or no parcel at all": "Harry’s shack|House|Jacks college house 5th year|Kyra's Place|Moldford Home of DTN|DTN Houses - MSU West|Oakhill Duplex|Spartan Duplexes|Tannex|The Alamo|Tulip Tree Manor|Bramble rd|5672 Deville Court|Pronoia Place|Shire House",
 "unnamed or unverifiable pin: no building of that name on any parcel, site or directory": "Apartment Complex|Heights townhomes|Elmhurst Apartments|Campus Gate Apartments|Chandler Lofts LLC|Abbot Pointe Building F",
 "fraternity or faith house": "Sigma Tau Gamma Fraternity MSU|CAMPUS House",
 "office or manager's own pin, not a building": "Msu Student Housing Cooperative|Spartan (previously MSU Student) Housing Cooperative|Eastside Lansing Food Co-Op|Comparion Insurance Agency|University Edge Student Living|Douglas J Institute|Hannah Plaza|Hawthorn|Peace Education Center|Trowbridge Plaza|Hannah Administration Building"}.items() for n in ns.split("|")}
UNIV = re.compile(r"\b(hall|dorms?|akers|brody|1855 place|garden city|university village|msu (union|alumni|innovation|international|residential|student)|office |vista at shaw|statue|botanical|library|intramural|recreation|eat at state|cowles|complex)\b", re.I)
out, bad, used = [], [], set()
for b in R:
    n = b["canonical_name"]; a = b.get("address") or ""; r = {"original_name": n, "original_address": a}
    if n in M and any(s.startswith("manager_list") for s in b["sources"]) and n not in used:
        m = M[n]; used.add(n); r.update(status="KEEP", website_url=m["url"], manager=m["manager"], reason=f"on {m['manager']}'s own building list at {m['address'].split(',')[0]}")
        if not m['url']: r.pop('website_url')
        if n in KEEP: r.update(KEEP[n])
    elif n in ALIAS: r.update(status="ALIAS_TO", alias_to=ALIAS[n], reason="second name / pin of the same building")
    elif n in used: r.update(status="REJECT_PROPERTY_ROW", reason="duplicate row of the same building (other address text or pin)")
    elif n in KEEP: used.add(n); r.update(dict({"status": "KEEP", "reason": OK}, **KEEP[n]))
    elif n in REJECT: r.update(status="REJECT_PROPERTY_ROW", reason=REJECT[n])
    elif UNIV.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="university hall, university-run apartments or campus facility")
    elif n.startswith("Marketplace Apartments"): r.update(status="REJECT_PROPERTY_ROW", reason=DT)
    else: bad.append((n, a, b.get("website"), b["dist_campus_m"], b["sources"][:3])); continue
    out.append(r)
keepn = {r["original_name"] for r in out if r["status"] != "REJECT_PROPERTY_ROW"}
final = []   # apply_resolutions keys on the name alone: rejected second rows of a kept name are cut here
for b in R:
    r = next((x for x in out if x["original_name"] == b["canonical_name"] and x["original_address"] == (b.get("address") or "")), None)
    if r and r["status"] != "REJECT_PROPERTY_ROW" and not (b["canonical_name"] in {f["canonical_name"] for f in final}): final.append(b)
(D / "roster_final.json").write_text(json.dumps(final, indent=1))
(D / "duplicate_rows_cut.json").write_text(json.dumps([r for r in out if r["status"] == "REJECT_PROPERTY_ROW" and r["original_name"] in keepn], indent=1, ensure_ascii=False))
out = [r for r in out if r["status"] != "REJECT_PROPERTY_ROW" or r["original_name"] not in keepn]
from apply_resolutions import slugify as _slug
HOLD = json.load(open(D / "holds.json")); hit = set()
for r in out:
    s = _slug(r.get("canonical_name") or r["original_name"])
    if r["status"] in ("KEEP", "ADD", "REVIEW") and s in HOLD: r["publish_hold"] = HOLD[s]; hit.add(s)
print("holds", len(hit), "not matched:", sorted(set(HOLD) - hit))
(D / "resolutions.json").write_text(json.dumps({"resolutions": out}, indent=1, ensure_ascii=False))
from collections import Counter
print(Counter(r["status"] for r in out), "never matched KEEP:", [k for k in KEEP if k not in used], "manual:", [k for k in M if k not in used], "REJECT:", [k for k in REJECT if k not in {r['original_name'] for r in out}])
for b in bad: print("UNDECIDED", b)
sys.exit(1 if bad else 0)
