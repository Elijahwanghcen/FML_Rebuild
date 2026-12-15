"""Write data/ohio_state/resolutions.json from the hand review of roster_ranked.json (2026-12-14).
OSU flow (campus-local): select_roster's A/B cut is replaced by this review of ALL ranked rows: every row is either
KEEP / ALIAS_TO / REJECT_PROPERTY_ROW with a reason (rows not listed fall to the default rules below), and
roster_final.json is rebuilt from roster_ranked.json before apply_resolutions (see run_osu_roster.sh)."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent
ranked = json.load(open(D / "roster_ranked.json"))
LEASING_PM = re.compile(r"pellaco\.com|hometeamproperties\.net|gasproperties\.com|landisproperties\.com|buckeyerealestate\.com|"
                        r"7rent\.com|krgre\.com|osuproperties\.com|northsteppe\.com|inntownhomes\.com|peakpropertygroup\.com")

# ---- hand decisions ---------------------------------------------------------------------------------------
KEEP = {  # name -> extra fields (reason defaults to "named community: own site or Google listing with this address")
 "Weinland Park Apartments": {"canonical_name": "Park Place Apartments - Weinland Park", "aliases_remove": ["Weinland Park Apartments"],
     "property_address": "90 E 8th Ave, Columbus, OH 43201", "website_url": "https://www.7rent.com/90e8thave",
     "reason": "row merged the OSU-directory owner 'Weinland Park - A Thrive Community' (354 E 11th = Grant Commons, its own row) with Park Place at 90 E 8th Ave (7rent page); kept as Park Place, pin moved (coord_overrides)"},
 "Grant Commons": {"aliases_add": ["Weinland Park - A Thrive Community", "Weinland Park Apartments"], "reason": "Thrive Weinland Park leasing address 354 E 11th Ave; OSU in-network owner"},
 "Stadium View Apartments": {"property_address": "858 Kinnear Rd, Columbus, OH 43212", "reason": "own site; Google 858 Kinnear Rd; 1821 Kenny Rd is its office (OSU directory) and Kenny Road Apartments' address"},
 "Kenny Road Apartments": {"reason": "own site kennyroadapartments.com, 1821 Kenny Rd; sister of Stadium View (shared office), not the same building"},
 "BORROR": {"canonical_name": "985 High", "website_url": "https://www.985highcolumbus.com/", "reason": "Google name is the developer (Borror); building is 985 High, own site"},
 "The Point On Lane": {"building_type": "student_housing", "reason": "private residence hall (own site 'Residence Halls'), 264 W Lane Ave"},
 "Ohio Stater Apartments": {"building_type": "student_housing", "reason": "own site live (ohio-stater.com, off-campus rooms) although Google marks the listing closed: check leasing at enrichment"},
 "Gateway Apartments (Graduate Housing)": {"source_type": "official_org_page", "reason": "OSU-run graduate apartments (like UT Gateway / A&M Gardens), not a residence hall"},
 "Heritage Apartments": {"reason": "416 Google reviews, 1361 Presidential Dr; no website on Google: search ladder at enrichment"},
 "Ravine Ridge Apartments": {"reason": "OSU in-network owner (2040 Iuka Ave office); multi-building complex on the Iuka ravine"},
 "The Residences at the Sutton": {"reason": "own site thesuttoncolumbus.com, 30 W 1st Ave"},
 "Apartments at the Yard": {"canonical_name": "Devon at the Yard", "website_url": "https://www.apartmentsattheyard.com/devon", "reason": "Grandview Yard building Devon, 875 W 1st Ave"},
 "Manchester Building": {"reason": "Grandview Yard building, 825 Junction Way, operator page"},
 "Morrison Building": {"reason": "Grandview Yard building, 822 Williams Ave, operator page"},
 "Sonnenblick Apartments": {"reason": "KRG (OSU in-network owner) community page"},
 "Lark Columbus": {"aliases_add": ["Verve Columbus", "Verve Columbus By Asset Living"], "reason": "own site; vervecolumbus.com now redirects to larkcolumbus.com (rebrand)"},
 "271 W Norwich Ave": {"property_address": "271 W Norwich Ave, Columbus, OH 43201", "reason": "Pella page 271 W Norwich (address recovery had 237); ~8 units by footprint"},
 "Lantern Square Apartments": {"reason": "Google listing 1444 N High St; Hometeam (OSU in-network) manages"},
}
NAMED_KEEP = """Lumen on Ninth|Luxe Belle|StateHouse Varsity|Wilson Place|Intro Columbus|The Urban|The View on Pavey Square|Uncommon Columbus|
Peer on 7th|Lark Columbus|Makley Place|Altitude Columbus|Blume On 16th|The Aubrey|Tribeca Columbus|Langham|Harrison Park Apartments|Steel House|
The Griff|Lane Lofts|The Ave|Statehouse Norwich|East Village|Founders Apartments|University Village Apartments|Grandview Apartments|The View on High|
Statehouse Lane|Rambler Columbus Apartments|Riverwatch Tower|Statehouse Highline|The Beeker|The Blakely|Arena Crossing Apartments|
The King Luxury Apartments Columbus|Iuka Park Commons|Meridian at Grandview|The Jerome|Fairfax Apartments|The Quinn Apartments|The Jeffrey|
Hubbard Park Place|Legacy at Jeffrey Park|The Patent at Jeffrey Park|The Sage at Jeffrey Park|Iron Works at Jeffrey Park|Flats on Vine|The Deco|
Terrace Place|Tompkins Studio|Ravine Flats at Iuka|East 8th Flats|Grant Park Apartments|Luxe 23|Aston Place|Crossline|Chambers|Fireproof Apartments|
The Edge|Lusso Apartments in Italian Village|Green|House|Stella Apartments in Italian Village|Brunner Building|Essex Apartments|The City Apartments|
Station 324 Apartments|The Hub|River House Apartments|Park Monroe|The Thurber Apartments|Fifth x Northwest|Grandview Village Apartments|The Broadview|
Two Twenty Vine Apartments|The Anna Apartments|Flats II|The Canterbury|The Thomas at GVX|University Manors Ltd|Northwood Apartments|Victorian Heritage|
The University Commons|Wonder Bread Lofts|Colony House|Royal Neil Apartments|Fisher Commons|The Guild|Apartments on Edgehill|The View on Fifth|
Battery B|Village West Apartments|Colony Club Apartments﻿|The Dennison|Peake Apartments|The Diplomat|Trotter's Park|Metropolitan Condominiums|
The Rise|King Avenue Apartments|Chatham Village Condominium|The Windsor|Riverview Place Apartments|Trolley Park Apartments|Valencia on High Apartments|
Fourth Crossing|Concord Square Apartments|Truberry on Summit|Parkside On Pearl|New Yorker Townhouses|Kingsbury Plaza|The Woodford Apartments|
Park Royal Apartments|Parkview Apartments|Riverview Plaza|Lennox Flats|Olentangy Village|Tivoli Apartments|Clintonville Apartments|
York on High Loft and Brownstone Condominiums|60 E Norwhich Apartments|Greystone Court Apartments|Riverview Square Apartments|Kramer Place|
Galion Flats|Vetro Lofts Condominium|Metal Works|4th & 5th|1460 Grant Apartments|40 West|180 Detroit|600 Goodale|One at the Peninsula""".replace("\n", "").split("|")
NAMED_KEEP = [n.strip() for n in NAMED_KEEP if n.strip()]
NAMED_KEEP = [n if n != "Green" else "Green|House" for n in NAMED_KEEP if n != "House"]
NAMED_KEEP[NAMED_KEEP.index("York on High Loft and Brownstone Condominiums")] = "The York on High Loft and Brownstone Condominiums"

ALIAS = {  # duplicate row -> target canonical (pre-resolution names)
 "Kenny Road Apartments": None,
 "University Village Apartments@505 Harley Dr": "University Village Apartments",
 "The Sutton": "The Residences at the Sutton",
 "Manche": "Manchester Building",
 "Apartments at the Yard: Devon": "Apartments at the Yard",
 "Apartments on Edgehill@1295 Edgehill Rd Ste 10": "Apartments on Edgehill",
 "Flats on Vine@205 Vine St": "Flats on Vine",
 "The Thomas at GVX@1444 City View Dr": "The Thomas at GVX",
 "Olentangy Village Maintenance": "Olentangy Village",
 "30 E Frambes Ave": "30 East Frambes Avenue",
 "30 E. Lane Ave Apt 106A ~ Efficiency": "30 East Lane Avenue",
}
ALIAS.pop("Kenny Road Apartments")
REJECT = {
 "Jeffrey Park": "leasing centre / umbrella page of the Jeffrey Park buildings (Legacy, Patent, Sage, Iron Works kept as their own rows); 'Foundry' alias has no own row: name-only",
 "The Longaberger Alumni House": "non_residential: OSU alumni association building",
 "Huckleberry House, Inc": "non_residential: youth crisis shelter",
 "Village Idiot": "non_residential: bar (personal 'apartment' pin)",
 "best osu location": "no building: empty landing page, no address-verified source",
 "Evans Scholars": "scholarship house (group living like a Greek house), not a rentable community",
 "Creative Living Two": "disability housing (creative-living.org), not open to student renters",
 "Creative Living One": "disability housing (creative-living.org), not open to student renters",
 "COhatch The Gateway": "non_residential: coworking space",
 "Gateway - University District": "non_residential: South Campus Gateway retail centre",
 "Here and There OSU": "property_manager (Whitehall office), not a building",
 "Lykens Companies Short North": "property_manager office, not a building",
 "The Wood Companies": "property_manager office, not a building",
 "New Village and Whitney Young Townhomes": "income-restricted family townhomes, not student-relevant",
 "Commons at Third": "National Church Residences income-restricted community, not student-relevant",
 "Epicurean Furnished Apartments": "corporate furnished-stay operator office, not a building",
 "Tau Epsilon Phi Fraternity": "Greek house (dropped by rule)",
 "Sigma Alpha Mu - OSU": "Greek house (dropped by rule)",
 "German House": "language/cultural house pin with no rental source",
 "Oxford Rentals Co.": "property_manager office (OSU in-network owner), not a building",
 "OSU Live": "property_manager office (Locations Ltd), not a building",
 "The Ohio State University Off-Campus Housing Network": "university office, not a building",
 "office space Archives": "commercial listing (wagsrealestate office space)",
 "The Grandview Heights Comm": "city government page, not a building",
 "Single Home": "single-family house listing",
 "Town Home": "single townhouse listing",
 "OSU Medical Center Apartments": "7rent generic 'OSU campus' page: no building identity",
 "Homes By Thrive - Founders": "for-sale homes, not rentals",
 "chathamandpark": "property_manager (Chatham & Park), not a building",
 "Fourth Street Residential": "property_manager (fourthstreetresidential.com 'property management'), not a building",
 "Tejas place": "personal pin, no source", "Tarek house": "personal pin, no source", "Taylor's house": "personal pin, no source",
 "Rowe House Rentals": "short-term rental operator", "Jungle House - Luxury Stays": "short-term rental operator",
 "Uptown Village Inc Ltd": "owner entity pin with no building source", "EcoKnox Exteriors": "non_residential (Knoxville contractor)",
 "Alexandria Colony": "pin with no site or listing; 2.7 km, not student-relevant",
 "Italian Village": "area name, not a building", "Cardington Flats": "pin with no site, no reviews; 2.5 km",
 "Dorris Apartment": "pin with no site, no reviews; 2.9 km", "Prescott": "Overture name only, no site, 2.4 km",
 "Charwalde": "pin with no site, 1 review; 2.5 km", "Victorian Manor Condo Associates": "condo owners' association, no rental source",
 "Yankee on High": "pin with 1 review, no site; 3.3 km", "Star King Apartments": "small building, no site, 3.1 km",
 "1770 North Star Rd Apartments": "small building, no site, 3.2 km", "The Dakota Condominium": "condo building known only from a for-sale realtor site",
 "Brugge Property Rentals": "property_manager, not a building", "Thurber Towers": "senior living (Ohio Living Westminster-Thurber)",
 "Summit Chase Condominiums": "condo owners' association site, 4.05 km: outside the student area",
 "The Windsor Retail": "commercial listing", "Studio Apartments": "single unit page (one studio), not a building",
 "Danbury Meadows Apartments Galloway, OH": "brokerage sale listing for a Galloway property (wrong town)",
 "The Willows Apartments Grove City, Ohio": "brokerage sale listing for a Grove City property (wrong town)",
 "Apartment Archives": "brokerage archive page", "OSU Off-Campus Student Housing Portfolio": "brokerage sale portfolio, not a building",
 "Ohio State University Five-Property Portfolio": "brokerage sale portfolio, not a building",
 "House of flies": "personal pin; 40 McMillen Ave is a brokerage sale listing only",
 "Dorm": "personal pin", "1st Place Realty": "property_manager office (1st Place Realty), not a building", "Lydia's Dorm": "personal pin",
}

PELLA = {"30 East Frambes Avenue": "https://pellaco.com/properties/campus-central/30-e-frambes-ave",
 "30 East Lane Avenue": "https://pellaco.com/properties/campus-northeast/30-e-lane-ave-apt-306",
 "90 East Fourteenth Avenue": "https://pellaco.com/properties/campus-central/90-e-14th-ave-1br",
 "112 West Lane Avenue": "https://pellaco.com/properties/campus-northwest/112-w-lane-ave-2br",
 "130 East Woodruff Avenue": "https://pellaco.com/properties/campus-central/130-e-woodruff-ave-2br",
 "198 East 16th Avenue": "https://pellaco.com/properties/campus-central/198-e-16th-ave",
 "188 West Patterson Avenue": "https://pellaco.com/properties/campus-northwest/180-188-w-patterson-ave-2br"}
NO_SITE = """285 East 14th Avenue|1919 Indianola Avenue|120 East 13TH Avenue|133 East Lane Avenue|100 Chittenden Avenue|44 West 9th Avenue|
1986 Indianola Avenue|253 East 19th Avenue|164 West Oakland Avenue|250 Chittenden Avenue|130 West Maynard Avenue|365 West 6th Avenue|
Terrace Place|Tompkins Studio|University Manors Ltd|Northwood Apartments|60 E Norwhich Apartments|The University Commons|
The York on High Loft and Brownstone Condominiums|Greystone Court Apartments|Heritage Apartments|Wonder Bread Lofts|Trolley Park Apartments|
Galion Flats|Metal Works|Vetro Lofts Condominium|Riverview Square Apartments|Ravine Ridge Apartments|350 East 12th Avenue|Metropolitan Condominiums|40 West""".replace("\n", "").split("|")
for n in NO_SITE:
    REJECT[n] = ("no own site and no manager page after the ladder (resolve_website probes, PM-site crawl, one web search: "
                 "only ILS / OSU-directory rows, which are lead lists): identity real but nothing publishable")
REJECT["Victorian Heritage"] = "income-restricted (subsidised family/senior) building, not student-relevant; no own site"
for n, u in PELLA.items():
    KEEP[n] = {"status": "KEEP_UNIT_SOURCE", "website_url": u, "manager": "Pella Company",
               "reason": "small building; only source is the manager's (Pella, OSU in-network) unit pages for this address"}
KEEP["Statehouse Norwich"] = {"website_url": "https://statehousecolumbus.com/properties/statehouse-norwich/", "reason": "operator page (tracking query string made the crawl return empty)"}
KEEP["Kramer Place"] = {"canonical_name": "The Flats at Kramer Place", "website_url": "http://www.kramerplacesn.com/", "building_type": "condo", "reason": "condo building own site (units sold; owner-rented)"}
KEEP["Grant Park Apartments"] = {"website_url": "http://www.grantparkohio.com/", "reason": "own site (renders in a browser), 1298 N Grant Ave"}

for n in ("Peake Apartments", "Concord Square Apartments", "Parkview Apartments"):
    REJECT[n] = "manager pages (metropolitanholdings.com) are 404 and the property list no longer names it; only ILS rows left: no first-party site"
REJECT["East 8th Flats"] = "the only website is a home builder's portfolio (jiangelo.com), not the building; no own site or manager page"
KEEP["Parkside On Pearl"] = {"website_url": "https://woodcompanies.com/parkside-on-pearl/", "reason": "Wood Companies building page"}
KEEP["The Dennison"] = {"website_url": "https://woodcompanies.com/apartments/789res/", "reason": "Wood Companies building page (789 Dennison)"}
KEEP["The Diplomat"] = {"website_url": "https://woodcompanies.com/the-diplomat-apartments/", "reason": "Wood Companies building page (Elijah 12-14; /apartments/the-diplomat-apartments/ 301s here)"}

REJECT["293 E 15th Ave"] = "only sources are a Hometeam home page and a 2017 brownma sale listing for 299 E 15th; no rental source for this address"

REJECT["Truberry on Summit"] = "condo construction page on the developer's home site (borror.com) only: no pricing, no building photos, no own site"

KEEP["Hubbard Park Place"] = {"website_url": "https://woodcompanies.com/hubbard-park-place-apartments/", "reason": "Wood Companies building page"}
KEEP["Brunner Building"] = {"website_url": "https://woodcompanies.com/brunner-building-apartments", "reason": "Wood Companies building page (/brunner-building/ redirects to the home page)"}

def default(b):
    n, w = b["canonical_name"], b.get("website") or ""
    if re.search(r"housing\.osu\.edu|osu\.edu/map|studentlife\.osu\.edu", w) or n in ("Student Housing", "The Ohio State University– University Housing"):
        return "REJECT_PROPERTY_ROW", "university residence hall (assigned on-campus housing, not rented off campus)"
    if set(b["source_families"]) <= {"reddit", "pm"} and "reddit" in b["source_families"] and b["dist_campus_m"] > 3500:
        return "REJECT_PROPERTY_ROW", f"named only in city-wide r/Columbus threads ({b.get('reddit_threads')}), {b['dist_campus_m']} m out: not a student-area building"
    if "brownma.com" in w:
        return "REJECT_PROPERTY_ROW", "only source is a commercial brokerage sale listing (brownma.com); no leasing site"
    if re.match(r"^\d", n):
        units, d = b.get("units_est") or 0, b["dist_campus_m"]
        fam = set(b["source_families"])
        if "wagsrealestate.com" in w or "dunkelco.com" in w:
            return "REJECT_PROPERTY_ROW", f"small plex leased by a general broker ({units} est. units, {d} m): house-scale, not a community"
        if d > 2000:
            return "REJECT_PROPERTY_ROW", f"small address-only building {d} m out (outside the University District)"
        if units >= 8 and ("manual" in fam or LEASING_PM.search(w)):
            return "KEEP", f"small apartment building (~{units} units from the footprint) leased by a University District PM / OSU directory"
        return "REJECT_PROPERTY_ROW", f"house-scale ({units} est. units from the footprint): single home / double, not a building community"
    return "REJECT_PROPERTY_ROW", "not verified as a rentable community (no own site or leasing page found in review)"

out, seen = [], set()
for b in ranked:
    n = b["canonical_name"]
    key_at = f"{n}@{(b.get('address') or '').split(',')[0]}"
    if n in seen:          # same-name second row: alias by address key
        pass
    if key_at in ALIAS or (n in ALIAS and n not in seen):
        tgt = ALIAS.get(key_at) or ALIAS[n]
        out.append({"original_name": n, "status": "ALIAS_TO", "alias_to": tgt, "reason": "duplicate row of the same building (same address / operator page)"})
    elif n in REJECT:
        out.append({"original_name": n, "status": "REJECT_PROPERTY_ROW", "reason": REJECT[n]})
    elif n in KEEP or n in NAMED_KEEP:
        if n in seen:
            continue
        out.append({"original_name": n, "status": "KEEP", **({"reason": "named community: own site or Google listing with this address"} | KEEP.get(n, {}))})
    else:
        st, why = default(b)
        if n in seen:
            continue
        out.append({"original_name": n, "status": st, "reason": why})
    seen.add(n)
out.append({"original_name": "Somerset Square Apartments", "status": "ADD", "property_address": "1751 Kenny Road, Columbus, OH 43212", "lat": 39.994949, "lng": -83.035289, "neighborhood": "Lane Avenue West", "miss_cause": "no_coords_in_discovery", "website_url": "https://www.somersetsquareapartments.com/", "reason": "OSU in-network owner; directory row 22018 at 1751 Kenny Rd (marker coords); no Places/NAD hit"})
out.append({"original_name": "8th and High Apartments", "status": "ADD", "property_address": "1455 N High St, Columbus, OH 43201", "website_url": "https://8thandhighapartments.com/", "lat": 39.992107, "lng": -83.007138, "neighborhood": "University District", "building_type": "apartment", "miss_cause": "typed_dorm_dropped_by_select_roster", "aliases_add": ["8th and High"], "reason": "OSU in-network owner (directory row 20855, 1455 N High St); own site; 101 Google reviews; Places typed it dorm so select_roster dropped it"})
out = [r for r in out if not (r["status"] == "ALIAS_TO" and r["alias_to"] == r["original_name"])]
missing = [n for n in list(KEEP) + NAMED_KEEP if n not in {b["canonical_name"] for b in ranked}]
json.dump({"_comment": "Hand review of every ranked OSU row, 2026-12-14 (gen_resolutions.py). KEEP / ALIAS_TO / REJECT_PROPERTY_ROW with reasons. Residence halls, Greek and scholarship houses, PM offices, brokerage sale listings, house-scale plexes and non-residential pins are dropped.",
           "resolutions": out}, open(D / "resolutions.json", "w"), indent=1)
from collections import Counter
print(Counter(r["status"] for r in out), "missing names:", missing)
