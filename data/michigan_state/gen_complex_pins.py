"""Pins for complexes with a site of their own (DTN + others). -> complex_pins.json; --merge writes them, with the manager pins, into listing_config.json.
Read off the pages 2026-12-15. DTN's securecafe portal shows a bot check and is never used: maps (SightMap) or the layouts the page text names."""
import sys, json, re, hashlib; from pathlib import Path
D = Path(__file__).parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
from enrich_site import slugify
import refresh_listings; refresh_listings  # registers the extra readers
import listing_adapters as LA, listing_adapters_extra as X  # noqa
R = {slugify(b["canonical_name"]): b for b in json.load(open(D / "roster_enrich.json"))}; DOM = json.load(open(D / "cache/dtn_sightmaps.json")); S = {}
PP, TR = "per person", "text_rows"
def rows(url, pats, note="", basis="base", **k): return (TR, url, {k2: v for k2, v in dict(dict(fetch="auto", patterns=pats, note=note, price_basis=basis), **k).items() if v not in ("", None)})
P = r"\$ ?(?P<price>[\d,]+)"
# ---- DTN: SightMap
STRIP = r"\(?(?:rate )?per person(?: pricing| before utilities)?\)?"
SHARED = {"waterbury-place": "Waterbury Place", "the-hamptons": "The Hamptons", "berrytree": "Berrytree Apartments", "eden-roc-apartments": "Eden Roc", "river-park-apartments": "River Park"}
for e, o in DOM.items():
    for s in set(o["sites"]) | ({"berrytree"} if e == "r5v560dzpny" else set()):
        S[s] = ("sightmap_shared", R[s]["website"].split("?")[0].rstrip("/") + "/availability", {"embed": e, "strip": STRIP, "note": "whole apartment", **({"plan_match": SHARED[s]} if s in SHARED else {})})
# ---- DTN: layouts named in the page text, no rent on the site
LAY = {"haslett-arms-apartments": [2], "cedar-street-apartments": [4], "campus-view-apartments": [2, 3], "studio-house-apartments": [0, 1], "university-terrace": [1, 2, 3], "americana-apartments": [2, 3], "woodmere-apartments": [1, 2],
       "park-place-apartments": [3], "east-knolls": [1, 2], "delta-arms-apartments": [1, 2], "waters-edge-apartments": [1, 2], "west-village": [0, 1, 2], "beechwood-apartments": [2], "trowbridge-lofts-apartments": [0, 1, 2],
       "courtyard-flatlets-apartments": [0, 1], "oakridge-apartments": [1, 2], "the-linden": [2], "auburn-place": [0, 1, 2], "north-pointe-apartments": [0, 1, 2], "the-lodges": [0, 2], "the-pines": [2], "olde-farm-apartments": [0, 1, 2],
       "burnt-tree": [1, 2], "woodside-apartments": [1, 2], "stoneridge": [1, 2], "eastpoint-townlets": [0, 1, 2], "eastwind": [1, 2], "valley-forge": [1, 2], "300-grand": [2], "beech-townhomes": [1, 2], "old-canton-apartments": [4], "albert-apartments": [2],
       "holiday-townhomes": [2], "cambria-townhomes": [2], "1016-chester": [2], "brookport-apartments": [1]}
W = {1: "(?:1|one)", 2: "(?:2|two)", 3: "(?:3|three)", 4: "(?:4|four)"}; NR = "DTN site names the layout, prints no rent"
def lay(beds):   # the bedroom sentence of the page, e.g. "studio, 1, or 2-bedroom floor plan"; other bed counts may stand between
    tail = r"(?:[ ,/&-]|and|or|one|two|three|four|[1-4])*?[ -]?bed(?:room)?s?\b"
    return [dict(pattern=(r"\bstudios?\b" if b == 0 else rf"(?<![$\d]){W[b]}\b{tail}") , name="Studio" if b == 0 else f"{b} Bedroom", label="Studio" if b == 0 else f"{b} Bedroom", beds=b, note=NR) for b in beds]
for s, beds in LAY.items():
    w = R[s]["website"].split("?")[0].rstrip("/"); S[s] = rows(w + {"holiday-townhomes": "/gallery", "cambria-townhomes": "/gallery"}.get(s, "/"), lay(beds), fetch="http")
