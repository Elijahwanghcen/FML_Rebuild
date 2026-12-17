"""Listing pins for the buildings of local managers (cand_manual.json + a few named rows) -> manager_pins.json, then --merge
writes them into listing_config.json (locked). Readers: text_rows (Muinzer), sitemap_unit_pages (Granite), appfolio_units (rest)."""
import hashlib, json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; DATE = "2026-12-15"
sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parents[1] / "aggregator"))
from enrich_site import slugify
GSM = "https://granitestudentliving.com/listings-sitemap.xml"
B = {b["canonical_name"]: b for b in json.load(open(D / "roster_enrich.json"))}
M = {m["name"]: m for m in json.load(open(D / "cand_manual.json"))}
G = [g for g in json.load(open(D / "cache/granite_units.json")) if g["address"]]
A = json.load(open(D / "cache/af_listings.json"))
street = lambda a: a.split(",")[0].strip()
PORTAL = {"Evergreen": "evergreenrentals", "BK Man": "bkmgmt", "Weida": "weidamgmt", "Accurate": "accuratepm", "Sorola": "sorola",
          "Crestview": "cvapt", "Management Adv": "mgmtadvantage", "CORE": "coreredevelopment", "Titan": "titanmanagementgroup"}
# further street addresses of the same building / complex, as the manager's portal prints them
MORE = {"241-253 Sheetz": ["253 Sheetz St", "245 Sheetz St", "249 Sheetz St"], "Evergreen Apartments": ["426 S Grant St"],
        "Yeager Road Apartments": ["2345 Yeager Rd", "2353 Yeager Rd"], "Brown Street Apartments": ["810 Brown", "812 Brown", "814 Brown"],
        "442-454 N Grant": ["444 N Grant", "454 N Grant"], "Winfield Farms": [f"{n} Brunswick Dr" for n in (400, 401, 403, 404, 405, 406, 408, 410, 412)],
        "2911-2915 Horizon": ["2912", "2912 Horizon Dr", "2913 Horizon Dr", "2915 Horizon Dr"], "Crestview III": ["425 S River Rd"],
        "271 S River Road": ["271 S River Road"], "500 N River Road": ["500 N River", "500 N River Road"], "518 N River Road": ["518 N River Road"],
        "351 S Chauncey": ["351 S Chauncey"], "350 S Chauncey": ["350 S Chauncey"], "318 W Lutz": ["318 W Lutz"], "411 Harrison": ["411 Harrison"],
        "Crestview IV": ["317 S Chauncey Ave", "325 S Chauncey Ave", "329 S Chauncey Ave", "337 S Chauncey Ave"], "Crestview II": ["246 S Salisbury St", "242 S Salisbury Ave"],
        "High Point": ["809 N 6th St (High Point)"], "4UP": ["353 Vine"], "Fulton Place": ["1510 N 10th", "1510 North 10th"], "Shai Lynn": ["110 Lorene Pl", "103 Lorene Pl", "112 Lorene Place", "110 Lorene Place"],
        "3951-3959 Amelia": ["3955 Amelia Ave", "3959 Amelia Ave", "3951"], "302-310 N Chauncey": ["306 N Chauncey Ave", "310 N Chauncey Ave"]}
PP = "rent is per person (individual lease)"
MZP = [{"pattern": r"(?P<name>0x1) Studio \| (?P<baths>[\d.]+)-Bath(?: \| (?P<sqft>[\d,]+) SqFt)? Starting at \$(?P<price>[\d,]+)", "beds": 0, "label": "Studio"},
       {"pattern": r"(?<!Sold Out )\(img: [^)]*floor plan\) (?P<name>\d+x[\d.]+(?: XL)?) (?P<beds>\d+)-Bed \| (?P<baths>[\d.]+)-Bath(?: \| (?P<sqft>[\d,]+) SqFt)? Starting at \$(?P<price>[\d,]+)"},
       {"pattern": r"(?:Sold Out )\(img: [^)]*floor plan\) (?P<name>\d+x[\d.]+(?: XL)?) (?P<beds>\d+)-Bed \| (?P<baths>[\d.]+)-Bath(?: \| (?P<sqft>[\d,]+) SqFt)?", "price_basis": "base", "note": "sold out"},
       {"pattern": r"(?:Sold Out )\(img: [^)]*floor plan\) 0x1 Studio \| (?P<baths>[\d.]+)-Bath", "name": "Studio", "beds": 0, "price_basis": "base", "note": "sold out"}]
def pin(name, backend, url, params, st="first_party_site"):
    b = B[name]
    core = json.dumps([backend, url, {k: v for k, v in params.items() if k != "location_filter"}], sort_keys=True)
    return {"objectID": slugify(name), "property_name": name, "address": b.get("property_address") or b["address"], "building_type": b["building_type"],
            "source_id": "src_" + hashlib.sha1(core.encode()).hexdigest()[:8], "backend": backend, "url": url, "params": params,
            "detected_at": DATE, "extractor_type": "http", "source_type": st, "locked": True, "locked_from": f"purdue_live_verified_{DATE}"}
GRX = {"Ananda Apartments": "1008 N Salisbury St", "Qube Apartments": "2400 Northwestern Ave", "Willow Bend Townhomes": "3850 Amber Ct",
       "Odyssey Apartments": "2555 Neil Armstrong Dr", "Pearl Circle": "325 Pearl St", "Boniface": "817 Ferry St", "Peninsula Pointe": "3210 Peninsula Pointe Cir W"}
