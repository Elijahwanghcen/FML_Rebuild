"""Hand-written rent pins for NYU. source env.sh first. test: python3 pins.py test [name-substring]; write: python3 pins.py apply"""
import hashlib, json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
from enrich_site import slugify
DAY = "2026-12-15"; P = []
def pin(name, backend, url, params, note, source_type="official_site", extractor="http"):
    P.append(dict(name=name, backend=backend, url=url, params=params, note=note, source_type=source_type, extractor_type=extractor))
def T(name, url, pats, why, basis="listed_unit", **k):   # text_rows; pats = regex | [regex | dict]
    pats = [x if isinstance(x, dict) else {"pattern": x, "beds": "0"} for x in (pats if isinstance(pats, list) else [pats])]
    pin(name, "text_rows", url, {"patterns": pats, "price_basis": basis, **k}, why)
C = {x["name"]: x for x in json.loads((D / "cand_manual.json").read_text())}
def of(*hosts): return [(n, x["url"], x) for n, x in C.items() if any(h in (x["url"] or "") for h in hosts)]
EMPTY = "page loaded; no apartment of this building is listed today"
M = r"(?P<price>[\d,]+)"
for n, u, x in of("equityapartments.com"):
    T(n, u, r"\$" + M + r" \d+ mo (?P<beds>\d) Beds? / (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) sq\.ft\. / (?P<fl>Floor \w+) Available [\d/]+(?:(?!\$|\(img).)*\(img: (?P<name>[^)]+)\)", "Equity Residential building page, one row per available apartment", empty_label=EMPTY)
    P[-1]["params"]["patterns"][0]["label"] = "{name} - {fl}"
for n, u, x in of("avaloncommunities.com"):
    T(n, u, r"(?P<name>\d{3}-\w+) A(?:valon|VA)[\w ]*? (?:(?P<beds>\d) beds?|Studio) • (?P<baths>[\d.]+) baths? • (?P<sqft>[\d,]+) sqft (?:(?!Base rent|View Details).)*Base rent starting at \$ ?" + M, "AvalonBay community page, one row per available apartment, base rent", empty_label=EMPTY)
for n, u, x in of("tfc.com"):
    T(n, u, r"\$" + M + r" (?:(?!\$|\(img).){0,60}?(?:(?P<beds>\d) Bed|Studio), (?P<baths>[\d.]+) Bath (?P<name>[\w. -]+? #\w+)", "TF Cornerstone building page, available apartments", fetch="render", empty_label=EMPTY)
for n, u, x in of("stonehengenyc.com"):
    num = x["address"].split(" ")[0]
    T(n, u, r"(?P<name>\w+) " + num + r" (?:(?!\b" + num + r"\b)[\w -]){4,40}? (?:\(img: Bed Icon\) )?(?:(?P<beds>\d) Bedroom|Studio) (?:\(img: Bath Icon\) )?(?P<baths>[\d.]+) BA (?:\(img: Selection Icon\) )?(?:(?P<sqft>[\d,]+) ft²)? ?(?:false|true)? ?\$?" + M + " Rent", "Stonehenge building page, available apartments", empty_label=EMPTY)
for n, u, x in of("relatedrentals.com"):
    T(n, u, re.escape(n) + r" [A-Z][\w/& -]{3,30}? (?P<name>(?:(?:(?:Corner|Junior|Furnished|Alcove|Convertible|Penthouse|Loft|Large|Duplex|Terrace) )*(?:(?P<beds>\d)(?:\.5)? Bedrooms?(?: \+ Den)?|Studio)), (?P<baths>[\d.]+) Baths?(?:, \w+)?) Price: " + M + " Available", "Related building page, available apartments", empty_label=EMPTY)
for n, u, x in of("udr.com"): pin(n, "udr_floorplans", u.rstrip("/") + "/apartments-pricing/", {}, "UDR community pricing page, units with their lowest rent")
from urllib.parse import quote
for n, u, x in of("glenwoodnyc.com"):
    T(n, "https://www.glenwoodnyc.com/search-result/?bedroom=-1&nhood=Downtown&building=" + quote(n), re.escape(n) + r" (?P<name>ID: \d+) Bedrooms (?P<beds>\d) Bathrooms (?P<baths>[\d.]+) (?:Video \d+ )?Monthly Price \$" + M, "Glenwood apartment search, rows of this building", empty_label=EMPTY)
TT = {"300 Ashland": "300 Ashland(?: Place)?", "25 Washington Street": "25 Washington(?: Street)?", "30 Washington Street": "30 Washington(?: Street)?", "65 Washington Street": "65 Washington(?: Street)?", "81 Washington Street": "81 Washington(?: Street)?", "60 Water": "60 Water(?: Street)?", "125 Court Street": "125 Court(?: Street)?"}
for n, u, x in of("twotreesny.com"):
    T(n, "https://www.twotreesny.com/availabilities/apartments", r"\) " + TT[n] + r" Apartments (?P<lay>(?:(?P<beds>\d) Bedroom|Studio)[^,#]{0,25}), (?P<baths>[\d.]+) Bath (?P<name>#\w+) \| \$" + M, "Two Trees availabilities page, apartments of this building", fetch="render", empty_label=EMPTY)