for s in ("the-linden", "300-grand"): S[s][2]["patterns"][0]["baths"] = 2
SF = [dict(pattern=r"(?P<beds>\d) BED \| (?P<baths>\d) BATH \| (?P<sqft>[\d,]+) SF", label="{beds} Bedroom", note=NR)]
for s in ("ambassador-apartments", "okemos-village-apartments", "countryway-east-apartments", "1016-chester", "pine-lane"): S[s] = rows(R[s]["website"].split("?")[0].rstrip("/") + "/floorplans", SF, fetch="http")
S["1016-chester"] = rows("https://www.1016chesterapartments.com/floorplans", SF + lay([2]), fetch="http", urls=["https://www.1016chesterapartments.com/floorplans", "https://www.1016chesterapartments.com/"])
# DTN banners that name a sister building and its per-person rent
S["park-place-apartments"] = rows("https://www.liveriverwalkapartments.com/", [dict(pattern=r"Visit|Park Place! Explore spacious 3-bedroom apartments starting at just " + P + " per person", name="3 Bedroom", label="3 Bedroom", beds=3)], "per person (DTN banner for Park Place)", "advertised_from", fetch="http")
S["park-place-apartments"][2]["patterns"][0]["pattern"] = r"starts at Park Place! Explore spacious 3-bedroom apartments starting at just " + P + " per person"
S["park-place-apartments"][2]["fallback"] = dict(zip(("backend", "url", "params"), rows("https://www.liveparkplaceapartments.com/", lay([3]), fetch="http")))
S["trowbridge-lofts-apartments"] = rows("https://www.live300grandapartments.com/", [], "", "advertised_from", fetch="http", urls=["https://www.live300grandapartments.com/", "https://www.livetrowbridgelofts.com/"])
S["trowbridge-lofts-apartments"][2]["patterns"] = [dict(pattern=r"starts at Trowbridge Lofts! Explore spacious 2-bedroom apartments starting at just " + P + " per person", name="2 Bedroom", label="2 Bedroom", beds=2, note="per person (DTN banner for Trowbridge Lofts)")] + \
    [dict(pattern=r"With studio, 1, and 2-bedroom floor plans", name=n, label=n, beds=b, note=NR) for n, b in (("Studio", 0), ("1 Bedroom", 1))]
for _q in S["trowbridge-lofts-apartments"][2]["patterns"][1:]: _q["price_basis"] = "base"
# ---- Greystar's own property pages: the buildings' own sites show a bot check (double check, 2026-12-15)
for s, u in {"the-view-on-collins": "the-view-on-collins-apartments-lansing-mi/p_22326", "campus-village": "campus-village-e-lansing-east-lansing-mi/p_15734", "skyvue": "skyvue-lansing-mi/p_15717"}.items():
    S[s] = ("greystar_page", "https://www.greystar.com/" + u, {})
# ---- Morleigh Inc.: one page per property with a rent range and the unit types; the CMS record is dated (sitemap lastmod), all inside 12 months
MO = "https://www.morleighinc.com/properties-1/"; RG = r"Rent (?:Eastside of Lansing|Okemos) " + P + r" ?- ?\$?(?P<price_hi>[\d,]+)"
UT = r"Unit Types (?:[\w./ ]*?)?"
def mor(page, types, when, extra=None):
    """types: [(beds, baths, regex on the unit-type list, label)]. One type: the range is that type's rent. Several: the range stands on a property-wide row, the types have none."""
    n = f"manager's page, rent range edited {when}; whole apartment"
    one = len(types) == 1
    pats = [dict(pattern=RG, name=types[0][3] if one else "Property-wide (rent range)", label=types[0][3] if one else "Property-wide (rent range)", note=n, **(dict(beds=types[0][0], baths=types[0][1]) if one else {}))]
    if not one: pats += [dict(pattern=rx, name=l, label=l, beds=b, note="unit type on the manager's page; the rent range is for the whole property", **({"baths": ba} if ba else {})) for b, ba, rx, l in types]
    return rows(MO + page, pats + (extra or []), fetch="http")
