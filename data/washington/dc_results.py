"""double_check_results.json from what was really done: prices and layouts in the latest units file, feeds read, refused sites, logged searches.
A building whose search steps are not all done stays not_searched with its notes. steps_done lists a step only when all of it was done."""
import json, glob, collections
from pathlib import Path
from urllib.parse import urlparse
D = Path(__file__).resolve().parent; J = lambda p: json.loads((D / p).read_text())
U = json.loads(Path(sorted(glob.glob(str(D / "out/units_2026-*.json")))[-1]).read_text()); C = {p["objectID"]: p for p in J("listing_config.json")["properties"]}; S = J("dc_searches.json"); BL = J("blocked_hosts.json")
B = {b["objectID"]: b for b in J("out/buildings.json")}; todo = {x["objectID"]: x for x in J("cache/double_check_first.json") + J("double_check.json")}
UU = collections.defaultdict(list)
for u in U: UU[u["property_objectID"]].append(u)
SCAN = {   # 12-16 missed-rent scan: what the live page shows a visitor
 "upstairs-downstairs": "live feed has two ads (whole apartment $5,100, room $875) under 4542 18th Ave NE; the ad text gives 4538 18th, so they are this building's",
 "juno-studios": "manager's own page prints $899-$1,286; the live ads of its four Seattle sister buildings fall inside their printed ranges; no open unit today",
 "alta-studios": "manager's own page prints $944-$2,500; the live ads of its four Seattle sister buildings fall inside their printed ranges; no open unit today",
 "russell-hall-apartments": "own table shows visitors one unit: 603, studio, $1,825, available since 10/21/26. The other four units are inside HTML comments and are not used",
 "identity-seattle-building-d": "old Identity site: lease term 2017-18, address 4106 12th Ave NE (now NORA). Not current, not this address. Probably NORA's second building; NORA's own site does not say so",
 "mondrian-apartments": "the vacancy table was on the next page of the manager's site (M and J Apartments)", "koru-court-apartments": "the vacancy table was on L and P Apartments' page; this building's own table is empty", "davidson-apartments": "the vacancy table was on Huang Apartments' page",
 "savanna-apartments": "all prices are inside HTML comments; visitors see none", "thirty-one-apartments": "prices are other Tripalink buildings under 'You may also like'; this building shows no rent",
 "university-park-apartments-on-the-ave": "$1,255 and $1,530 are The Dolphin's units (priced there); every University Park plan says no units available", "bradford-house": "prices belong to Hamilton Court and other houses of the owner; this page prints none",
 "handel": "ads are other buildings of the manager (838 NE 69th is Pladhus)", "outrigger-apartments": "manager's whole list; no ad at 5515 15th Ave NE", "4718-apartments": "manager's whole list; no ad at 4718 11th Ave NE", "husky-urban-living": "Tripalink page says 'This property is no longer available for rent'; prices are other buildings",
 "washington-square-apartments": "own price table ($2,000-$2,900) is based on 'vacancy on September 3rd'; page last changed Jan 27, 2026. Not proven current", "brooklyn-plaza-apartments": "own price table ($2,100-$3,100, different from Washington Square's) is based on 'vacancy on September 3rd'; page last changed Jan 27, 2026. Not proven current",
 "u-place-urban-apartments-by-sweetome": "own monthly rents ($1,400-$3,600) are dated 'available from 11/01/2025', over a year old", "4536-apartments": "own pricing page prints a $1,000 studio, all utilities included, but no date (footer 2025). Not proven current",
 "badger-apartments": "Coho's $1,300 is a listing from about 6 years ago; the manager is now Fulcrum", "blue-lake-apartments": "Coho's $1,450 is a listing from about 6 years ago; the manager is now Fulcrum"}