for n, u, x in of("dermotcompany.com", "66rockwell.com"):
    unit = re.escape(n) + r"(?: Place)? #(?P<name>[\w-]{3,}?)(?:(?P=name))? \$ ?" + M + r" (?:(?P<beds>\d) Bedrooms?|Studio) (?P<baths>[\d.]+) Bathrooms? (?P<sqft>[\d,]*)"
    frm = [{"pattern": w + r" from \$" + M, "name": l, "beds": b, "price_basis": "advertised_from", "note": "the page's own 'recent starting price points'"} for w, l, b in (("Studios", "Studio", "0"), ("One-bedrooms", "One Bedroom", "1"), ("Two-bedrooms", "Two Bedroom", "2"), ("Three-bedrooms", "Three Bedroom", "3"))]
    pin(n, "text_rows", u, {"fetch": "render", "prefer": {"backend": "text_rows", "url": u, "params": {"fetch": "render", "price_basis": "listed_unit", "patterns": [{"pattern": unit, "beds": "0"}]}}, "patterns": frm, "empty_label": EMPTY}, "Dermot building page: available apartments, else the page's stated starting prices")
for n, u, x in of("alginny.com"):
    T(n, u, r"Unit: (?P<name>[\w-]+) Beds: (?:(?P<beds>\d)|Studio|\w+) Baths: (?P<baths>[\d.]+) Price: \$" + M, "Algin building page, available apartments", empty_label=EMPTY)
for n, u, x in of("solil.com"):
    T(n, u, r"(?P<name>Studio|(?P<beds>\d) Bedrooms?): from \$" + M, "Solil building page, starting rent per size", "advertised_from", empty_label=EMPTY)
for n, u, x in of("rockrose.com"):
    T(n, u, r"Manhattan, NY \d+ (?P<name>#\w+) [A-Z][\w ]{3,25}? \$" + M + r" (?:(?P<beds>\d) Bedrooms?|Studio), (?P<baths>[\d.]+) Bath", "Rockrose building page, available apartments", empty_label=EMPTY)
    P[-1]["params"]["patterns"].append({"pattern": r"Manhattan, NY \d+ (?P<name>#\w+) [A-Z][\w ]{3,25}? \$" + M + r" (?P<fx>Flex \d), (?P<baths>[\d.]+) Bath", "label": "{name} ({fx})"})
for n, u, x in of("brodsky.com"):
    T(n, u, r"(?:(?P<jr>JUNIOR )?(?P<beds>\d) BEDS?|STUDIO)(?: \+ \w+)?(?: • (?P<baths>[\d.]+) BATHS?)? Apartment (?P<name>\w+) \$ ?" + M, "Brodsky building page, available apartments", empty_label=EMPTY)
for n, u, x in of("ironstate.com"):
    T(n, u, r"(?P<name>Available (?:Now|[\d/]+) (?:(?P<beds>\d) Beds? (?P<baths>[\d.]+) Baths?|Studio)) \$" + M + r" (?P<sqft>[\d,]+) sq", "Ironstate property page, available apartments by layout", empty_label=EMPTY)
    P[-1]["params"]["patterns"][0].update(pattern=r"Available (?:Now|[\d/]+) (?P<name>(?P<beds>\d) Beds? (?P<baths>[\d.]+) Baths?|Studio) \$" + M + r" (?P<sqft>[\d,]+) sq", label="{name} {sqft} sq ft")
for n, u, x in of("newportrentals.com"):
    T(n, u, r"\$" + M + r" Base Rent (?:(?P<beds>\d) Beds?|Studio) • (?P<baths>[\d.]+) Baths? • (?P<sqft>[\d,]+) SF (?P<name>[A-Z][\w ]+? - Residence \w+)", "Newport Rentals building page, base rent per available apartment", empty_label=EMPTY)
for n, u, x in of("verisresidential.com"):
    T(n, u, r"(?P<name>[A-Z]\w*-\w+) (?:(?P<beds>\d) Beds?|Studio) / (?P<baths>[\d.]+) Baths? From \$" + M, "Veris community page, starting rent per floor plan", "base", fetch="render", note="starting rent of the plan", empty_label=EMPTY)
BM = {"StuyTown": "https://www.stuytown.com/nyc-apartments-for-rent", "8 Spruce": "https://www.live8spruce.com/nyc-apartments-for-rent", "Kips Bay Court": "https://www.kipsbaycourt.com/nyc-apartments-for-rent"}
for n, u in BM.items():
    T(n, u, r"(?:(?P<beds>\d) Bed|Studio), (?P<baths>[\d.]+) Bath(?: [A-Za-z]\w*)*? (?P<name>\d+ [A-Z][\w ]+?, Apt [\w-]+) Available (?:(?!Starting at|QUICK).)*?Starting at \$" + M, "Beam Living availability page, one row per apartment", fetch="render", empty_label=EMPTY)
for n, u, x in of("lyvwellapartments.com"):
    T(n, u, r"Apartment (?P<name>[\w-]+) Floor Plan (?P<pl>[\w .]+?) Beds \| Baths (?:(?P<beds>\d) Bedrooms?|Studio) • (?P<baths>[\d.]+) Baths? Sq Ft (?P<sqft>[\d,]+) Starting At \$[\d,]+ \$" + M + " Base Rent", "LyvWell community page, base rent per available apartment", fetch="render", empty_label=EMPTY)