B11, B21, B2T = (1, 1, r"1 BR / 1 Bath", "1 Bed / 1 Bath"), (2, 1, r"2 BR / 1 Bath", "2 Bed / 1 Bath"), (2, 1.5, r"2 BR / 1\.5 Bath", "2 Bed / 1.5 Bath")
S["madgrey-apartments"] = mor("madgrey-apartments", [B11, B21], "February 2026"); S["blue-spruce-apartments"] = mor("blue-spruce-apartments", [B11, B21], "February 2026")
S["mapletree-apartments"] = mor("mapletree-apartments", [B11, B21], "February 2026"); S["kimberly-house-apartments"] = mor("kimberly-house-apartments", [B21], "February 2026")
S["woodruff-house-apartments"] = mor("woodruff-house-apartments", [B21], "February 2026"); S["senate-place-apartments"] = mor("senate-place-apartments", [B11, B2T], "February 2026")
S["senate-place-ii-apartments"] = mor("senate-place-ii-apartments", [(2, 2, "", "2 Bed / 2 Bath")], "February 2026")
S["chief-okemos-circle-apartments"] = mor("chief-okemos-circle-apts.", [B2T, (2, 2, r"2 BR / 2 Bath", "2 Bed / 2 Bath")], "February 2026")
S["white-house-apartments"] = mor("white-house-apartments", [(0, None, r"including studio, 1-bedroom", "Studio"), (1, 1, r"1-bedroom/1-bath", "1 Bed / 1 Bath"), (4, None, r"rare 4-bedroom unit", "4 Bedroom")], "February 2026")
S["amber-square-apartments-townhomes"] = mor("amber-square-apartments", [(0, None, r"mix of studio", "Studio"), (1, None, r"mix of studio, one-bedroom", "1 Bedroom"), (2, None, r"two-bedroom apartment homes", "2 Bedroom")], "February 2026")
_a = S["amber-square-apartments-townhomes"][2]; _a["urls"] = [MO + "amber-square-apartments", MO + "amber-square-townhomes"]
_a["patterns"][0]["pattern"] = r"Downer Ave[^$]{0,60}" + RG
_c = S["chief-okemos-circle-apartments"][2]["patterns"][0]; _c.update(name="2 Bedroom (rent range)", label="2 Bedroom (rent range)", beds=2)   # both unit types have 2 bedrooms
_a["patterns"].insert(1, dict(pattern=r"Amber Square Townhomes [^$]{0,90}Rent Eastside of Lansing " + P + r" ?- ?\$?(?P<price_hi>[\d,]+)", name="2 Bed / 1 Bath Townhome", label="2 Bed / 1 Bath Townhome", beds=2, baths=1, note="manager's page, rent range edited February 2026; whole apartment"))
# ---- other complexes
AB = "https://www.liveabbot.com/floor-plans/"; FP = r"(?P<name>[\w×+./ ]{3,40}?) (?:\$[\d,]+ \$(?P<price>[\d,]+)/Installment|Call [Ff]or Pricing!?|Sold Out!) (?:(?P<beds>\d) Bedroom|Studio) / (?P<baths>[\d.]+) Bathroom / (?P<sqft>[\d,]+) sq"
PRE = r"(?:left!|LEFT!|Sold Out!|Left!|NEXT RATE \$[\d,]+|GONE!|PERKS!) "
S["the-abbot"] = rows(AB, [dict(pattern=PRE + FP)], "rent of the whole apartment", urls=[AB + x + "/" for x in "1x1 2x2 2x2-2 2x2-corner-shared 2x2-shared 2x2-shared-2 3x2 studio studio-2".split()])
HA = "https://www.liveathannah.com/floor-plans/"
S["hannah-lofts-and-townhomes"] = rows(HA, [dict(pattern=PRE + FP)], "call for pricing", urls=[HA + x + "/" for x in "studio 1-bed-1-bath 2-bed-2-bath 2-bed-2-bath-deluxe 2-bed-2-5-bath-townhome 3-bed-3-bath 3x3-5-townhome 4-bed-4-5-bath-townhome 4-bed-4-5-bath-townhome-deluxe 4-bed-4-bath-townhome-corner".split()])
S["hub-on-campus-east-lansing"] = ("sightmap", "https://huboncampus.com/east-lansing/floor-plans/", {"api_url": "https://sightmap.com/app/api/v1/jlw07ro9v2y/sightmaps/79736"})
S["gateway-lofts"] = ("sightmap", "https://www.gatewayloftslansing.com/apartments/mi/lansing/floor-plans", {"api_url": "https://sightmap.com/app/api/v1/r5v567xrpny/sightmaps/109259"})
S["red-cedar-flats"] = ("wp_entrata_json", "https://www.redcedarflats.com/", {"api_url": "https://www.redcedarflats.com/wp-json/theme/entrata/v1/floor-plans", "basis_bed_match": r"^[2-9] Bed.*\(Private\)"})
S["solo-msu"] = rows("http://www.solomsu.com/", [dict(pattern=r"Rental Rates " + P + r" per month", name="Studio", label="Studio", beds=0, baths=1)], "about 215 sq ft; trash, sewer, water, internet included")
S["the-lodges-of-east-lansing"] = rows("https://www.americancampus.com/student-apartments/mi/east-lansing/the-lodges-of-east-lansing/floor-plans",
    [dict(pattern=r"floorplan image\) (?P<name>(?:(?P<beds>\d) Bed|Studio)(?: - (?P<baths>[\d.]+) Bath)?[\w ]{0,14}?) (?:Empty heading )?" + P + r" Per Installment/Person")], "per person, per installment", "advertised_from", fetch="render")