sys.path.insert(0, str(D)); from group_addr import key, loose
lk = lambda a: loose(key(a)) if key(a) else None
def granite(name, addr):
    if name == "Apple Apartments": mine = [g for g in G if g["url"].split("/listings/")[1].startswith("apple-")]
    elif name == "Odyssey Apartments": mine = [g for g in G if g["address"].startswith("2555-2575 Neil")]
    elif name == "Peninsula Pointe": mine = [g for g in G if "Peninsula Pointe" in g["address"]]
    elif name == "Wyndham Trace": mine = [g for g in G if g["address"].startswith("3431 Wyndham")]
    elif name == "Willow Bend Townhomes": mine = [g for g in G if "Amber C" in g["address"]]
    else: mine = [g for g in G if lk(g["address"]) == lk(addr)]
    sl = [g["url"].rstrip("/").rsplit("/", 1)[-1] for g in mine]
    if not sl: return None
    w = {"Ananda Apartments": "ananda-", "Qube Apartments": "qube-", "Odyssey Apartments": "odyssey-", "Willow Bend Townhomes": "willow-bend-", "Peninsula Pointe": "peninsula-pointe-",
         "Apple Apartments": "apple-1"}.get(name) or slugify(re.sub(r" Apartments$", "", name)) + "-"
    rx = "^" + re.escape(w).replace(r"\-", "-") if any(s.startswith(w) for s in sl) else None
    p = {"sitemap": GSM, "urls": [g["url"] for g in mine if not (rx and re.match(rx, g["url"].split("/listings/")[1]))]}
    if rx: p["slug_match"] = rx
    p["address_match"] = sorted({street(g["address"]) for g in mine})
    p["per_bed"] = r"individual lease|per bedroom|per bed\b|^Odyssey - Student -(?!.*Mercury)"
    return pin(name, "sitemap_unit_pages", "https://granitestudentliving.com/listings/", p, "manager_site")
out, none = [], []
for n, b in B.items():
    m = M.get(n); mg = (m or {}).get("manager") or b.get("manager") or ""
    addr = street((m or {}).get("address") or b.get("property_address") or b.get("address") or "")
    if n in GRX or mg.startswith("Granite"):
        p = granite(n, GRX.get(n, addr))
    elif mg.startswith("Muinzer"):
        SOLD = {"Pierce Pines", "Harrison Ridge", "Harrison Crossing", "350 S Grant", "The Gayle", "Woodbury"}   # every plan sold out today: the page still prints its lowest rent
        hd = [{"pattern": r"Individual Leases Starting At: \$(?P<price>[\d,]+)", "name": "Lowest individual lease (plans sold out)", "note": "property-wide figure"}] if n in SOLD else []
        one = {"pattern": r"Individual Leases Starting At: \$(?P<price>[\d,]+)", "name": "Individual lease (lowest, all plans)", "price_basis": "advertised_from"}
        p = pin(n, "text_rows", m["url"], {"patterns": MZP + hd, "price_basis": "advertised_from", "note": PP,
                "fallback": {"backend": "text_rows", "url": m["url"], "params": {"patterns": [one], "note": PP}}})
    else:
        po = next((v for k, v in PORTAL.items() if mg.startswith(k)), None)
        if not po: continue
        mt = [addr] + MORE.get(n, []); ks = {lk(x) for x in mt} - {None}
        mt += [re.split(r",|\s+-\s*|\s*#|\s+(?:Apt|Unit)\b", a["address"])[0].strip() for a in A if a["portal"] == po and lk(a["address"]) in ks]
        pr = {"address_match": list(dict.fromkeys(mt)), "split_listings": True}
        if po in ("weidamgmt", "cvapt") and n not in ("Winfield Farms", "West View Apartments"): pr["per_person_match"] = r"(?:[2-9] bd /)|per person|/ ?person"
        elif n == "4UP": pr["note"] = "rent is per bedroom (stated on 4up.bkmgmt.com/floor-plans/)"
        elif n == "West View Apartments": pr["per_person_match"] = r"RENT \$[67]\d\d\b(?=.*2 bd)"   # $1,250 cards are the whole unit, the $625 card is per person
        else: pr["per_person_match"] = r"Private Room (?:Available|in (?!1 bd))(?!.*for the entire unit)|Inside a \d|Bed in a \d Bed|Roommate Matching"   # the other portals list whole units; "per person" in their cards is a fee or a split
        p = pin(n, "appfolio_units", f"https://{po}.appfolio.com/listings", pr, "manager_portal")
    (out if p else none).append(p or n)
json.dump(out, open(D / "manager_pins.json", "w"), indent=1, ensure_ascii=False); print(len(out), "pins; no source yet:", none)
if "--merge" in sys.argv:
    f = D / "listing_config.json"; c = json.load(open(f)) if f.exists() else {"_comment": "purdue listing sources", "properties": []}; ids = {p["objectID"] for p in out}
    c["properties"] = [p for p in c["properties"] if p["objectID"] not in ids] + out
    json.dump(c, open(D / "listing_config.json", "w"), indent=1, ensure_ascii=False); print("merged ->", len(c["properties"]))