BW = {"Studio": "0", "One": "1", "Two": "2", "Three": "3", "Four": "4"}
for n, u, x in of("iconrealtymgmt.com"):
    ad = x["address"].split(",")[0]; num, rest = ad.split(" ", 1)
    st = rest.replace("E ", "East ", 1) if rest.startswith("E ") else rest.replace("W ", "West ", 1) if rest.startswith("W ") else rest
    st = re.sub(r"\bSt$", "Street", re.sub(r"\bAve$", "Avenue", st))
    nums = "(?:24|26)" if num == "24" else "(?:320|322|324)" if num == "324" else num
    T(n, "https://iconrealtymgmt.com/search?visible=1&start=0&all=1", [{"pattern": nums + " " + re.escape(st) + r" [A-Z][A-Za-z ]+? (?P<name>" + w + (r" Bedroom" if w != "Studio" else r"(?: convertible One Bedroom)?") + r") \$" + M + r"/mo", "beds": b} for w, b in BW.items()], "Icon Realty's own listings, rows at this address", empty_label=EMPTY)

# ---- student residences (per person; periods never converted)
HX_ = {"133 W 3rd": "w3", "176 Bleecker": "bleecker", "230 Sullivan": "230sullivan", "81 Sullivan": "81sullivan", "85 2nd": "2ndav", "35 E 7th": "e7", "152 W 15th": "w15", "308 W 18th": "w18", "111 E 39th": "e39", "143 E 36th": "e36", "115 E 37th": "e37", "138 E 37th": "138-e37"}
HU = {"w3": ["private-room-w3", "studio-w3"], "bleecker": ["four-bedroom-bleecker", "private-room-bleecker"], "230sullivan": ["one-bedroom-230sullivan", "two-bedroom-230sullivan", "studio", "junior-one-bedroom", "private-bedroom"],
      "81sullivan": ["studio-81sullivan", "two-bedroom-81sullivan", "private-room-81sullivan", "three-bedroom"], "2ndav": ["2ndav-two-bedroom", "2ndav-private-bedroom", "three-bedroom", "studio", "junior-one-bedroom", "private-bedroom"], "e7": ["two-bedroom-e7", "private-room-e7", "studio-e7"],
      "w15": ["one-bedroom-w15", "two-bedroom-w15", "private-room-w15", "studio-w15"], "w18": ["two-bedroom-w18", "one-bedroom-w18", "studio-w18", "private-room-w18"], "e39": ["two-bedroom-e39", "private-room-e39", "studio-e39"],
      "e36": ["two-bedroom-e36", "private-room-e36", "studio-e36", "three-bedroom-e36"], "e37": ["one-bedroom-e37", "studio-e37", "studio-deluxe-e37", "private-room-e37", "two-bedroom-e37"], "138-e37": ["two-bedroom-138-e37", "private-room-138-e37", "studio-queen-138-e37"]}
for n, u, x in of("hericollny.com"):
    num = x["address"].split(" ")[0]; k = next(v for a, v in HX_.items() if x["address"].startswith(a))
    H = r"Share (?P<name>{w}) " + num + r" \w[\w ]+? From \$" + M + r"/month (?P<sqft>\d+) sq ft"
    T(n, u, [{"pattern": H.replace("{w}", w), "beds": b, "note": nt} for w, b, nt in (("[\\w ]*Studio[\\w ]*", "0", "whole unit"), ("(?:Junior )?One Bedroom", "1", "whole unit"), ("Two Bedroom", "2", "whole unit"), ("Three Bedroom", "3", "whole unit"), ("Four Bedroom", "4", "whole unit"), ("Private (?:Bedroom|Room)", "1", "per person, one private bedroom in a shared unit"))],
      "Heritage Collection room pages of this building", "advertised_from", basis_unit_match="Studio|One Bedroom|Two Bedroom|Three Bedroom|Four Bedroom", urls=["https://hericollny.com/apartments/%s/" % z for z in HU[k]], note="from price, Sep 2027-May 2028, only when paid upfront (monthly billing costs more)")
for n, u, x in of("foundstudy.com"):
    nm = r"\d+/\d+ (?P<name>[^/$]{4,45}?) (?:Each room|A (?:single|double|large|triple|private|shared|studio|junior)\b)" if "brooklyn" not in u else r"ROOM TYPE: (?P<name>Private|Shared) BATHROOM"
    T(n, u, {"pattern": nm + r"(?:(?!MONTHLY PRICING|" + nm.replace("?P<name>", "?:") + r").)*?MONTHLY PRICING(?:(?!MONTHLY PRICING|Summer|Spring).)*?Academic(?: 26)? ?: ?(?:\$ ?" + M + "|SOLD OUT)"}, "FOUND Study residence page, Academic 2026 price per room type", "base", note="per person per month, academic year 2026-27; sold-out room types kept without a price")
    if "brooklyn" in u: P[-1]["params"]["patterns"].append({"pattern": r"ROOM TYPE: (?P<name>Private|Shared) BATHROOM(?:(?!ROOM TYPE).)*?MONTHLY PRICING: \(pricing per person / per month\) Spring 27: \$ ?" + M, "label": "{name} (spring 2027)"})