S["the-quarters-east-lansing"] = rows("https://www.thequarterseastlansing.com/", [dict(pattern=r"\) Quarters - (?P<name>[A-F]\d?) - (?P<beds>\d) Bed / (?P<baths>[\d.]+) Bath — (?P<sqft>[\d,]+) sq")], fetch="render")
# the home page also says "Rates starting at $700!" without per person / per apartment: not used
S["the-cottages-east-lansing"] = rows("https://www.thequarterseastlansing.com/", [dict(pattern=r"\) Cottages - (?P<beds>\d) Bed / (?P<baths>[\d.]+) Bath — (?P<sqft>[\d,]+) sq", label="Cottage {beds} Bedroom")], "site prints no Cottages rent", fetch="render")
RK = [dict(pattern=r"(?P<name>(?:\dBR|Studio)/[\d.]+BA(?: – [\w ]+?)*) (?:(?P<beds>\d) bd|Studio) \| (?P<baths>[\d.]+) bth \| (?P<sqft>[\d,]+) sqft Rent " + P)]
S["the-rocks"] = rows("https://therocksatmsu.com/floor-plans/", RK, PP, fetch="render"); S["25-east"] = rows("https://live25east.com/floor-plans/", RK, PP, fetch="render")
CH = [dict(pattern=r"(?P<beds>\d) ?bd / (?P<baths>\d) ?ba (?:APPLY NOW )?ROOM TYPE \* (?P<name>Private|Standard|Shared) RENT " + P + r"(?: - \$(?P<price_hi>[\d,]+))? DEPOSIT \S+ SQ\.FT (?P<sqft>[\d,]+)", label="{beds} Bed / {baths} Bath, {name}, {sqft} sq ft")]
for s, u in (("the-club-at-chandler-crossings", "https://www.clubatchandler.com/floorplans"), ("the-landings-at-chandler-crossings", "https://www.landingsatchandler.com/floorplans"), ("the-village-at-chandler-crossings", "https://www.villageatchandler.com/floorplans")):
    S[s] = rows(u, CH, "per person (price of a bedroom by room type)", fetch="render")
S["landmark-on-grand-river"] = rows("https://www.landmarkongrandriver.com/", [dict(pattern=r"Studios S (?P<baths>\d) [\d-]+ SQFT\. From " + P, name="Studio", beds=0), dict(pattern=r"(?P<name>(?P<beds>\d) Bedroom) \d (?P<baths>\d)(?:-\d)? [\d-]+ SQFT\. From " + P)], PP, "advertised_from", need="SQFT")
for s, rx, u in (("victory-on-abbot", r"635 Abbot", "msu-student-apartments-abbot"), ("victory-on-burcham", r"7\d\d Burcham", "msu-off-campus-student-housing-burcham"), ("victory-studios", r"129 Burcham", "off-campus-student-housing-near-msu")):
    S[s] = ("cg_synergy_match", f"https://victoryeastlansing.com/{u}/", {"domain": "victoryeastlansing.com", "name_match": rx, "note": PP if s != "victory-studios" else ""})
