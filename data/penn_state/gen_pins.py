"""Manager pins for Penn State -> cache/pins_manager.json {objectID: {backend,url,params}}. Own sites: own_pins.py / enrich_listings. Run after run_roster.sh."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
from enrich_site import slugify
R = json.load(open(D / "roster_final.json")); M = {m["name"]: m for m in json.load(open(D / "cand_manual.json"))}
AS = "https://www.apartmentstore.com/locations/state-college/?s_market=state-college"
AR = "https://www.arpm.com/property/{}/"; CO = "https://continentalre.appfolio.com/listings"; PM = "https://www.rentpmistatecollege.com/property/{}/"
CP = "https://www.continentalrealestate.net/"
def tr(**k): return k
ap = lambda n: ("aptstore_catalog", AS, {"post_name": n})
ar = lambda *s: ("arpm_floor_table", AR.format(s[0]), {"urls": [AR.format(x) for x in s]} if len(s) > 1 else {})
co = lambda *a: ("appfolio_units", CO, {"address_match": list(a), "split_listings": True})
def comb(*s): return ("combined_listings", s[0][1], {"sources": [dict(backend=b, url=u, params=p) for b, u, p in s]})
CFGRX = r"(?:(?P<beds>\d) bed|(?P<name>Studio)) ?/ ?(?P<baths>[\d.]+) bath"
def lay(slug, a="Unit Configurations", b="Utilities Included"):   # layouts the manager's page names; it prints no rent
    return ("text_rows", CP + slug, {"section": [a, b], "patterns": [
        {"pattern": r"(?P<beds>[1-9]) bed ?/ ?(?P<baths>[\d.]+) bath", "label": "{beds} Bedroom / {baths} Bath"},
        {"pattern": r"(?:Studio|0 bed) ?/ ?(?P<baths>[\d.]+) bath", "label": "Studio / {baths} Bath", "beds": 0}], "note": "layout named on the manager's page; no rent printed"})
def pref(c, slug):   # live units first; the layouts only when none is listed
    b, u, p = lay(slug); return (b, u, dict(p, prefer=dict(backend=c[0], url=c[1], params=c[2])))
def gn(slug):
    one = r"(?P<name>(?:Deluxe |Large )?(?P<beds>\d) Bedrooms?(?:, (?P<baths>\d) Bath(?:room)?s?)?, Up to \d Tenants)(?: \(only \d+ of these available\))? \$(?P<price>[\d,]+)(?:\.00)?/month"
    n = "whole apartment, shared between all roommates"
    return ("text_rows", f"https://www.gnrealty.com/{slug}", {"patterns": [
        {"pattern": r"Unavailable for 2027-2028 " + one, "note": "leased for 2027-2028 (price as still shown on the page)"},
        {"pattern": r"(?<!Unavailable for 2027-2028 )(?<!Deluxe )(?<!Large )" + one, "note": "2027-2028 rate"}], "note": n})
L_ = "leased (price as still shown on the page)"
def pmi(slug, *pats):
    """PMI prints one building figure. pats: (name, beds, regex, basis); none -> the building range."""
    P = []
    if not pats: pats = [("Building range, all floor plans", "", None, None)]
    for nm, bd, rx, ba in pats:
        rx = rx or r"\$(?P<price>[\d,]+)(?: - \$(?P<price_hi>[\d,]+))? Per Month"
        for full in (True, False):
            P.append({"pattern": r"View Full Map " + ("" if full else "(?!Fully Leased)") + (r"Fully Leased " if full else "") + r".{0,6000}?" + rx, "name": nm, "beds": bd,
                      "price_basis": ba or "advertised_range", "note": L_ if full else ""})
    return ("text_rows", PM.format(slug), {"patterns": P})
S = "Studio"
PINS = {
 "Hetzel Plaza": comb(ar("hetzel-plaza"), ap("hetzel-plaza"), co("500 E College Ave")), "University Towers": comb(ar("university-towers"), co("458 E College Ave"), ap("university-towers")),
 "Penn Tower": comb(ar("penn-tower"), co("255 E Beaver Ave")), "Beaver Terrace": comb(ar("beaver-terrace"), co("456 E Beaver Ave"), ("text_rows", "https://www.westcollegerealty.com/456-east-beaver.html",
     {"patterns": [{"pattern": r"1-Bedroom, 1 Bath Apartment\..{0,120}?\$(?P<price>[\d,]+) for 2 people.{0,40}?\(Rented\)", "name": "1-Bedroom, 1 Bath Apartment (West College Realty)", "beds": 1, "baths": 1, "note": L_},
                   {"pattern": r"1-Bedroom, 1 Bath Apartment\..{0,120}?\$(?P<price>[\d,]+) for 2 people\.(?!.{0,40}\(Rented\))", "name": "1-Bedroom, 1 Bath Apartment (West College Realty)", "beds": 1, "baths": 1}]})),
 "Armenara Plaza": comb(ar("armenara-plaza"), co("131 Sowers St")), "University Gateway": comb(ar("university-gateway"), co("616 E College Ave")), "Atherton House": comb(ar("atherton-house"), co("415 S Atherton St")),
 "Barcroft": comb(ar("barcroft"), co("522 E College Ave")), "Beaver Plaza": comb(ar("beaver-plaza"), co("222 W Beaver Ave")),
 "Regency Square": comb(ar("regency-square"), ("text_rows", "https://www.westcollegerealty.com/200-highland-avenue.html", {"patterns": [
     {"pattern": r"1-Bedroom 1 Bath unit\. \$(?P<price>[\d,]+)(?:\.00)? Rented", "name": "1-Bedroom 1 Bath unit (West College Realty)", "beds": 1, "baths": 1, "note": L_},
     {"pattern": r"1-Bedroom 1 Bath unit\. \$(?P<price>[\d,]+)(?:\.00)?(?! Rented)", "name": "1-Bedroom 1 Bath unit (West College Realty)", "beds": 1, "baths": 1}]})),
 "321-333 S Atherton": ar("321-s-atherton-st", "327-s-atherton-st", "333-s-atherton-st"),
 "Pugh Centre": ar("pugh-centre"), "The Edge": ar("the-edge"), "Jeramar Plaza": ar("jeramar-plaza"), "Campus Tower": ar("campus-tower"), "Centre Court": ar("centre-court"),
 "PepperMill": ("text_rows", "https://www.peppermill.rent/floor-plans.php", {"patterns": [{"pattern": r"Studio Rental Rate Starting at: \$(?P<price>[\d,]+)", "name": "Studio", "beds": 0}, {"pattern": r"1 Bedroom Rental Rate Starting at: \$(?P<price>[\d,]+)", "name": "1 Bedroom", "beds": 1}],
     "price_basis": "advertised_from", "note": "maximum 2 people, utilities included"}),
 "Hemmingway Place": ("text_rows", "https://www.hemmingwayplace.com/plans-information/", {"patterns": [{"pattern": r"(?P<name>Building [A-E](?: & E)?) \((?P<sqft>[\d,]+) sq ft\) \$(?P<price>\d+)/?mo , (?P<beds>\d) Bedroom", "label": "{name} townhome"}], "note": "monthly rate incl. water, sewer, trash"}),
 "Blue Course Commons": ("text_rows", "https://www.livebluecourse.com/floor-plans/", {"patterns": [{"pattern": r"(?P<name>3 Bedroom(?: w/ Den)?) 3-Beds \| (?P<baths>[\d.]+)-Baths \| 0 SQ FT Starting at \$(?P<price>[\d,]+)", "beds": 3}], "price_basis": "advertised_from", "note": "per person (the site leases private bedrooms on individual leases)"}),
 "The Allenway": ("text_rows", "https://theallenway.com/apartments/", {"patterns": [{"pattern": r"Two Bedrooms (?P<sqft>\d{3}) – [\d,]+ sq\. ft Rental Rates From \$(?P<price>\d+)-\$(?P<price_hi>\d+)", "name": "Two Bedroom", "beds": 2},
     {"pattern": r"One Bedrooms (?P<sqft>\d{3}) – [\d,]+ sq\. ft\. Rental Rates From \$(?P<price>\d+)-\$(?P<price_hi>\d+)", "name": "One Bedroom", "beds": 1}, {"pattern": r"Efficiency (?P<sqft>\d{3}) – [\d,]+ sq\.ft\. Rental Rates From \$(?P<price>\d+)-\$(?P<price_hi>\d+)", "name": "Efficiency", "beds": 0}], "price_basis": "advertised_range"}),
 "Marion Place": ("text_rows", "https://marionplace.com/apartments/", {"patterns": [{"pattern": r"Two Bedrooms Rental rates range from \$(?P<price>\d+)-\$(?P<price_hi>\d+)", "name": "Two Bedroom", "beds": 2}, {"pattern": r"One Bedrooms Rental rates range from \$(?P<price>\d+)-\$(?P<price_hi>\d+)", "name": "One Bedroom with Home Office", "beds": 1}], "price_basis": "advertised_range"}),
 "The Porch": ("text_rows", "http://trouthousing.com/index.html", {"patterns": [{"pattern": r"The Porch 234 - 240 East Foster Avenue (?P<concession>)July 21, 2027 to July 7, 2028 \$(?P<price>\d+) inclusive Beds (?P<beds>\d+) Baths (?P<baths>\d+)", "name": "Whole building (12 beds, up to 22 people), inclusive", "note": "manager's page: completely rented for 2027 to 2028 (price as still shown on the page)"}]}),
 "Beaver Gardens": ("text_rows", "http://beavergardens.com/Rates.html", {"patterns": [{"pattern": r"(?P<name>Unit [A-C] – (?P<beds>\d) Bedroom (?:Patio Townhouse|House)) \((?P<concession>)Not available for 2027-2028", "note": "leased for 2027-2028; no rent printed"}, {"pattern": r"(?P<name>Unit [A-C] – (?P<beds>\d) Bedroom (?:Patio Townhouse|House))(?! \(Not)", "note": "no rent printed"}]}),
 "Houseasaurus": None,
 "Concourse Plaza": ("text_rows", "https://www.westcollegerealty.com/305-333-west-hamilton-avenue.html", {"patterns": [{"pattern": r"36 units, 2 Bedroom, 1 Bath apartments \$(?P<price>[\d,]+)(?:\.00)? for 2 people", "name": "2 Bedroom, 1 Bath", "beds": 2, "baths": 1}], "note": "whole apartment, 2 people"}),
 "Americana House": pmi("americana-house", ("Studio", 0, r"Studio Rent is \$(?P<price>[\d,]+)", "base"), ("One Bedroom", 1, r"One Bedroom floorplans are \$(?P<price>[\d,]+)-\$(?P<price_hi>[\d,]+)", None), ("Two Bedroom", 2, r"Two Bedroom floorplans are \$(?P<price>[\d,]+)", "base")),
 "Laurel Terrace": pmi("laurel-terrace", ("Building range, studio to 1 bedroom", "", None, None)), "Dorchester House": pmi("dorchester-house", (S, 0, None, None)), "Foster Arms": pmi("foster-arms", (S, 0, None, "base")), "Fraser House": pmi("fraser-house-downtown-state-college", ("1 Bedroom", 1, None, "base")),
 "Hamilton Court": pmi("hamilton-court", ("Building range, studio to 2 bedrooms", "", None, None)), "301 South Atherton": pmi("301-south-atherton", ("Building range, studio to 1 bedroom", "", None, None)), "220 E Hamilton Ave": pmi("220-east-hamilton", ("1 Bedroom", 1, None, "base")),
 "Ashwicken Court": pmi("ashwicken-court", ("Building range, 1 and 3 bedrooms", "", None, None)), "128 N Gill St": pmi("128-north-gill-street", ("Building range, studio to 2 bedrooms", "", None, None)), "Highlandon Court": pmi("highlandon-court", ("Building range, 2 and 3 bedrooms", "", None, None)),
 "Bayfield Court": pmi("bayfield-court", ("2 Bedroom townhouse", 2, None, None)), "Farmstead Lane Apartments": pmi("farmstead-lane", ("Building range, 1 and 2 bedrooms", "", None, None)), "Park Forest Villas": pmi("park-forest-villas", ("Building range, 1 and 2 bedrooms", "", None, None)),
 "Longmeadow Townhomes": pref(co("116 Edith St"), "property---longmeadow"), "Lions Gate": pref(co("424 Waupelani Dr"), "property---lions-gate"), "126 E Nittany Ave": pref(co("126 E Nittany Ave"), "property---126-e-nittany-avenue"),
 "164 E McCormick Ave": pref(co("164 E McCormick Ave"), "property---164-mccormick-avenue"), "Towneview": pref(co("200 Bradley Ave"), "property---towneview"), "Teaberry Ridge": pref(co("1120 Teaberry Ln"), "property---teaberry-ridge"),
 "Biscayne/Sarasota": pref(co(*[f"{n} W College Ave" for n in range(703, 722, 2)]), "property---703-721-w-college-ave--biscayne-apartments"), "234-240 S Barnard St": co("234 S Barnard St", "236 S Barnard St", "238 S Barnard St", "240 S Barnard St"),
 "Stone Glenn": co("1730 Bristol Ave"), "215 E Calder Way": co("215 E Calder Way", "212 E College Ave"),
}
for g, s in {"The Graduate": "the-graduate", "Park Place": "park-place", "The Lion": "the-lion", "GN Centre": "gn-centre", "Burrowes Corner": "burrowes-corner", "Town Square": "town-square", "East Side Apartments": "east-side"}.items(): PINS[g] = gn(s + "-floor-plans")
# Nevins: every building page prints one whole-unit price per plan ("(Entire Unit)") with "Not Available" inside the plan's block (East Foster: above it). Read politely: the Duda host resets connections after quick reads.
NVX = r"(?:(?!Entire Unit|Utilities Landlord|Photo Gallery).)*?"
def nv(slug, first_na=False):
    L = []
    for nm, bd in ((r"(?P<name>(?P<beds>\d) Bedrooms?", {}), (r"(?P<name>Studio", {"beds": 0})):
        for fr, pb in ((" Starting at", {"price_basis": "advertised_from"}), ("", {})):
            N = nm + r"(?: (?!Bedroom|Slide|Button|Starting)[^$ ]+){0,12}?)(?: -)?" + fr + r" \$(?P<price>[\d,]+) \(?Entire Unit\)?"; x = {**bd, **pb}
            if first_na: L.append({"pattern": "Not Available " + N, "note": "leased (price as still shown on the page)", **x}); continue
            L += [{"pattern": N + NVX + "Not Available", "note": "leased (price as still shown on the page)", **x}, {"pattern": N + r"(?!" + NVX + "Not Available)", **x}]
    return ("text_rows", f"https://www.apartmentsstatecollege.com/{slug}", {"patterns": L, "note": "whole unit; manager's current price list", "delay_s": 10})
for n, a in {"Aurum": "aurum-building-apartments", "Highland Tower": "highland-towers-apartments", "Cedar Lofts": "cedar-lofts", "Cedar Lofts East": "cedar-lofts-east", "Fairview Apartments": "fairview", "Executive House": "executive-house",
             "West Beaver Complex": "west-beaver-townhomes", "Farmstead Townhomes": "farmstead-lane-townhomes", "Park Lane Apartments": "park-lane", "Waupelani Lofts": "waupelani-lofts", "The Lofts": "the-lofts-apartments", "Park Forest Apartments": "park-forest-apartments"}.items(): PINS[n] = nv(a)
PINS["East Foster Townhomes"] = nv("east-foster-townhomes", True)
ET = "https://ethosresidential.appfolio.com/listings"
for n, a in {"College Park": "415 W College Ave", "Penny": "1013 S Allen St", "Allegory": "917 S Allen St", "Mount Nittany": "1006 S Pugh St"}.items():
    PINS[n] = ("appfolio_units", ET, {"address_match": [a], "split_listings": True, "price_match": [[r"\$([\d,]+)/unit", "whole apartment"]]})
for n, a in {"203 E Fairmount": ["203 E Fairmount Ave", "203 E Fairmount"], "235 E Fairmount": ["235 E Fairmount Ave", "235 E Fairmount"], "112 W Hamilton Ave": ["112 W Hamilton Ave"], "Pugh Waring McCormick Apartments": ["203 E McCormick Ave", "221 E McCormick Ave", "913 S Pugh St"]}.items():
    PINS[n] = ("appfolio_units", "https://fairmount.appfolio.com/listings", {"address_match": a, "split_listings": True})
WS = "https://westsidevillage.appfolio.com/listings"     # portal of rentwestsidevillage.com/availability (seen in the rendered page 2026-12-15 evening)
for n, a in {"The Sanderling": ["616 W College Ave"], "615 Clay Lane": ["615 Clay Ln", "122 N Gill St"], "619 W College Ave": ["619 W College Ave"], "131 N Sparks St": ["131 N Sparks St"], "127 N Sparks St": ["127 N Sparks St", "129 N Sparks St"],
             "633 W College Ave": ["633 W College Ave"], "248-256 S Burrowes St": ["248 S Burrowes St", "250 S Burrowes St", "254 S Burrowes St", "256 S Burrowes St"], "400-406 S Allen St": ["400 S Allen St", "404 S Allen St", "406 S Allen St"],
             "224-226 S Barnard St": ["224 S Barnard St", "226 S Barnard St"], "124 N Gill St": ["124 N Gill St", "125 Orange Alley"], "623 W College Ave": ["623 W College Ave"], "639 W College Ave": ["639 W College Ave"], "129 S Sparks St": ["129 S Sparks St"], "238 E Fairmount Ave": ["238 E Fairmount"]}.items():
    PINS[n] = ("appfolio_units", WS, {"address_match": a, "split_listings": True})
# Hendricks Investments (Marvin Gardens and others): availability.html holds old rows inside HTML comments; only the rows a visitor sees are used
HA, HP = "http://www.noahsarkinvestments.com/availability.html", "http://www.noahsarkinvestments.com/properties.html"
PINS["Marvin Gardens"] = ("text_rows", HA, {"patterns": [{"pattern": r"Marvin Gardens \$(?P<price>[\d,]+)\.00 \d (?P<beds>\d) (?P<baths>[\d.]+)", "label": "{beds} Bedroom / {baths} Bath"}], "note": "whole unit; on the manager's current availability page"})
PINS["309 W Beaver Ave"] = ("text_rows", HA, {"patterns": [{"pattern": r"309 W Beaver Ave (?P<name>#\d) \((?P<m>June|July|August)\) \$(?P<price>[\d,]+)\.00 \d (?P<beds>\d) (?P<baths>[\d.]+)", "label": "Unit {name} (from {m})"}], "note": "whole unit; on the manager's current availability page"})
for n in ("123 W Nittany Ave", "126 E Fairmount Ave", "1210 N Atherton St"):
    PINS[n] = ("text_rows", HP, {"patterns": [{"pattern": re.escape(n) + r" \d (?P<beds>\d) (?P<baths>[\d.]+) ", "label": "{beds} Bedroom / {baths} Bath"}], "note": "layout named on the manager's property list"})
def psu(slug, *more): return ("text_rows", f"https://psuhouses.com/{slug}/", {"patterns": [{"pattern": r"(?P<name>(?:Units? )?#\d+(?: & #\d+)?) Bedrooms ?: (?P<beds>\d) \| Bathrooms: (?P<baths>[\d.]+) Size: \d+ Tenants? \| Rent ?: \$(?P<price>[\d,]+)"}], "note": "whole unit, 2027-28 rent"})
PH = "https://psuhouses.com/housing/"
PINS.update({"127 S Barnard St": psu("127-s-barnard-st-2"), "632 W College Ave": psu("632-w-college-ave"),
 "220 E Nittany Ave": ("text_rows", PH, {"patterns": [{"pattern": r"220 E Nittany Ave\. \| Units: 8 \| Capacity: 12\+ 2027-28 Rent: \$(?P<price>[\d,]+)", "name": "Whole building (8 units on one lease, up to 12 people)", "note": "whole building, 2027-28 rent"}]}),
 "427-435 W Beaver Ave": ("text_rows", PH, {"patterns": [{"pattern": r"427 W\. Beaver Avenue \| Units: 1 \| Capacity: 4 2027-28 Rent: \$(?P<price>[\d,]+)", "name": "427 W Beaver (3 bedroom, 1.5 bath)", "beds": 3, "baths": 1.5}, {"pattern": r"433 W Beaver Ave \| Units: 1 \| Capacity: 3 2027-28 Rent: \$(?P<price>[\d,]+)", "name": "433 W Beaver (3 bedroom, 1.5 bath)", "beds": 3, "baths": 1.5},
   {"pattern": r"435 W Beaver Ave \| Units: 1 \| Capacity: 5 2027-28 Rent: \$(?P<price>[\d,]+)", "name": "435 W Beaver (4 bedroom, 1.5 bath)", "beds": 4, "baths": 1.5}], "note": "whole unit, 2027-28 rent"})})
out, none = {}, []
for b in R:
    n, w = b["canonical_name"], b.get("website") or ""; p = PINS.get(n)
    if n not in PINS:
        s = w.rstrip("/").rsplit("/", 1)[-1]; st = (b["address"] or "").split(",")[0]
        if "arpm.com/property/" in w: p = ar(s)
        elif "apartmentstore.com/locations" in w: p = ap([s, "penn-state-house"] if s == "penn-state-apartments" else s)
        elif "continentalrealestate" in w: p = co(st)
        elif "ethosresidential" in w or "fairmountpm" in w: print("missing", n)
    (out.__setitem__(slugify(n), dict(backend=p[0], url=p[1], params=p[2])) if p else none.append(n))
print(len(out), "manager pins; unknown names in PINS:", [n for n in PINS if n not in {b["canonical_name"] for b in R}])
json.dump(out, open(D / "cache/pins_manager.json", "w"), indent=1, ensure_ascii=False)