EH = r"(?:Months|Book Now) (?!Book Now)(?P<name>[A-Z][\w ]{4,30}?) (?:An? (?:single|double|triple|larger|extra)|Our largest|Although)(?:(?!Book Now).)*?Dates: August 21, 2027 - May 13, 2028 "
for n, u, x in of("studenthousing.org"):
    E9 = {"price_basis": "per_academic_year", "note": "per person for the 9 months Aug 21, 2027 - May 13, 2028 (not per month)"}
    if "george" in u: T(n, u, [dict(E9, pattern=EH + r"(?:(?!Dates:|Book Now).)*?" + t + r" Rate: \$" + M, label="{name} (" + t + ")") for t in ("Clark", "Weller", "Studio")], "EHS residence page, 9-month rate per room type and tower")
    elif "301-first" in u or "east-village" in u: continue   # summer rates only / no rates: held
    else: T(n, u, dict(E9, pattern=EH + r"Current Rate Rate: \$" + M), "EHS residence page, 9-month rate per room type")
T("International House NYC", "https://admissions.ihouse-nyc.org/amenities-rates/", {"pattern": r"(?:Includes:(?:(?!Includes).)*?(?:Bathrooms?|Kitchen) )?(?P<name>(?:Room with|Small Room|Medium Room|Large Room|Studio|One|Two)[\w &/-]{3,50}?) Approx\. (?:(?!Average).)*?Average Monthly Rate: \$" + M}, "International House rate page", "base", note="per person, 2026-27 average monthly rate; graduate students, interns and scholars")

# ---- buildings with their own availability page (checked one by one 2026-12-15)
U = {n: x["url"] for n, x in C.items()}
SQ, NETN = r"(?P<sqft>[\d,]+)", "net effective rent (after free months), as advertised; the page shows no gross rent"
BB = r"(?:(?P<beds>\d) Bed(?:room)?s?|Studio)"
ROSE = r"(?:(?P<beds>\d) BR|Studio) (?P<baths>[\d.]+) BA (?:(?P<sqft>[\d,]+) Sq\. Ft\. |-- )?\$" + M + r"(?:(?!\bB[RA]\b).){0,90}?View unit (?P<name>[\w-]+)"
for n, i in {"The Nathaniel": "mgppcrso", "EVE East Village": "dsfqqlid", "7 West 21st": "mgoublmo", "Echelon Chelsea": "mgpfedos", "Chelsea Landmark": "msdigldp", "Mabel": "mgppadct", "Ruby": "hgpiehrt", "70 Pine": "difiglnh", "The Pierrepont": "mgofgfrs", "Hoyt & Horn": "msdigmcs", "Caesura": "bnjkkhct"}.items():
    T(n, f"https://availability.rosenyc.com/availability/{i}/", ROSE, "Rose Associates' availability widget, the one embedded on the building's own site; gross rent", empty_label="the building's availability widget loaded: 'Please call for availability'")
def S(n, url, pats, why, **k): T(n, url, pats, why, k.pop("basis", "listed_unit"), fetch="render", empty_label=EMPTY, **k)
OWN = "Building's own availability page, one row per available apartment"
S("63 Wall Street", "https://63wall.urbanapt.com/listings/?iframe=true", r"(?P<name>\w+) " + BB + r"(?: \+ [A-Z][a-z]+(?: [A-Z][a-z]+)?)? (?P<baths>[\d.]+) BA \$" + M, "Listing widget embedded on the building's own site")
S("The Morgan at Provost Square", "https://www.livethemorgan.com/floor-plans/", r"(?P<name>Apt \w+) [\w-]+ " + BB + r"(?: \+ \w+)? (?P<baths>[\d.]+) Bath \(img:[^)]*\) \$[\d,.]+/mo\* \$" + M + r" Base Rent Sq\. Ft\. " + SQ, OWN + ", base rent")
for n, tag in (("Hudson House East", "HH East"), ("Hudson House West", "HH West"), ("Radio Lofts", "Radio Lofts")):
    S(n, "https://www.hudsonhouselofts.com/floor-plans/", r"(?P<name>\w+) " + tag + r" (?:(?P<beds>\d) Beds?|Studio), (?P<baths>[\d.]+) Bath " + SQ + r" SqFt [\d,]+ Sq\.Ft\. Total Rent \$" + M, "The three buildings' shared availability page, this building's rows; total rent, the page also shows a lower net rent")
