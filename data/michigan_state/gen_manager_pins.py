"""Listing pins for the buildings of local managers -> manager_pins.json; --merge writes them into listing_config.json (locked)."""
import hashlib, json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; DATE = "2026-12-15"; sys.path.insert(0, str(D.parents[1] / "aggregator"))
from enrich_site import slugify
B = {b["canonical_name"]: b for b in json.load(open(D / "roster_enrich.json"))}; out = []
def pin(name, backend, url, params, st="manager_site"):
    b = B[name]; core = json.dumps([backend, url, {k: v for k, v in params.items() if k != "location_filter"}], sort_keys=True)
    out.append({"objectID": slugify(name), "property_name": name, "address": b["address"], "building_type": b["building_type"], "source_id": "src_" + hashlib.sha1(core.encode()).hexdigest()[:8],
                "backend": backend, "url": url, "params": params, "detected_at": DATE, "extractor_type": "http", "source_type": st, "locked": True, "locked_from": f"michigan_state_live_verified_{DATE}"})
# CCM: RentManager feed
for n, a in {"1200 E Grand River": "1200 GRAND RIVER", "241 Louis": "241 LOUIS", "348 Oakhill": "348 OAKHILL", "240 E Michigan": "240 MICHIGAN", "215 Louis": "215 LOUIS", "137 Louis": "137 LOUIS", "431 Abbot": "431 ABBOT",
             "421 Abbot": "421 ABBOT", "133 Durand": "133 DURAND", "316 Gunson": "316 GUNSON", "513 Hillcrest": "513 HILLCREST", "335 Linden": "335 LINDEN", "915 Lilac": "915 LILAC", "609 W Grand River": "609 GRAND RIVER"}.items():
    pin(n, "rentmanager_units", "https://ccmleasing.com/property-listings/", {"corpid": "crmc", "address_match": [a]})
# Cron: one price line per bed type, whole apartment per month, "FULL FOR 2027-28" when leased
W = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
def cron(name, path, pats):
    pin(name, "text_rows", "https://www.cronmgt.com/" + path, {"patterns": [dict({"price_basis": "advertised_from"}, **p) for p in pats], "note": "whole apartment per month, 2027-28 lease", "empty_label": "building page loaded; no price is printed today"})
P = r"\s*[-–]\s*\$(?P<price>[\d,]+)(?:\s*[-–]\s*\$?(?P<price_hi>[\d,]+))?\s*/\s*mo"; F = r"\s*[-–]\s*FULL FOR 2027-28"
def bed(w, label=None, mid="", **k):   # priced line + the same line when it says FULL
    l = label or f"{W[w]} Bedroom"; h = rf"{w} bedroom{mid}"
    return [dict(pattern=h + P, name=l, beds=W[w], **k), dict(pattern=h + F, name=l, beds=W[w], price_basis="base", note="full for 2027-28", **k)]