# 12-16 search turn: every step of the brief done (searched by name and address, manager's own site, floor plan page and portal read today)
_SITE = """White House Apartments|North Court Apartments|Rowan Apartments|Allegro Apartments|Meridian Terrace Apartments|Barclay Apartments|Escolier|Acton Apartments|North Towne Manor|STB Apartments|Davidson Apartments|Tanya Lynn Apartments|Nors|Shannon Apartments 7th Ave|47+7 Apartments|The Maverick|Villa Camini|Village Vista|Norman Arms Apartments|Mondrian Apartments|The Courtyard|Handel|Avenue Apartments|The Chesapeake Apartments at Greenlake|Barbi Apartments|Outrigger Apartments|4718 Apartments|Wallingford Garden Apartments|Court Lee|Park Ravenna|Adria Northstar Apartments|Bayview West|Husky Urban Living|Koru Court Apartments|Ravenna Park Vista Apartments|University Cliff Apartments|Roost on Roosevelt|Kale Studios|Bradford House|Silver Apartments|Roberta Carol Apartments|5241 15th Ave Apartments""".split("|")
_KNOWN = ["Galbraith Apartments", "Normandy Apartments", "Levere Apartments"]; _NONE = ["4059 8th Ave NE", "Varsity Treehouse Apartments", "Monarch Apartments"]
EARNED = {n: "manager_known_no_rent" for n in _SITE + _KNOWN} | {n: "not_found" for n in _NONE}
BLOCKED = {n + " Apartments": "www.udistrict.apartments (present manager Fulcrum); Tripalink says it no longer rents the building" for n in ("Cedar", "Dry Creek", "Echo", "Alder", "Badger", "Forde", "Goss", "Blue Lake")} | {"1113 NE 42nd St": "42streetapartment.com", "Vista Apartments": "nordicrealestate.prospectportal.com", "Twin Oaks Apartments": "mytwinoakshome.com", "Roosevelt Station Apartments": "bonavistamgmt.securecafe.com (its floor plans; the rest of its own site was read)"}
SCAN.update({"nors": "the manager's page is gone (404); its own property search, opened through the site's menu, has no Nors; its live feed has no unit here",
 "bradford-house": "the owner's old site uwhousing.net is closed and sends visitors to Green Lightning; that manager's live feed has no unit at 4720 17th Ave NE",
 "kale-studios": "manager's public rental page (Metrostructure) says there are no available rentals", "galbraith-apartments": "Casal Properties still has a page for the building, without rents; its rental page lists one unit, in another building",
 "strada-67-apartments": "the site westseattleapts.com does not load", "casa-del-rey-apartments": "two managers have pages called Casa del Rey: Casal's is 609 Thomas St, another building; Northwest Apartments' link is dead"})
# 12-16 own_site_rent_scan leads, all read; none is a current rent of the building
def _more(i, x): SCAN[i] = SCAN[i] + "; " + x if i in SCAN else x
for _i, _x in {"dxu-apartments": "Knock feed (its own property record) returns no units and no layouts; its Buildium portal is a login page; the FAQ says $950 to $1,850 but was last changed Apr 2024, so not current; Fall 2027 is a waitlist",
 "prexy-apartments": "Buildium portal is a login page; its availability link goes to a listing site; the application portal needs an account", "burke-and-union-apartments": "InCity's live feed has 44 ads, none at 4516 Union Bay Pl NE (4600 is Spur)",
 "helene-apartments": "its vacancy page shows no unit; Pacific View's live feed is empty", "villa-camini": "Fathom's live feed has 98 ads, none at 1205 NE 42nd St", "rowan-apartments": "Infinity's live list for this building is empty",
 "roost-on-roosevelt": "Infinity's live feed has 21 ads, none at 5612 Roosevelt Way NE", "roost-on-57th": "Infinity's live list for this building is empty",
 "university-park-apartments-on-the-ave": "read again after the rent scan: same result"}.items(): _more(_i, _x)