S("The Journal", "https://www.journaljc.com/availability", r"(?P<name>\w+) " + BB + r" (?P<baths>[\d.]+) View \$" + M, OWN + ", base rent")
S("Journal Squared", "https://journalsquared.com/availabilities/", r"--> " + BB + r"(?: \+)? (?P<baths>[\d.]+) Bath " + SQ + r" SQ\. FT\. (?P<name>\w+) \$" + M, OWN)
S("Journal Square Urby", "https://www.urby.com/location/journal-square/availability", r"\$" + M + r" \*?/mo (?:\* Price includes concessions\. )?(?P<beds>\d) Bed, (?P<baths>[\d.]+) Bath \w+ (?P<name>Apt\. \w+)", OWN, note="some prices on the page include concessions")
S("The Guild", "https://theguildbk.com/availability/", [{"pattern": r"(?P<name>\w+) " + w + " (?:ONE|TWO|THREE) \\$" + M, "beds": b} for w, b in (("STUDIO", "0"), ("ONE", "1"), ("TWO", "2"), ("THREE", "3"))], OWN)
S("The Niko East Village", "https://nikoeastvillage.com/availability.html", r"(?P<name>[0-9P]\w*) (?P<beds>\d) (?P<baths>\d) (?P<price>\d{4,5})\.00 APPLY", OWN)
S("505 State Street", "https://505statestreet.com/available/", r"(?:Studio|(?P<beds>\d)) (?P<baths>\d) \d{1,2} \$" + M + r" (?P<name>\w+) Compare", OWN)
S("101 Bedford", "http://www.101bedford.com/availability/", r"(?P<name>[A-Z]-\w+) (?:(?P<beds>\d) Bedrooms?|Studio)(?: Home Office)? / (?P<baths>[\d.]+) Bath \$" + M, OWN)
S("The Anthem", "https://theanthemny.com/availability", r"(?P<name>Residence \w+) \$" + M + r" (?:(?P<beds>\d) Beds?|Studio) / (?P<baths>[\d.]+) Bath", OWN)
S("90 West Street", "https://90weststreet.com/availability/", r"(?P<name>RESIDENCE [\w-]+) (?:(?P<beds>\d) Beds?|Studio) \$" + M, OWN)
S("116 John", "https://inspirejohnst.com/", {"pattern": r"Studio, 1 & 2 Bedrooms From \$" + M, "name": "Studio, 1 and 2 bedrooms (from)", "beds": ""}, "Building's own home page, one starting rent for all sizes", basis="advertised_from")
for n, u in (("BKLYN AIR", "https://www.bklynair.com/availability.php"), ("507 West Chelsea", "http://www.507westchelsea.com/availability.html")):
    S(n, u, r"(?P<name>\b\d\w+) (?:(?P<beds>\d) Bedrooms?|Studio) \$ ?" + M, OWN)
S("Chelsea Canvas", "http://www.chelseacanvasnyc.com/availability/", r"(?P<name>\b\d\w+) Beds (?:(?P<beds>\d)BR|Studio) Baths (?P<baths>[\d.]+) Terrace \S+ Price \$" + M, OWN)
S("The Hendrix", "https://thehendrixjc.com/availability", r"(?P<name>\b\d\w+) (?:0\.5|(?P<beds>\d))/(?P<baths>\d) \$" + M, OWN)
S("Murray Hill Marquis", "https://www.marquisapts.com/availability/", r"Murray Hill Marquis \| (?P<name>Residence \w+) 150 East 34th Street " + BB + r" \| (?P<baths>[\d.]+) Bathrooms? (?:(?!Base Rent|Marquis \|).)*?(?P<sqft>\d+) Sq Ft (?:(?!Base Rent|Marquis \|).)*?Base Rent: \$ ?" + M, "Marquis availability page, this building's rows, base rent")
S("55 Broad", "https://55broad.com/availability/", r"(?P<name>\b\w*\d\w*) " + BB + r" (?P<baths>[\d.]+) Bath \$" + M, OWN, note=NETN)
S("SoMA", "https://somanyc.com/availability/", r"(?P<name>\b\d{3,4}\w?) (?:(?P<beds>\d) Bed(?:room)?|Studio(?: Alcove)?)(?: \+ Home Office)? (?P<baths>\d) \$" + M, OWN, note=NETN)
S("Wrey", "https://www.wreynyc.com/availability", r"(?P<name>\b\d{3,4}\w?) (?:(?P<beds>\d) Bedrooms?|Studio)(?: \+(?: \d)? Home Office)? (?P<baths>\d) \$" + M, OWN, note=NETN)
S("EVGB", "https://rentevgb.com/availability/", r"(?P<name>Apartment \w+) (?:(?P<beds>\d) Bedrooms?|Studio) \| (?P<baths>[\d.]+) Bathrooms? \$" + M, OWN, note=NETN)
S("Exhibit", "http://exhibitdowntown.com/availability/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d) Bedrooms?|Studio) (?P<baths>\d) Bath \$" + M + r"\*? No Fee (?!Lease Out)", OWN, note=NETN)
S("240 Willoughby", "https://240willoughby.com/availability/", r"" + BB + r" \| (?P<baths>[\d.]+) Baths? Floor Plan \w+ (?P<name>Apartment \w+) Available (?:(?!View Details).)*?View Details \$" + M, OWN)
S("Hanover House", "https://hanoverhouse.com/availability/", r"(?P<name>\b(?:PH)?\d\w*) Beds (?:(?P<beds>\d) Bedrooms?|Studio) Price \$" + M, OWN)
S("House 55", "https://house55.com/downtown-brooklyn-apartment-listings/", r"(?P<name>\b(?:PH)?\d\w*) Beds (?:(?P<beds>\d) Bedrooms?|Studio) Rent \$" + M, OWN)
S("34 Berry", "https://34berry.com/availability", r"(?P<name>\b\d[A-Z]) \$" + M + r" \w+ floor " + BB + r" (?P<baths>[\d.]+) Bath", OWN)
S("22 Chapel", "https://22chapel.com/availability", r"(?P<name>\b\d+[A-Z]) \$" + M + r" Floor \w+ " + BB + r" (?P<baths>[\d.]+) Bath", OWN + ", gross rent")
S("The Lara", "https://thelaranyc.com/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d) Bedrooms?|Studio) \$" + M + r" /mo, Available \w+ (?P<sqft>\d+) SF", OWN)
S("The Brook", "https://brookbk.com/downtown-brooklyn-apartment-availability", r"(?P<name>\b(?:PH|\d)\w+) (?:(?P<beds>\d)|S|Studio) (?P<baths>[\d.]+) \d+ \$" + M + " Available", OWN + ", base rent")
S("Riverwatch", "https://www.riverwatchny.com/", r"(?P<name>\b\d\w+) (?P<beds>\d) (?P<baths>[\d.]+) (?P<sqft>\d+) SQ FT \$" + M, "Clipper Realty building page, available apartments")
S("Tribeca House", "https://www.tribecahouseny.com/", r"(?P<name>\b\d\w+) (?P<beds>\d) (?P<baths>[\d.]+) (?P<sqft>\d+) SQ FT \$" + M, "Clipper Realty building page, available apartments")
P[-1]["params"]["patterns"].append({"pattern": r"WAIT\w+ (?P<beds>\d) (?P<baths>[\d.]+) 0 SQ FT \$" + M, "label": "Waitlist {beds} bed / {baths} bath", "note": "waitlist price for this size", "price_basis": "advertised_from"}); P[-2]["params"]["patterns"].append({"pattern": r"WAIT\w+ (?P<beds>\d) (?P<baths>[\d.]+) 0 SQ FT (?:From )?\$" + M, "label": "Waitlist {beds} bed / {baths} bath", "note": "waitlist price for this size", "price_basis": "advertised_from"})
S("The Sierra Chelsea", "https://www.thesierrachelsea.com/apartments/ny/new-york/floor-plans", r"(?P<name>Studio|\d Bedroom, \d(?:\.5)? Bath) (?:Studio|(?P<beds>\d) Beds?) (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) Sq\.Ft From \$" + M, "Building's own floor-plan page, starting rent per layout", basis="base")
S("The Vanguard Chelsea", "https://www.vanguardchelsea.com/availability/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d) Beds?|Studio) \$" + M + " Available", OWN)
S("Hub", "https://hubbk.com/availability/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d) bedrooms?|Studio),? (?P<baths>[\d.]+) bathrooms? Available [\w ]+? from \$" + M, "Building's own availability page (hubbk.com)")