SF = r"\s*\((?:approx\s*|over\s*)?(?P<sqft>[\d,]+)(?:-[\d,]+)?\s*sf\)"
cron("Treehouse West", "thw", [dict(pattern=r"FULL FOR 2027-28 JUST STEPS", name=n, beds=b, price_basis="base", note="full for 2027-28") for n, b in (("Studio", 0), ("2 Bedroom", 2))])
cron("Treehouse South", "treehouse-south", [dict(pattern=r"FULL FOR 2027-28 JUST STEPS", name="3 Bedroom", beds=3, price_basis="base", note="full for 2027-28")])
cron("Treehouse West II", "thw2", [dict(pattern=r"Licensed for up to 4\s*-\s*\$(?P<price>[\d,]+)-(?P<price_hi>[\d,]+)/mo", name="4 Bedroom", beds=4)])
cron("Treehouse North", "treehouse-north", bed("two", mid=r"-\s*Lic\. 2") + bed("three", mid=r"-\s*lic\. 3"))
cron("The Avenue", "the-avenue", [dict(pattern=r"Lic\. for 2\s*-\s*\$(?P<price>[\d,]+)-(?P<price_hi>[\d,]+)/mo", name="1 Bedroom", beds=1)])
cron("Maplewood Apartments", "maplewood", [dict(pattern=r"Licensed for 2\s*-\s*\$(?P<price>[\d,]+)/mo", name="1 Bedroom", beds=1)])
cron("Stonehouse Village", "stonehouse-village", bed("one", mid=SF) + [dict(pattern=r"Two Bedroom \(ALL FLOOR PLANS OVER (?P<sqft>\d+) SF\)" + P, name="2 Bedroom", beds=2), dict(pattern=r"Two Bedroom/Two Story Loft \(OVER (?P<sqft>\d+) SF\)" + F, name="2 Bedroom Two-Story Loft", beds=2, price_basis="base", note="full for 2027-28")])
cron("Stonehouse Village II", "stonehouse-village-ii", [dict(pattern=r"Licensed for 2\s*-\s*\$(?P<price>[\d,]+)/mo", name="1 Bedroom", beds=1)])
cron("Campus Gate", "campus-gate", bed("four") + bed("four", "4 Bedroom Premium", " premium") + bed("five"))
cron("The Residences", "residences", bed("one", mid=SF) + bed("two", mid=r"\s*\([\d,]+-[\d,]+ sf\)") + bed("three", mid=SF))
cron("St. Anne Lofts", "stanne", [dict(pattern=r"Luxury Studio\s*\$(?P<price>[\d,]+)-(?P<price_hi>[\d,]+)/mo", name="Luxury Studio", beds=0), dict(pattern=r"Executive One Bedroom\s*\$(?P<price>[\d,]+)(?:-(?P<price_hi>[\d,]+))?/mo", name="Executive One Bedroom", beds=1),
     dict(pattern=r"(?P<name>Exclusive Two Bedroom)s?\s*\$(?P<price>[\d,]+)(?:-(?P<price_hi>[\d,]+))?", beds=2), dict(pattern=r"Four Bedroom Penthouse full", name="Four Bedroom Penthouse", beds=4, price_basis="base", note="full for 2027-28")])
cron("565 Building", "565-building", bed("one") + bed("two", "2 Bedroom / 1 Bath", r",? one bath") + bed("two", "2 Bedroom / 2 Bath Premium", r",? two bath premium") + bed("three") + bed("three", "3 Bedroom Premium", " premium"))
cron("The Element", "the-element", bed("two", "2 Bedroom / 2 Bath", r",? two full bath", baths=2))
cron("Fairway Lane Apartments", "fairway-lane", [dict(pattern=r"Three Bedroom: Available \$(?P<price>[\d,]+)/mo NOW", name="3 Bedroom (now)", beds=3, price_basis="base")] +
     [dict(pattern=rf"{w} Bedroom: Full at this time", name=f"{n} Bedroom", beds=n, price_basis="base", note="full at this time") for w, n in (("One", 1), ("Two", 2))])