# 12-16 second search turn. manager known: searched by name and address, manager's live list, site and portal read today. not_found: owner or manager company searched too
EARNED |= {n: "manager_known_no_rent" for n in """Ponderay|Sagamore Building|Kennedy Manor|University View Apartments (5236 22nd Ave NE)|University View Apartments|7101 Roosevelt Way NE|Montlake House Apartments|Sandsprings|Ravenna Place|4046 8th Ave NE|Zodiac Apartments|Village Green Apartments|Camden Apartments|Shuksan Apartment|Robertson Apartments|5307 Ravenna Pl NE|5235 17th Ave NE|Collegiate Court (5256 11th Ave NE)|Laurel Apartments|Roost on 57th|52nd Street Apartments|Coda Apartments|Strada 67 Apartments|4536 Apartments|4731 12th Ave NE|Hilltop Apartments|Avalon Apartments""".split("|")}
EARNED |= {n: "not_found" for n in ("Jackson Building", "2907 NE 52nd St", "Catherine Court", "University Way Apartments (4750 University Way NE)", "Casa Del Rey Apartments", "Trailwood Apartments")}
BLOCKED |= {"Husky Court": "www.nordicinv.com and nordicrealestate.prospectportal.com (present manager Nordic); its open AppFolio list is empty today", "Blakeley Commons": "a current rent for one condo is public on windermere-pm.com, whose terms ban copying (no bot check there); not used"}
# step 4 not finished: the licence contact is a private person, or there is none, and private persons are not searched by name
OWNER = """Willet Apartments|1009 NE 56th St|4523 8th Ave NE|5612 University Way NE|4234 University Way NE|2221 NE 46th St|University Court Apartments on 15th|University Park Apartments on 15th|Bucklin Apartments|4541 Brooklyn Ave NE|Penthouse Apartments|University Way Apartments (5620 University Way NE)|La Paz Apartments|Totem Apartments|Hearthstone Apartments|5608 University Way NE|5037 Brooklyn Ave NE|Weedin Place Apartments|Fairlane Apartments|Ravenna Cottages""".split("|")
out = []
for i, t in todo.items():
    b = B.get(i)
    if not b: continue
    s = S.get(t["name"], {}); c = C.get(i); rows = UU[i]; pr = [u for u in rows if u.get("price_min") is not None]; ly = [u for u in rows if not (u.get("name") or "(").startswith("(")]
    site = b.get("website_url"); h = b.get("publish_hold") or ""; notes = list(s.get("notes", [])); steps = []
    if pr: v = "priced_source"
    elif ly: v = "layouts_only"
    elif i in ("u-place-urban-apartments-by-sweetome", "identity-seattle-building-d"): v = "identity_question"
    elif site and urlparse(site).netloc in BL: v = "blocked"; notes.append("own site shows automated visits a check; not read past it")
    else:
        v = "not_searched"
        if c: notes.append("manager's live feed read 2026-12-16: no unit at this address today; the other search steps are not all done")
        elif site: notes.append("own or manager page read 2026-12-16: no rent and no layout; not searched further by name and address")
        elif not s: notes.append("no web search left when its turn came")
    if not pr and not ly and t["name"] in BLOCKED: v = "blocked"; notes = [x.replace("; the other search steps are not all done", "") for x in notes]; notes.append(("" if "terms ban" in BLOCKED[t["name"]] else "shows automated visits a check, not read past it: ") + BLOCKED[t["name"]])
    elif v == "not_searched" and t["name"] in EARNED: v = EARNED[t["name"]]; steps = [1, 2, 3, 4]; notes = [x.replace("; the other search steps are not all done", "").replace("; not searched further by name and address", "") for x in notes]
    elif v == "not_searched" and t["name"] in OWNER: steps = [1, 2, 3]; notes.append("searched by name, address and other names; step 4 not finished: no manager or owner company is known, the licence contact is a private owner or missing, and private persons are not searched by name")
    if i in SCAN: notes.append("live page read again 2026-12-16: " + SCAN[i])
    out.append({"objectID": i, "name": t["name"], "verdict": v, "url": (c or {}).get("url") or site, "source_type": "manager" if c and "appfolio" in c["url"] else "own_site" if c or site else None, "platform": (c or {}).get("backend"), "address_on_source": b["address"] if pr or ly else None,
        "price_samples": [u["price_min"] for u in pr[:3]], "per": (pr[0].get("rent_basis") if pr else None), "unit_count": b.get("units_est"), "manager": b.get("management_company"), "new_name": None, "how_to_read": "pinned in listing_config.json" if c else None, "searched": bool(s), "notes": "; ".join(notes), "steps_done": steps, "searches": s.get("searches", [])})
(D / "double_check_results.json").write_text(json.dumps(out, indent=1)); print(len(out), collections.Counter(x["verdict"] for x in out))
n = [x for x in out if x["verdict"] == "not_searched"]; print("not_searched:", len(n), "| feed read", sum("live feed" in x["notes"] for x in n), "| page without rent", sum("own or manager page" in x["notes"] for x in n), "| some searches, steps incomplete", sum(bool(x["searches"]) for x in n), "| no search at all", sum(not x["searches"] for x in n))