pin("220 Water", "realpage_cms_site", "https://www.220water.com/Floor-Plans.aspx", {"plan_from": True}, "Building's own RealPage site: available units, else the plan's printed starting price")
pin("3 Journal Square", "realpage_cms_site", "https://www.threejournalsquare.com/Floor-plans.aspx", {}, "Building's own RealPage site, available units only")
pin("Windsor Court", "mri_prospectconnect", "https://ogdencapproperties.mriprospectconnect.com/Search/Index/W1", {"community": "W1"}, "Ogden Cap's own leasing portal, linked from the building page")
pin("Biltmore Plaza", "mri_prospectconnect", "https://ogdencapproperties.mriprospectconnect.com/Search/Index/B1", {"community": "B1"}, "Ogden Cap's own leasing portal, linked from the building page")
T("One Sixty Madison", "https://onesixtymadison.com/", [{"pattern": w + r" \$" + M + r"-\$(?P<price_hi>[\d,]+)", "name": l, "beds": b} for w, l, b in (("Studios", "Studio", "0"), ("1 Bedrooms", "1 Bedroom", "1"), ("2 Bedrooms", "2 Bedroom", "2"))], "Building's own home page, rent range per size", "advertised_range")
# feeds the standard detector found and whose rows were looked at (available units only): locked as they are
for n in ("The Essex", "88 Leonard", "The Artisan", "The Rollins", "The Capitol", "The Dylan", "EOS NoMad", "19 Dutch", "Gateway Battery Park City", "20 Broad", "Maxwell Downtown Brooklyn", "The Willoughby", "One Grove", "1 Flatbush", "Magnolia DUMBO", "CMPND 15 Central"):
    c = json.loads((D / "raw" / slugify(n) / "listings.json").read_text())["source_config"]
    pin(n, c["backend"], c["url"], c["params"] or {}, "feed behind the building's own availability page (standard detector, rows checked)")
# full Two Trees buildings: the page prints starting prices for an area with only one of our buildings in it
for n, a in (("300 Ashland", "Fort Greene / Downtown Brooklyn Historically"), ("125 Court Street", "Cobble Hill")):
    p = next(p for p in P if p["name"] == n); d = dict(p["params"]); e = d.pop("empty_label")
    area = re.escape(a) + r"(?:(?!Starting Prices).)*?Starting Prices:(?:(?!join priority).)*?"
    p["params"] = {"fetch": "render", "prefer": {"backend": "text_rows", "url": p["url"], "params": d}, "price_basis": "advertised_from", "note": "Two Trees' stated starting price; nothing available today", "empty_label": e,
                   "patterns": [{"pattern": area + w + r": \$" + M, "name": l, "beds": b} for w, l, b in (("Studio", "Studio", "0"), ("1 Bedroom", "1 Bedroom", "1"), ("2 Bedroom", "2 Bedroom", "2"))]}