# Prime Housing Group: one Fall 2027 table, "prices are per apartment, not per person"; 12-payment rent kept, 9-payment in the note
for n, w in {"Beal Street Apartments": "Beal", "Stoddard Apartments": "Stoddard", "Cedarbrook Apartments": "Cedarbrook", "Lowebrook Apartments": "Lowebrook", "Riverside East and West": "Riverside East & West", "Norwood Apartments": "Norwood",
             "Cedarview West": "Cedarview West", "Cedarview East": "Cedarview East"}.items():
    pats = []
    for k, sec, nxt in ((1, "1 Bedroom Apartments", "2 Bedroom Apartments"), (2, "2 Bedroom Apartments", "3 Bedroom Apartment"), (3, "3 Bedroom Apartment", "© Prime")):
        pre = rf"{sec} Max Occupants(?:(?!{nxt}).)*? {re.escape(w)} \d (?:People|Person)(?P<st> – Studio)? (?:N/A|\$[\d,]+(?:-\$?[\d,]+)?) "
        nm = "Studio" if w.startswith("Riverside") and k == 1 else f"{k} Bedroom"; bd = 0 if nm == "Studio" else k
        pats += [dict(pattern=pre.replace("(?P<st>", "(?:") .replace(") (?:N/A", ")? (?:N/A").replace(")??", ")?") + r"\$(?P<price>[\d,]+)(?:-\$?(?P<price_hi>[\d,]+))? (?P<concession>\d+ left|Fall 2027|May 2027)", name=nm, beds=bd, price_basis="advertised_from"),
                 dict(pattern=pre.replace("(?P<st>", "(?:").replace(") (?:N/A", ")? (?:N/A").replace(")??", ")?") + r"N/A Full", name=nm, beds=bd, price_basis="base", note="full for fall 2027")]
    pin(n, "text_rows", "https://primehousinggroup.com/pricing-snapshot/", {"patterns": pats, "note": "per apartment, 12 payments, Fall 2027", "empty_label": "manager's Fall 2027 table loaded; building not priced today"})
# MTH: AppFolio portal (address_match); 2+ bed ads at Abbot Manor, NOCA and The Cottages are priced per person (see test_mth_basis in STATUS)
MTH = "https://mth.appfolio.com/listings"
for n, a in {"Highland Apartments": ["144"], "Pleasant View": ["315 W Grand River Ave"], "1410 Old Canton": ["1410 Old Canton Ln"], "Waterfront Apartments": ["1600 E Grand River Ave"], "Abbot Manor": ["910 Abbot Rd"], "NOCA Lofts": ["16820 Chandler Rd"],
             "The Cottages at NOCA": ["3945 Hunsaker Dr"], "Walden Woods": ["2345 N Harrison Rd"], "Parkside Apartments": ["1224 E Saginaw", "1224 E Saginaw St"], "3106 Holiday Apartments": ["3106 Holiday Dr"], "Brentwood Apartments": ["2928"],
             "Times Square Apartments": ["5177 Marsh Rd"], "Forestview Apartments": ["1373 Montgomery"]}.items():
    p = {"portal": MTH, "address_match": a, "split_listings": True}
    if n in ("Abbot Manor", "NOCA Lofts", "The Cottages at NOCA"): p["per_person_match"] = r"\b[2-5] bd /"
    pin(n, "appfolio_units", MTH, p)
# Hagan: live availability sheet (CSV), then the building page for layouts
HS = "https://www.hrirentals.com/"
CSV = re.search(r'https://docs\.google\.com/[^"\'\s<>]+?/pub', open(D / "cache/mgr/hagan_list.html").read() + open(D / "cache/mgr/hagan_sheet.html").read())
json.dump([CSV and CSV.group(0)], open(D / "cache/hagan_csv_url.json", "w"))
if CSV:
    U = CSV.group(0) + "?gid=0&single=true&output=csv"
    for n, a in {"Dean Apartments": r"427 Grove", "125 N Hagadorn": r"125 N\. Hagadorn", "Durand Apartments": r"(?:122|128|134) Durand", "136 Durand": r"136 Durand", "Appletree Apartments": r"126 Orchard", "911 E Grand River": r"911 E\. Grand River", "Albert Townhomes": r"(?:517|527|537) Albert"}.items():
        pin(n, "text_rows", U, {"patterns": [dict(pattern=rf"(?P<name>{a}[^,$\"]*),\s*\"?\$(?P<price>[\d,]+)\"?,\s*\d+,\s*(?P<baths>[\d.]+),\s*\"?(?:(?P<beds>\d) bed|Studio)", price_basis="listed_unit")], "note": "whole apartment per month, 2027-28", "empty_label": "manager's availability sheet loaded; no unit of this building on it today"})