KN = [dict(pattern=r"(?:add|Apartments?|Units?|-\d{4}) (?P<name>(?:Unit \w|\d Bed(?:room)?(?: \d Bath| Townhome)?)) (?:(?P<beds>\d) Beds?|Studio) (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) Sq\.Ft (?:(?:From )?" + P + r"(?: - \$(?P<price_hi>[\d,]+))?|(?:Please )?Call)")]
S["midtown-apartments"] = rows("https://www.midtownlansing.com/apartments/mi/lansing/floor-plans", KN, basis="advertised_from", fetch="render"); S["beaumont"] = rows("https://www.beaumontliving.com/apartments/mi/east-lansing/floor-plans", KN, basis="advertised_from", fetch="render")
S["okemos-station-apartments"] = rows("https://www.okemosstationapartments.com/apartments/mi/okemos/floor-plans", KN, basis="advertised_from", fetch="render")
S["block-36"] = rows("https://www.block-36.com/floorplans", [dict(pattern=r"4 Bedroom 4 Bathroom - " + P, name="4 Bedroom / 4 Bath", beds=4, baths=4)], PP)
A247 = [dict(pattern=r"(?:Floor plans at [\w ]{3,30}?(?: Apartments| Flats)|now|Waitlist|View Details) (?P<name>[\w. ]{2,30}?) (?:(?P<beds>\d) Bedrooms?|Studio) · (?P<baths>[\d.]+) Baths? · (?P<sqft>[\d,]+) sq ft ·(?: (?:Starting at )?" + P + r"/month ·)?")]
for s, u in (("hull-flats", "https://www.hullflats.com"), ("the-uptowne-apartments", "https://www.theuptowneapartments.com"), ("college-towne-apartments", "https://www.collegetowneapartments.com"), ("towne-square-apartments", "https://www.townesquareapartments.com")): S[s] = rows(u + "/floorplans/", A247, basis="advertised_from", need="sq ft")
S["hunters-ridge-apartments-townhomes"] = rows("https://huntersridgeapts.com/floor-plans/", [dict(pattern=r"(?:Left|Available|img: [^)]*\)\)) (?P<name>[A-Z]\w+ \(\w+\)) (?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath \| (?P<sqft>[\d,]+) Sq\. Ft\. (?:Starting at " + P + ")?")], basis="advertised_from")
S["club-meridian-apartments"] = rows("https://www.liveatclubmeridian.com/floorplans/", [dict(pattern=r"View Floorplan (?P<name>[A-Z][\w ]+? Suite) (?P<beds>\d) bed (?P<baths>[\d.]+) bath (?P<sqft>[\d,]+) sq\. ft\. (?:Starting at " + P + r"|Join Waitlist)")], basis="advertised_from", need="Suite")
S["university-edge"] = rows("https://university-edge.com/rates-floorplans/", [dict(pattern=r"\) (?P<name>(?P<beds>\d) Bedroom, (?P<baths>\d) Bath(?: [A-Z]+)?)\* \d Bed \d Bath \$ ?(?P<price>[\d,]+) per installment")], "per person, per installment", need="per installment")
S["authentix-okemos"] = ("sightmap", "https://www.authentixapartments.com/apartments/mi/okemos/authentix-okemos/floor-plans", {"api_url": "https://sightmap.com/app/api/v1/10pd46n7p2z/sightmaps/65472"})
auto = {p["property_name"]: p for p in json.load(open(D / "listing_config.json"))["properties"]}
for s in ("arrowtree-apartments", "timber-lake-apartments", "stonehedge-apartments", "lakeview-apartments"):
    p = auto[R[s]["canonical_name"]]; S[s] = (p["backend"], p["url"], p["params"])
OLD = "rent on the page is from %s and is not used; ask the manager"   # no live feed behind it
S["kimberly-square-apartments"] = rows("http://redoakmanagement.com/property/kimberly-square-apartments/", [dict(pattern=r"Two Bedroom 2 Bedrooms (?P<baths>[\d.]+) Bathrooms ", name="2 Bedroom", beds=2)], OLD % "September 2025")
S["lake-of-the-hills-apartments"] = rows("https://choiceproperties.com/community/Lake-of-the-Hills/floor-plans/", [dict(pattern=r"offers one and two-bedroom apartment homes", name="1 Bedroom", beds=1), dict(pattern=r"one and two-bedroom apartment homes", name="2 Bedroom", beds=2), dict(pattern=r"three bedroom townhomes", name="3 Bedroom Townhome", beds=3)], "the page prints one undated range for the whole property and lists no open unit; not used; ask the manager")
CM = "https://www.collegemanor.info/"; CN = "whole apartment, 12 payments, all utilities paid; rent page last edited 11 Nov 2026"
S["college-manor"] = rows(CM + "onebedrms", [dict(pattern=r"Regular 1 Bedroom (?P<price>\d{3,4}) ", name="1 Bedroom", beds=1), dict(pattern=r"LARGE 1 Bedroom (?P<price>\d{3,4}) ", name="Large 1 Bedroom", beds=1), dict(pattern=r"mid-size studio apartment (?P<price>\d{3,4}) ", name="Mid-size studio", beds=0),
    dict(pattern=r"Large-size studios (?P<price>\d{3,4}) ", name="Large studio", beds=0), dict(pattern=r"payments of (?P<price>\d{3}) EFFICIENCY", name="Efficiency (one person)", beds=0), dict(pattern=r"Priced at (?P<price>\d{4}) Flat Rate", name="2 Bedroom", beds=2)], CN, urls=[CM + x for x in ("onebedrms", "the-country-annex", "the-woodhouse", "2-bedroom-apartment")])