# ---- residences with a stated rate range, and buildings that list layouts without a rent
T("Penington Friends House", "https://www.penington.org/residency/", {"pattern": r"current price range is from \$" + M + r" to \$(?P<price_hi>[\d,]+) per month", "name": "Private room (range)", "beds": ""}, "Residence's own long-term residency page", "advertised_range", note="per person per month, utilities and meals included")
T("The Markle Residence", "https://marklenyc.org/faq/", {"pattern": r"range from \$" + M + r" to \$(?P<price_hi>[\d,]+) per month per person", "name": "Room (range)", "beds": ""}, "Residence's own FAQ page", "advertised_range", note="per person per month, meals included; women only")
T("Menno House", "https://mennohouse.org/long-term-residents/", {"pattern": r"ranging from \$(?P<price_hi>[\d,]+) per month \([^)]*\) to \$" + M + " per month", "name": "Private room (range)", "beds": ""}, "Residence's own long-term page", "advertised_range", note="per person per month, private room, shared bathroom")
T("St. Agnes Residence", "https://www.saintagnesresidence.com/rooms/", [{"pattern": r"(?P<name>" + w + r") \$" + M, "beds": ""} for w in (r"Small Room\(s\)", r"Small Room\(s\) with private bathroom", r"Medium Room\(s\)", r"Large Room\(s\)", r"Extra Large Room\(s\) with private bathroom")], "Residence's own rooms page", "advertised_from", note="per person per month, lowest printed price for the room size")
S("The Suffolk", "https://thesuffolk.com/availability", r"(?P<name>\b(?:PH)?\d\w*) (?:(?P<beds>\d) Bed|Studio) / (?P<baths>[\d.]+) Bath \$" + M, OWN)
S("The Howell", "https://thehowellnyc.com/floorplans/", r"View Floorplan (?P<name>\w+) (?:(?P<beds>\d) beds?|Studio) (?P<baths>[\d.]+) baths? (?P<sqft>[\d,]+) sq", "Building's own floor-plan page; no rents shown", basis="base", note="no rent on the page")
S("Anagram NoMad", "https://www.anagramnomad.com/availability/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d) Bed|Studio) (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) SQ FT", "Building's own availability page; units listed, rent hidden behind 'View Details'", note="available apartment, no rent on the page")
S("Leonard Pointe", "https://www.leonardpointe.com/apartments/ny/brooklyn/floor-plans", r"(?P<name>Studio|1X1|2X2) (?:(?P<beds>\d) Beds?|Studio) (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) Sq\.Ft Call for Pricing", "Building's own floor-plan page; 'Call for Pricing'", basis="base", note="Call for Pricing")
S("The Ludlow", "https://www.theludlownyc.com/floorplans/", r"(?P<name>Studio-[A-Z]|(?P<beds>\d) Bed (?P<baths>\d) Bath- ?[A-Z])\b", "Building's own floor-plan page; nothing available today", basis="base", note="0 available today")
for n, k in (("Heritage 544 Union", "544"), ("Heritage 568 Union", "568")):
    S(n, f"https://heatherwood.com/our-properties/heritage-{k}-union/floorplan", r"Not Available (?P<name>(?:Studio|\d Bedroom) ?- ?[\w ]+?) (?:(?P<beds>\d) Beds?|Studio) \| (?P<baths>[\d.]+) Baths? \| (?P<sqft>[\d,]+)", "Building's own floor-plan page; nothing available today", basis="base", note="Not Available today")
S("40 Gold", "http://www.fortygold.com/floorplans.php", r"(?P<name>(?:(?P<beds>\d) Bedroom|Studio) Apartment [A-Z]-line) (?:\d Bedrooms|Studio), (?P<baths>\d) Baths?", "Building's own floor-plan page; no rents shown", basis="base", note="no rent on the page")

S("The Dime", "https://livelease-dime.web.app/", r"(?P<name>Unit \w+) \$" + M + r" (?:(?P<beds>\d) Beds?|Studio) \(img: bath\) (?P<baths>[\d.]+) Bath", "Availability widget embedded on the building's own site (residences.thedime.com/rental-availabilities)")
S("7 DEY", "https://7deynyc.com/availability/", r"(?P<name>\b\d+[A-Z]) (?:(?P<beds>\d|One|Two|Three) Bedrooms?|Studio) ?, (?P<baths>[\d.]+) Bathrooms? \$-1", "Building's own availability page; the page prints no valid rent", note="listed apartment, the page shows no valid rent")

S("Chelsea Tower", "https://chelseatower.com/floorplans/", r"(?P<name>(?:Alcove Studio|Studio|(?P<beds>\d) Bedroom) Residence [A-Z](?: [A-Z](?= ))?)", "Building's own floor-plan page; no rents shown", basis="base", note="no rent on the page")

# ---- Greystar's own page for a building whose own site refused us (or prints no rent)
GS = {"Observer Park": "observer-park-apartments-hoboken-nj/p_15062", "800 Sixth": "800-sixth-new-york-ny/p_16067", "The Chelsea": "the-chelsea-new-york-ny/p_13684", "Anagram Gramercy": "anagram-gramercy-new-york-ny/p_20384", "Anagram NoMad": "anagram-nomad-new-york-ny/p_14730"}
P[:] = [p for p in P if p["name"] not in GS]
for n, u in GS.items(): pin(n, "greystar_page", "https://www.greystar.com/" + u, {}, "Greystar, the building's manager: its own page for this building")

# ---- plan images checked by eye 2026-12-16: these pages only have room photos, so no image is taken from them
PLANS_OK = {"22 Chapel", "The Morgan at Provost Square", "BKLYN AIR", "Hudson House East", "House 55", "Parc East", "Hanover House", "Leonard Pointe", "7 DEY", "Chelsea Tower", "The Howell", "The Ludlow", "The Alabama",
            "FOUND Study East Village", "FOUND Study Chelsea", "FOUND Study FiDi", "FOUND Study Turtle Bay", "FOUND Study Midtown East"}