HAGAN_URL = {k: f"https://www.hrirentals.com/{k}.html" for k in ("126Orchard", "136Durand", "911", "Albert-Townhomes", "DurandApartments")}
# HAGAN LAYOUTS: the building page names the bed types; used when the sheet has no vacancy there (params.prefer = the sheet)
HL = {"Appletree Apartments": ("126Orchard", [(1, ""), (2, ""), (4, ""), (5, "")], r"1, 2, 4 & 5 bedroom apartments"), "136 Durand": ("136Durand", [(4, ""), (2, "")], r"4 bedroom units, as well as a 4 bedroom apartment, and a 2 bedroom"),
      "911 E Grand River": ("911", [(2, 1)], r"2 Bedroom 1 Bathroom"), "Albert Townhomes": ("Albert-Townhomes", [(7, "")], r"Albert Townhomes - East \(7 bedrooms"), "Durand Apartments": ("DurandApartments", [(4, 2)], r"\(4\) 4 bedroom, 2 bathroom apartments")}
for q in out:
    if q["property_name"] in HL:
        f, L, rx = HL[q["property_name"]]; u = HAGAN_URL[f]
        pats = [dict(pattern=rx, name=f"{n} Bedroom", label=f"{n} Bedroom", beds=n, **({"baths": b} if b else {})) for n, b in L]
        if f == "DurandApartments": pats += [dict(pattern=r"newly renovated 2 & 3 bedroom apartments", name=f"{n} Bedroom", label=f"{n} Bedroom", beds=n) for n in (2, 3)]
        if f == "Albert-Townhomes": pats = [dict(pattern=r"Albert Townhomes - (?P<name>\w+) \((?P<beds>\d) bedrooms", label="{name}: {beds} Bedroom townhome")]
        prev = {"backend": "text_rows", "url": q["url"], "params": {k: v for k, v in q["params"].items() if k != "empty_label"}}
        q.update(url=u, params={"prefer": prev, "patterns": pats, "note": "no unit on the manager's availability sheet today"}); core = json.dumps(["text_rows", u, q["params"]], sort_keys=True); q["source_id"] = "src_" + hashlib.sha1(core.encode()).hexdigest()[:8]
# Hudgins: list page, no rents
HU = "https://hudginsrealty.com/hudgins-realty-apartments/"
for n, rows in (("129 Gunson Street Apartments", [("1 Bedroom", 1), ("2 Bedroom", 2)]), ("225 Division Street Apartments", [("Studio", 0), ("2 Bedroom", 2), ("4 Bedroom", 4)])):
    pin(n, "text_rows", HU, {"patterns": [dict(pattern=rf"{n}\s*\d Units.{{0,120}}?No Availability for 2027/2028", name=l, beds=b, price_basis="base", note="no availability for 2027/28") for l, b in rows], "note": "manager prints no rent", "empty_label": "manager's apartment page loaded; building text changed"})
# co-op houses: "Approx. Cost: Single $685/mo; Shared $513/mo", per member
for n, b in B.items():
    if b["building_type"] == "co_op" and "spartan.coop" in (b.get("website") or ""):
        pin(n, "text_rows", b["website"], {"patterns": [dict(pattern=r"Single \$(?P<price>[\d,]+)/mo", name="Single room", beds=1, label="Single room"), dict(pattern=r"(?:Shared|Double) \$(?P<price>[\d,]+)/mo", name="Shared room", beds=1, label="Shared room"), dict(pattern=r"Approx\. Cost: \$(?P<price>[\d,]+)/mo", name="Room", beds=1)],
                                           "note": "per person, approximate monthly cost of the co-op; yearly contract", "empty_label": "house page loaded; no cost printed"}, "first_party_site")
(D / "manager_pins.json").write_text(json.dumps(out, indent=1)); print(len(out), "manager pins")
if "--merge" in sys.argv:
    f = D / "listing_config.json"; c = json.load(open(f)) if f.exists() else {"properties": []}; ids = {p["objectID"] for p in out}
    c["properties"] = [p for p in c["properties"] if p["objectID"] not in ids] + out; f.write_text(json.dumps(c, indent=1)); print("merged", len(c["properties"]))
