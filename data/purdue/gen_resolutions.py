"""Write data/purdue/resolutions.json from the hand review of every row of roster_ranked.json (after split_merged.py), 2026-12-15.
Hand-listed rows (cand_manual.json) are KEEP with their manager page; the rest are decided by name below. A row that matches nothing
stops the script, so a re-merge (e.g. after the Reddit corpus) cannot add a building nobody looked at."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent
R = json.load(open(D / "roster_ranked.json")); M = {m["name"]: m for m in json.load(open(D / "cand_manual.json"))}
WL = ", West Lafayette, IN 47906"; OK = "named community: own site or Google listing at this address"
KEEP = {n.strip(): {} for n in """VERVE West Lafayette|Grant Street Station|Provenance|Campus Edge on Pierce|Hub Chauncey|Fuse Apartments|Rise on Chauncey|
South Street Station|Hub State Street|Continuum|Faith West Apartments|Station 21|Wabash Lofts|Chauncey Square|Victory on Salisbury|EVER West Lafayette|
Village West|The Cottages on Lindberg|Burberry Place Apartments|The Ellsworth|The Fairway Apartments|WestRidge Flats|Anvil 38 Apartments|Brampton Apartments|
120 Flats|Crosswalk Commons|Lindberg Lofts|The Ivy Towns + Flats|Alight West Lafayette|The Oasis|Compass Flats|
Element 26 Apartments|The W|Global Village|MARQ|John Purdue Block|Fowler Apartments|The Gibson|Regency Springs|Pullman Station Apartments|The Armory Lofts|
River Walk Apartments|Fulton Place|Vantage Pointe Apartments|South Street Lofts|The Press|Beau Jardin Apartments|The Century at Purdue Research Park|
Cheswick Village Apartments|Trailside Flats|Montage West Lafayette|Richfield of West Lafayette|Barrington West Apartments|District 1869|
Derbyshire Court Apartments|Willow Bend Townhomes|52 Flats|Salem Courthouse|Redpoint West Lafayette|Franklin Park|Prospect Hill Apartments|
The Bluffs Apartments|The Crossings Apartments|Greenbush Apartments|Cypress Square Apartments|The Manhattan|Cityview Apartments|Emerald Pines|
Windemere Apartments|Crosspoint Apartments|Lark West Lafayette|Pine Manor""".replace("\n", "").split("|")}
KEEP.update({
 "VERVE West Lafayette": {"website_url": "https://vervewestlafayette.com/"},
 "Yugo West Lafayette River Market": {"canonical_name": "Yugo West Lafayette River Market"},
 "The Landing Apartments": {"website_url": "http://www.wabashlanding.com/", "aliases_add": ["Wabash Landing Apartments"], "aliases_remove": ["GQT Wabash Landing 9", "Wabash Landing Shopping Center"], "reason": "apartments at Wabash Landing (325-375 Brown St); the cinema and the shopping centre had merged into the row"},
 "Wabash Village Apartments": {"website_url": "https://www.opmica.com/wabash-village-apartments", "manager": "OPM", "aliases_add": ["Waterfront Apartments", "Ouabache Place"], "aliases_remove": ["Sugar Hill Agency", "Waterfront Apartments/Sugarhill Managment"], "reason": "320 Brown St; own site. sugarhillmgt.com is a lapsed domain (gambling), never use"},
 "Lark West Lafayette": {"aliases_add": ["Copper Beech Baywater", "Campus Suites on the Lake"], "reason": "own site; older names kept as aliases"},
 "Collegiate Communities": {"canonical_name": "Collegiate Communities", "property_address": "705 Evergreen St" + WL, "reason": "own site, leasing for fall 2027; several houses/buildings leased as one community from 705 Evergreen"},
 "University Crossing": {"property_address": "2601 Soldiers Home Rd" + WL, "reason": "own site leaselafayette.com"},
 "University Crossing Apartment": {"canonical_name": "Happy Hollow Apartments", "aliases_remove": ["University Crossing Apartment"], "reason": "2410 Happy Hollow Rd = Happy Hollow Apartments, sister of University Crossing (same operator)"},
 "The Lodge on the Trail": {"aliases_add": ["Lodge on the Trail"]},
 "The Lumen Apartments of West Lafayette": {"canonical_name": "The Lumen", "aliases_add": ["The Lumen Apartments of West Lafayette"]},
 "Nobb Hill Appartments": {"canonical_name": "Nobb Hill Apartments", "aliases_remove": ["Nobb Hill Appartments"]},
 "Mayfair Village Apartments": {}, "Ananda Apartments": {"property_address": "1008 N Salisbury St" + WL, "manager": "Granite Student Living"}, "Aviada Apartments of West Lafayette": {"canonical_name": "Aviada", "aliases_add": ["Aviada Apartments of West Lafayette"], "website_url": "https://www.aviadaapts.com/"}, "Peppermill Village apartments": {"canonical_name": "Peppermill Village Apartments"},
 "Sagamore Winds Apartments": {"canonical_name": "Sagamore Winds"},
 "Alight West Lafayette": {"aliases_add": ["College Station at West Lafayette", "The Avenue South"]},
 "Rambler Riverfront": {"property_address": "224 E State St" + WL, "website_url": "https://www.ramblerriverfront.com/", "reason": "building is 224 E State St (university directory + own site); 100 Northwestern is its leasing office"},
 "Riverwyn on the Wabash": {"website_url": "https://www.riverwynapartments.com/", "aliases_add": ["Launch Apartments", "Launch Social Living", "Williamsburg on the Wabash"], "reason": "former Launch Apartments / Williamsburg on the Wabash, 400 N River Rd; launch site redirects to Riverwyn"},
 "The Standard at West Lafayette": {"property_address": "220 W Wood St" + WL, "website_url": "https://www.thestandardwestlafayette.com/", "reason": "building is 220 W Wood St; 350 E State St is the leasing office"},
 "Riverbend Apartments": {"canonical_name": "Crestview Riverbend", "website_url": "https://www.cv-apt.com/crestview-riverbend", "manager": "Crestview Apartments", "reason": "202 S River Rd: Crestview's own page now lists it (Muinzer before)"},
 "Crestview IV": {"property_address": "337 S Chauncey Ave" + WL, "website_url": "https://www.cv-apt.com/crestview-iv", "manager": "Crestview Apartments", "reason": "four buildings 317, 325, 329 and 337 S Chauncey Ave leased as Crestview IV"},
 "Global Village": {"canonical_name": "Global Village Apartments", "property_address": "139 Northwestern Ave" + WL, "reason": "own site: 18 studios at 139 Northwestern Ave (Google pin says 127)"},
 "Churchwoods Apartments": {"canonical_name": "Churchwood Apartments", "aliases_add": ["Churchwoods Apartments"]},
 "West Heights Townhomes - West Lafayette": {"canonical_name": "West Heights Townhomes", "aliases_remove": ["West Heights Townhomes - West Lafayette"]},
 "The Vibe on Paramount": {"canonical_name": "The Vibe at Paramount", "aliases_add": ["The Vibe on Paramount"]},
 "Qübe Apartments": {"canonical_name": "Qube Apartments", "aliases_add": ["Qübe Apartments"], "manager": "Granite Student Living"},
 "Valley Tower Luxury Apartments": {"canonical_name": "Valley Tower"},
 "Two 30 One Flats": {"canonical_name": "231 Flats", "property_address": "2111 Lindberg Rd" + WL, "aliases_add": ["Two 30 One Flats"], "aliases_remove": ["Blackbird Farms IV"], "reason": "W.H. Long community with its own site; University Residences leased some units under 'Two 30 One Flats' but Long leases to the public"},
 "Redwood Lafayette": {"website_url": "https://rentatredwood.com/apartments/in/lafayette/redwood-lafayette/", "reason": "in Purdue's directory; Redwood's own community page"},
 "Morris Rentals": {"canonical_name": "419 Vine (Morris Rentals)", "aliases_add": ["Morris Rentals"], "reason": "Morris Rentals' complex at 419 Vine St (DLGF 4-19 family, ~18 parcels); own site, waitlist only"},
 "Ironwood Apartments": {"reason": "261 W Wood St: university directory listing + county apartment parcel; no manager site found"},
 "Pine Manor": {"property_address": "2367 Yeager Rd" + WL, "reason": "2367 Yeager Rd: 29 Google reviews, university directory, 20-39 family parcel; no manager site found"},
 "Presidential Villa": {"reason": "3507 Cortez Dr: 40+ family parcels, Google listing; no site found"},
 "Historic Downtown Apartments II": {"website_url": "https://bwparks.com/", "manager": "B.W. Parks Property Management", "reason": "1123 Main St, Lafayette: B.W. Parks has its office in Suite E and has listed Apt D there; county apartment parcel"},
 "Raymer Historic Apartments@1115": {"canonical_name": "Raymer Historic - 1115 Brown", "website_url": "https://raymerhistoricapartments.com/our-buildings", "reason": "manager's own building page names 1115 Brown St"},
})
# final Reddit merge 2026-12-15: names students use, and complexes a thread brought back
def more(n, *a, **k): KEEP.setdefault(n, {}); KEEP[n]["aliases_add"] = KEEP[n].get("aliases_add", []) + [x for x in a if x not in KEEP[n].get("aliases_add", [])]; KEEP[n].update(k)
more("Station 21", "The Quarters"); more("University Crossing", "Village Manor"); more("University Crossing Apartment", "Whispering Winds")
more("The Cottages on Lindberg", "The Cottages"); more("Rise on Chauncey", "Rise"); more("Campus Edge on Pierce", "Campus Edge"); more("Village West", "Villagewest"); more("Fuse Apartments", "Fuse")
more("The Century at Purdue Research Park", "The Century"); more("Rambler Riverfront", "Rambler"); more("Yugo West Lafayette River Market", "Yugo West"); more("Lark West Lafayette", "Campus Suites", "Copper Beech Townhomes")
RB = "over 4.5 km from campus, brought back by the Reddit corpus; own site"
KEEP.update({
 "Pheasant Run Apartments": {"website_url": "https://www.pheasantrunlife.com/", "reason": RB},
 "Reserve at Madison Flatts": {"website_url": "https://www.livereserveatmadisonflatts.com/", "manager": "Coastal Ridge", "reason": RB},
 "Ashley Oaks": {"website_url": "https://ashleyoaks.igcre.com/", "manager": "IGC Residential", "reason": RB},
 "Village Square Apartments": {"website_url": "https://www.jandgcommunities.com/village-square-apartments", "manager": "J+G Companies", "reason": RB},
 "Deerfield Commons Apartments": {"canonical_name": "Deerfield Commons", "website_url": "https://hi-deerfieldcommons.com/", "reason": RB},
 "Cross Winds Apartments": {"website_url": "https://www.crosswindslaf.com/", "reason": RB},
 "Georgetown South": {"reason": "over 4.5 km from campus, brought back by the Reddit corpus; its domain does not answer"},
 "Stonecrest Apartments": {"reason": "1901 Union St: 3 Reddit threads by students, county 40+ family parcel, Google listing; no own site"},
 "308 North Street": {"reason": "own site (furnished student rooms with meals, 9-month lease), Purdue directory and a Reddit thread"},
 "Trinity Flatts": {"reason": "404 N 6th St: named by a Reddit resident; county parcels '404 N 6TH ST (APTS)'; no first-party page found"},
 "Hemingway": {"reason": "422 Harrison St: named on Reddit; county 4-19 family parcel; Granite's page is down today (no open unit)"},
 "Park Place (230 Marstellar)": {"reason": "230 Marstellar St: named on Reddit; county 4-19 family parcel; Granite's page is down today (no open unit)"},
})
more("State Street Towers", "State St Towers"); more("Crossing at Chauncey Hill", "Crossing at Chauncey"); more("4UP", "4-up"); more("Lark West Lafayette", "Baywater", "Copper Beech")
more("The Muinzer Building", "Muinzer above Target"); more("Fuse Apartments", "Fuze"); more("VERVE West Lafayette", "Subtext Verve"); more("Conner Crossing", "The Porches"); more("Riverwyn on the Wabash", "Williamsburg")
more("Reserve at Madison Flatts", "Madison Flatts"); more("Wabash Village Apartments", "Ouabache Apartments"); more("Trinity Flatts", "Trinity Flats"); more("Shenandoah Properties", "Shenandoah Apartments")
more("Park Place (230 Marstellar)", "Granite Park Place"); more("River Walk Apartments", "RiverWalk Apartments"); more("EVER West Lafayette", "Subtext Verve 2")
# a manager's or brand's name is not an alias of one of its buildings
for _n, _x in {"Hi Vine Apartments": ["Weida Apartments", "Mayne Homes"], "North by Northwest": ["Granite Student Living", "Granite North by Notthwest Apartment"], "Crestview North": ["Crestview Apartments"], "Hub State Street": ["HUB On Campus"], "Conner Crossing": ['Conner Crossing Apartments -"The Porches"']}.items():
    more(_n); KEEP[_n]["aliases_remove"] = KEEP[_n].get("aliases_remove", []) + _x
more("The Ravine", "Timber Edge Estates", "The Ravine Apartment Homes")
# Elijah's answers 2026-12-15 (QUESTIONS 8) and names that sat on two buildings
more("Yeager Road Apartments", "Highland Court", "Highland Court Apartments", aliases_remove=["Community Rentals"], reason="Accurate Property Management's complex at 2339, 2345 and 2353 Yeager Rd. Also known as Highland Court, 2349 Yeager Rd (Elijah, 2026-12-15: same complex; one county parcel for the block)")
more("500 N River Road"); KEEP["500 N River Road"]["aliases_remove"] = ["River Manor"]          # the manager's listing says River Manor is 518
more("221 W Wood"); KEEP["221 W Wood"]["aliases_remove"] = ["Wood St. Apartments"]             # Google has it at 227
ALIAS = {"The High Land": "Yeager Road Apartments", "Highland Court Apartments": "Yeager Road Apartments", "Launch Apartments": "Riverwyn on the Wabash", "Apartment 1140,": "Riverwyn on the Wabash",
 "Peppermill": "Peppermill Village apartments", "The lodge, Nevada": "The Lodge on the Trail", "College Station at West Lafayette": "Alight West Lafayette",
 "WestRidge Flats - Building H": "WestRidge Flats", "Black bird farms": "Blackbird Farms", "Fowler Pointe Apartments": "Fowler Pointe"}
REJECT = {
 "Copper Gate": "income-restricted: its own site calls it low income housing", "Acorn Acres Apartments": "income-restricted: own site says income restrictions may apply and lists Section 8 plans (formerly Cambridge Estates)",
 "Aspire at Discovery Park": "stays out (Elijah, 2026-12-15); university-run: housing.purdue.edu says University Residences has acquired Aspire; the old leasing domain is parked",
 "Levee Plaza": "non_residential: retail plaza", "Boiler Up Blondie's Apt": "non_residential: bar", "Westminster Village": "senior living", "Westminster village": "senior living",
 "Friendship House Comm": "senior living", "Friendship House Community - North Campus": "senior living", "Rosewalk Village of Lafayette": "senior care", "LILA of Lafayette Apartments & Cottages": "55+ / senior living",
 "Men's Wearhouse": "non_residential: shop", "Teal Plaza": "non_residential: retail", "Jefferson Square Shopping Center": "non_residential: retail", "Krach Leadership Center": "university building",
 "Discovery Park District": "district name, not a building", "Trinitas Ventures": "developer office", "Tippecanoe County Courthouse": "non_residential",
 "Smalley Center - University Residences": "university office", "Woods Edge": "manufactured-home community 10 km out", "Country Villa Apartments": "stays out (Elijah, 2026-12-15); income-restricted (affordable-housing directory); no own site",
 "Arches Apartments": "stale Overture name at 201 S Salisbury; domain lapsed (for sale)", "234 Littleton Street": "house-scale: not an apartment parcel (under 4 units)", "408 W Stadium Ave": "duplex parcel (DLGF 520)",
 "Westridge Pointe": "20 N Salisbury pin: no first-party source; the Scholar Place site it links to is 2251 Sagamore Pkwy W (own row)",
 "Pearl Apartments": "no first-party source: the only page is a 2009 listing on a classifieds site", "8 Sagamore Village Estates": "manufactured-home lot",
 "Downtown Overlook": "single unit ad (136 N 6th St Apt 4); no building source", "Studio 835 Apartment": "single-building manager unit pages only (835 Main); no building page, Lafayette",
 "City Lofts": "pin only, no site or reviews", "Union place apartments": "pin only, no site", "Sandstone Apartments": "pin only, no site",
 "4-C Apartments": "pin only, no site", "8th St Commons": "pin only, no site", "Lafayette Indiana Estates": "single condo pin", "Enterprise Apartments": "pin only", "Elizabeth Square Appartments LLC": "pin only, no site",
 "Hidden View Apartments": "pin only, no site", "Lafayette Atelier": "pin only", "Westview Condo": "single condo pin", "Cumberland Apartment": "single unit pin", "South Street Apartments": "pin only, no site",
 "Felix Apartments": "pin only, no site", "Northfield Commons": "no page for the building on the manager's site; 3.3 km in Lafayette, no student evidence", "Godby": "Overture name only", "Salin Townhomes in Lafayette, Indiana": "small townhouse row, manager page says fully leased; under 5 units per building",
 "Creasy Springs Villas": "pin only", "Torchwood Condominiums": "owner condos, no rental source", "Smart Digs": "property_manager office", "Chauncey Construction-Chauncey Management-Chauncey Hill Apartments- C&S Excavating": "property_manager office",
 "Women's Lighthouse": "shelter", "Arbor House": "house split into four units (manager page): plex under 5 units", "Purdue BYX at The Fairway House": "fraternity house", "Pastor Paul Begley Residence": "personal pin", "Apartment": "personal 'apartment' pin, no name or source",
}
UNIV = re.compile(r"honors college|residence hall|first street towers|ur boiler|waldron (apartments|square)|414 russell|3rd and west|oakwood - 333|benchmark|hilltop apartments|hawkins|hall$", re.I)
COOP = re.compile(r"co-?operative|co-?op\b", re.I)
FARLF = re.compile(r"pheasant run|georgetown south|copper gate|snowy owl|twyckenham|reserve at madison|bradford place|ashley oaks|acorn acres|bay pointe|treece|amelia place|village square|briarwood|foxfire|h38|24 flats|shoshone|phoenix|37 flats|fairington|mccarty|deerfield|cross winds|precedent|whisper|harbor at|country charm|southern winds|sun villas|white pines|oakwood apartment|waterford court", re.I)
PERS = re.compile(r"^(calissa|troy|tamiah|jt house|ashton house|newman res|des new|nola house|mom.s condo|jacob|ria.s|phin|sunville|point west|blas$|1733 wind)", re.I)
UNITAD = re.compile(r"^\d+ .*(st|street|dr|ct|rd|road)\b|apt\.? ?[a-z0-9]|lafayette,? in|condos for sale", re.I)
out, bad, used = [], [], set()
for b in R:
    n = b["canonical_name"]; a = b.get("address") or ""
    r = {"original_name": n, "original_address": a}
    if n in M and any(s.startswith("manual") for s in b["sources"]):
        m = M[n]; r.update(status="KEEP", website_url=m["url"], reason=f"building page / listing of its manager ({m['manager'] or 'own site'}) at {m['address'].split(',')[0]}" + (f"; county apartment parcel {'/'.join(m['dlgf'])}" if set(m["dlgf"]) & {"401", "402", "403"} else ""))
        if m["manager"]: r["manager"] = m["manager"]
        if n in KEEP: used.add(n); r.update({k: v for k, v in KEEP[n].items()})
        if not m["url"]: r.pop("website_url", None)
    elif n.startswith("Raymer Historic"):
        r.update(dict(status="KEEP", **KEEP["Raymer Historic Apartments@1115"]) if a.startswith("1115") else dict(status="REJECT_PROPERTY_ROW", reason="another Raymer house pin; the manager's building page names only 401 N 9th and 1115 Brown"))
    elif n in ALIAS: r.update(status="ALIAS_TO", alias_to=ALIAS[n], reason="second name / pin of the same building")
    elif n == "Collegiate Comm": r.update(status="KEEP", **KEEP["Collegiate Communities"])
    elif n in KEEP and n in used: r.update(status="REJECT_PROPERTY_ROW", reason="duplicate row of the same building (other address or pin)")
    elif n in KEEP: used.add(n); r.update(dict({"status": "KEEP", "reason": OK}, **KEEP[n]))
    elif n in REJECT: r.update(status="REJECT_PROPERTY_ROW", reason=REJECT[n])
    elif COOP.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="stays out (Elijah, 2026-12-15). Purdue cooperative house: self-governed, joined through rush/recruitment with membership (like a Greek house), not open leasing")
    elif UNIV.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="run or master-leased by Purdue University Residences: contract only through the university, not a private lease")
    elif FARLF.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="Lafayette complex over 4.5 km from campus; not in Purdue's off-campus directory or Reddit corpus")
    elif PERS.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="personal pin, no rental source")
    elif UNITAD.search(n): r.update(status="REJECT_PROPERTY_ROW", reason="single house/unit ad of a broker or small manager, not a building")
    else: bad.append((n, a, b.get("website"), b["dist_campus_m"], b["sources"][:3])); continue
    out.append(r)
keepn = {r["original_name"] for r in out if r["status"] != "REJECT_PROPERTY_ROW"}
# apply_resolutions keys on the name alone: a rejected second row of a kept name is cut here, not there
final = [b for b in R for r in [next((x for x in out if x["original_name"] == b["canonical_name"] and x["original_address"] == (b.get("address") or "")), None)] if r and r["status"] != "REJECT_PROPERTY_ROW"]
(D / "roster_final.json").write_text(json.dumps(final, indent=1))
(D / "duplicate_rows_cut.json").write_text(json.dumps([r for r in out if r["status"] == "REJECT_PROPERTY_ROW" and r["original_name"] in keepn], indent=1, ensure_ascii=False))
out = [r for r in out if r["status"] != "REJECT_PROPERTY_ROW" or r["original_name"] not in keepn]
import sys as _s; _s.path.insert(0, str(D.parent.parent / "aggregator"))
from apply_resolutions import slugify as _slug
HOLD = json.load(open(D / "holds.json")); hit = set()      # step 11: slug -> why
for r in out:
    s_ = _slug(r.get("canonical_name") or r["original_name"])
    if r["status"] in ("KEEP", "ADD", "REVIEW") and s_ in HOLD: r["publish_hold"] = HOLD[s_]; hit.add(s_)
print("holds", len(hit), "not matched:", sorted(set(HOLD) - hit))
(D / "resolutions.json").write_text(json.dumps({"resolutions": out}, indent=1, ensure_ascii=False))
from collections import Counter
print(Counter(r["status"] for r in out)); print("KEEP names never matched:", [k for k in KEEP if k not in used and not k.startswith(("Raymer", "Collegiate"))])
for b in bad: print("UNDECIDED", b)
sys.exit(1 if bad else 0)