for p in P:
    if p["backend"] != "text_rows" or "avaloncommunities.com" in p["url"]: continue
    if p["name"] in PLANS_OK or "equityapartments.com" in p["url"]: continue
    p["params"]["no_page_images"] = True
for p in P:
    if p["name"] in ("FOUND Study Turtle Bay", "FOUND Study Midtown East"): p["params"]["drop_images"] = ["5e226e_564694290c38450085f3c588500c361f", "691a9d_f3302a39466a489d85ec93d6bed7f17b"]   # room photos

P[:] = [p for p in P if p["name"] != "111 Worth"]
# ---- 111 Worth: the manager's unit map (SightMap "111 Worth"), found by search 2026-12-16; no unit today, so layouts only
pin("111 Worth", "sightmap_shared", "https://rent.brookfieldproperties.com/property/111-worth", {"embed": "rkwn18lzpd2", "plan_match": "^(?!TEMP)", "strip": r'^\{"name":"|","provider_id":"\d+"\}$'}, "Manager's unit map for 111 Worth (LyvWell, Brookfield)")

# ---- found 2026-12-16 by reading the managers' own lists: Tri-Hill's public AppFolio list has 90 Washington; The Alabama's site answers again
P[:] = [p for p in P if p["name"] not in ("90 Washington", "The Alabama")]
pin("90 Washington", "appfolio_smart", "https://trihill.appfolio.com/listings", {"portal": "https://trihill.appfolio.com", "lat": 40.708056, "lng": -74.01488, "radius_m": 60}, "Public apartment list of Tri-Hill Management, the registered managing agent; rows at 90 Washington Street")
S("The Alabama", "https://www.thealabamanyc.com/floor-plans", r"(?P<name>THE TROY|THE FAIR HOPE|MONTGOMERY|THE ATMORE|SELMA) (?:\(img:[^)]*\) )?Starting At \$[\d,]+ (?:Per Bedroom )?(?:(?P<beds>\d) Bedroom|Studio), (?P<baths>\d) Bathroom", "Building's own floor-plan page. Its 'starting at' rents carry no date on a site last edited in 2021 to 2023, so they are not taken", basis="base", note="no current rent on the page")

def key(p): return "src_" + hashlib.sha1(json.dumps([p["backend"], p["url"], {k: v for k, v in p["params"].items() if k != "location_filter"}], sort_keys=True).encode()).hexdigest()[:8]
_c = {}
def run(p):
    import listing_adapters as LA, listing_adapters_extra as X
    if not getattr(LA, "_memo", 0):   # one load per page while testing
        r0, f0 = LA._rendered, X.HX.fetch; LA._memo = 1
        LA._rendered = lambda u: _c.setdefault("r" + u, None) or _c.__setitem__("r" + u, r0(u)) or _c["r" + u]
        X.HX.fetch = lambda u, *a, **k: _c.get("h" + u) or _c.__setitem__("h" + u, f0(u, *a, **k)) or _c["h" + u]
    return X.HX.EXTRACTORS[p["backend"]](p["url"], LA._abs_params(p["params"])) or []
def apply():
    f = D / "listing_config.json"; C0 = json.loads(f.read_text()); by = {x["objectID"]: x for x in C0["properties"]}
    ros = {slugify(b["canonical_name"]): b for b in json.loads((D / "roster_enrich.json").read_text())}; n = 0
    for p in P:
        s = slugify(p["name"]); b = ros.get(s)
        if not b: print("NOT IN ROSTER", p["name"]); continue
        e = {"objectID": s, "property_name": b["canonical_name"], "address": b["address"], "building_type": b["building_type"], "source_id": key(p), "backend": p["backend"], "url": p["url"], "params": p["params"], "extractor_type": p["extractor_type"],
             "source_type": p["source_type"], "locked": True, "locked_from": f"nyu_live_verified_{DAY}", "note": p["note"]}
        if s in by: by[s].clear(); by[s].update(e)
        else: C0["properties"].append(e); by[s] = e
        n += 1
    f.write_text(json.dumps(C0, indent=1, ensure_ascii=False)); print("pins written", n)
if __name__ == "__main__":
    if sys.argv[1] == "apply": apply()
    else:
        q = [s.lower() for s in sys.argv[2:]]; R = {}
        for p in (P[int(q[0][1:]):] if q and q[0][:1] == "@" else P):
            if q and q[0][:1] != "@" and not any(s in (p["name"] + " " + p["url"]).lower() for s in q): continue
            try: r = run(p)
            except Exception as e: r = []; print("ERR", p["name"], repr(e)[:120])
            pr = [x["base_rent"] for x in r if x.get("base_rent") not in ("", None)]; R[p["name"]] = len(pr)
            print(f"{p['name'][:32]:32} {p['backend'][:12]:12} rows {len(r):3} priced {len(pr):3} {min(pr) if pr else '-'}-{max(pr) if pr else '-'} |", [(x["unit_or_floorplan_label"], x["beds"], x["baths"], x["sqft"], x["base_rent"]) for x in r[:2]], flush=True)
        print(sum(1 for v in R.values() if v), "of", len(R), "priced")