CB = "https://www.cuddebackrealestate.com/properties/apartments/"
S["711-burcham"] = rows(CB + "apt1.html", [dict(pattern=r"1 Bed / 1 Bath (?P<name>Garden|Balcony) Level - \$(?P<price>[\d,]+) per month", label="1 Bedroom, {name} Level", beds=1, baths=1)], "whole apartment, one resident (second resident +$200); heat, water, internet, trash paid; leasing 2027-28")
S["125-kenberry"] = rows(CB + "apt2.html", [dict(pattern=r"1 Bed / 1Bath - (?P<name>upper|garden) levels? - \$(?P<price>[\d,]+) per month", label="1 Bedroom, {name} level", beds=1, baths=1), dict(pattern=r"3 Bed / (?P<baths>[\d.]+) Bath - \$(?P<price>[\d,]+) per month", label="3 Bedroom / {baths} Bath", beds=3)], "whole apartment; heat, water, internet, trash paid; 2027-28 rate")
S["woodmar-apartments"] = rows("https://www.bgcommunities.com/rental-communities/woodmar", [dict(pattern=r"(?P<name>(?P<beds>\d) Bedroom (?:Flat|Townhouse)) - (?P<sqft>\d{3,4}) sq ft", baths=1)], "call for current rates")
S["andrea-hills-apartments"] = rows("http://andreahillsapartments.com/", [dict(pattern=r"One and two bedroom apartments", name=f"{n} Bedroom", label=f"{n} Bedroom", beds=n) for n in (1, 2)], "site prints no rent", fetch="http")
S["masonic-temple-apartments"] = rows("https://masonictempleapts.com/apartments/", [dict(pattern=r"Unit (?P<name>\w+) (?:\d Bedroom )?(?P<st>Available|Unavailable) for 2027 ?- ?2028(?: - Already Leased)? Bed/Bath: (?P<beds>\d)BD/(?P<baths>\d)BA", label="Unit {name} ({st} 2027-28)")], "site prints no rent")
# ---- added by the Reddit pass
S["knob-hill-apartments"] = ("sightmap_shared", "https://www.knobhillapartments.com/availability", {"embed": "r5v56jympny", "plan_match": r"^(?!TEMP)", "note": "whole apartment"})
S["campus-hill-apartments"][2]["plan_match"] = r"^(?!TEMP)"
PR = [dict(pattern=r"floor plan\) (?P<name>[A-Z][\w ]+?) (?P<beds>\d) bed · (?P<baths>[\d.]+) bath · (?P<sqft>[\d,]+) sq ft From " + P)]   # Princeton Management
for s in ("cedar-creek-apartments", "fountain-place-apartments"): S[s] = rows(f"https://princetonmanagement.com/communities/{s}/", PR, basis="advertised_from")
S["peppertree-park-townhomes"] = rows("https://www.bgcommunities.com/rental-communities/peppertree-park", [dict(pattern=r"(?P<beds>\d) Bedroom Townhouse - (?P<sqft>\d{3,4}) Sq Ft", label="{beds} Bedroom Townhouse", baths=1.5)], "call for current rates")
GP = [dict(pattern=r"(?:add|Apartments?) (?P<name>\w[\w, ]*?(?: \(\d+ Sq Ft\))?) " + b + r" (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) Sq\.Ft " + t, **k, **q) for b, k in ((r"(?P<beds>\d) Beds?", {}), ("Studio", {"beds": 0}))
      for t, q in ((r"(?:Starting at: |From )?" + P + r"(?: - \$(?P<price_hi>[\d,]+))?", {}), (r"(?=View|Call|Please)", {"price_basis": "base"}))]
S["prudden-place"] = rows("https://www.pruddenplace.com/apartments/mi/lansing/floor-plans", GP, basis="advertised_from", fetch="render"); S["marketplace-apartments"] = rows("https://www.marketplacelansing.com/apartments/mi/lansing/floor-plans", GP, basis="advertised_from", fetch="render")
S["montgomery-court-apartments"] = rows("https://www.montgomerycourtaptsmi.com/", [dict(pattern=r"private-entry, single-level one- and two-bedroom apartments", name=f"{n} Bedroom", label=f"{n} Bedroom", beds=n) for n in (1, 2)], "site shows an undated $750-$1000 range and no available unit; ask the manager", fetch="render")
def split_unpriced(pats):   # advertised_from needs a figure: a line without one goes through a second pattern with basis base
    out = []
    for q in pats:
        m = None
        for a, b in ((r"(?:(?:From )?" + P + r"(?: - \$(?P<price_hi>[\d,]+))?|(?:Please )?Call)", (r"(?:From )?" + P + r"(?: - \$(?P<price_hi>[\d,]+))?", "(?:Please )?Call")),
                     (r"(?: (?:Starting at )?" + P + r"/month ·)?", (r" (?:Starting at )?" + P + r"/month ·", r"(?! (?:Starting at )?\$)")), (r"(?:Starting at " + P + r"|Join Waitlist)", (r"Starting at " + P, "Join Waitlist")),
                     (r"(?:Starting at " + P + ")?", ("Starting at " + P, "(?!Starting at)"))):
            if a in q["pattern"]: out += [dict(q, pattern=q["pattern"].replace(a, b[0])), dict(q, pattern=q["pattern"].replace(a, b[1]), price_basis="base")]; m = 1; break
        if not m: out.append(q)
    return out
def studios(pats):   # a plan called "Studio D" has no bed figure on the page: its own pattern, beds 0
    out = []
    for q in pats:
        for a in (r"(?:(?P<beds>\d) Bed|Studio)", r"(?:(?P<beds>\d) Bedroom|Studio)", r"(?:(?P<beds>\d) Bedrooms?|Studio)", r"(?:(?P<beds>\d) Beds?|Studio)"):
            if a in q["pattern"]: out += [dict(q, pattern=q["pattern"].replace(a, a[3:-8])), dict(q, pattern=q["pattern"].replace(a, "Studio"), beds=0)]; break
        else: out.append(q)
    return out
for _s in ("the-lodges-of-east-lansing", "the-abbot", "hannah-lofts-and-townhomes"): S[_s][2]["patterns"] = studios(S[_s][2]["patterns"])
for _s in ("midtown-apartments", "beaumont", "okemos-station-apartments", "hull-flats", "the-uptowne-apartments", "college-towne-apartments", "towne-square-apartments", "hunters-ridge-apartments-townhomes", "club-meridian-apartments"):
    S[_s][2]["patterns"] = studios(split_unpriced(S[_s][2]["patterns"]))
def pin(s, backend, url, params):
    b = R[s]; return dict(objectID=b["id"] if "id" in b else s, property_name=b["canonical_name"], address=b.get("address") or "", building_type=b.get("building_type") or "apartment", backend=backend, url=url, params=params,
        extractor_type="dom" if backend in LA.DOM_BACKENDS else "http", source_type="first_party_site", locked=True, locked_from="michigan_state_complex_pins_2026-12-15", detected_at="2026-12-15",
        source_id="src_" + hashlib.sha1(json.dumps([backend, url, {k: v for k, v in params.items() if k != "location_filter"}], sort_keys=True).encode()).hexdigest()[:8])
if __name__ == "__main__":
    out = [pin(s, *v) for s, v in S.items()]; json.dump(out, open(D / "complex_pins.json", "w"), indent=1); print(len(out), "complex pins; no pin:", [s for s in R if s not in S and R[s]["canonical_name"] not in {p["property_name"] for p in json.load(open(D / "manager_pins.json"))}])
    if "--merge" in sys.argv:
        f = D / "listing_config.json"; c = json.load(open(f)); mg = json.load(open(D / "manager_pins.json")); names = {b["canonical_name"] for b in R.values()}
        c["properties"] = [p for p in mg + out if p["property_name"] in names]; json.dump(c, open(f, "w"), indent=1)
        ids = [p["objectID"] for p in c["properties"]]; print("config", len(ids), "dups", len(ids) - len(set(ids)), "locked", sum(p["locked"] for p in c["properties"]))
