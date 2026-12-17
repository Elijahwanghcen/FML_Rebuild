"""Hand-verified listing pins for UW. test: pins.py test [substring]; write into listing_config.json: pins.py apply"""
import hashlib, json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
from enrich_site import slugify
from evidence import feeds
import listing_adapters as LA, listing_adapters_extra as X
DAY = "2026-12-15"; P = []
R = json.loads((D / "roster_enrich.json").read_text()); BY = {b["street_key"]: b for b in R}; F = feeds()
def pin(k, backend, url, params, note, source_type="manager_site", extractor="http"):
    b = BY.get(k)
    if not b: print("NO ROSTER ROW", k); return
    P.append(dict(k=k, name=b["canonical_name"], backend=backend, url=url, params=params, note=note, source_type=source_type, extractor_type=extractor))
PORTAL = {"redsidepartners.com": "redside", "cornellandassociates.com": "cornellandassociates", "206pm.com": "twozerosixpm", "uw-housing.com": "trimarkprop", "peaklivingps.com": "peaklivingps", "apodment.com": "arboreal", "arboreal.management": "arboreal", "incityinc.com": "incitypropertyholdings",
          "northwestapartments.com": "northwest", "apexpnw.com": "apexpropnorthwest", "seattlepma.com": "spma", "fathompm.com": "fathompm", "pacificcrestre.com": "pacificcrest", "wallspropertymanagement.com": "wallspropmgmt", "udistricthousing.com": "udistricthousing", "maingatemgmt.com": "maingatemgmt", "darcoapts.com": "darco", "jetcityrent.com": "jetcityrent"}
HAND = {"5307 ravenna pl ne": "hive", "2257 ne 53 st": "maingatemgmt", "5235 17 ave ne": "foregroundpropmgmt", "4245 8 ave ne": "jrwilsonpm", "5256 11 ave ne": "jrwilsonpm", "5512 15 ave ne": "pilotnw", "5325 ravenna pl ne": "pilotnw", "2269 ne 53 st": "pilotnw", "5129 24 ave ne": "pilotnw", "4736 18 ave ne": "monroeinvestments", "4259 8 ave ne": "mapleleafmanagement", "4236 7 ave ne": "mapleleafmanagement", "4557 university way ne": "quorumrealestate", "4738 19 ave ne": "southlakeassociates", "2341 ne 55 st": "southlakeassociates", "5112 ravenna ave ne": "davis", "5616 university way ne": "mavenpropertiesnw", "5217 university way ne": "milestoneproperties", "5236 22 ave ne": "milestoneproperties", "5515 15 ave ne": "jetcityrent", "5263 15 ave ne": "gibraltar", "5247 15 ave ne": "pacificviewrealestate", "4040 8 ave ne": "olympicmanagement", "6700 roosevelt way ne": "infinitylm", "4046 8 ave ne": "rpa", "900 ne ravenna blvd": "arboreal", "6717 roosevelt way ne": "hive", "5001 brooklyn ave ne": "fathompm", "844 ne 69 st": "robgasca", "838 ne 69 st": "robgasca", "4737 brooklyn ave ne": "robgasca", "5011 ravenna ave ne": "vellumlivingllc", "5000 12 ave ne": "vellumlivingllc", "4751 21 ave ne": "vellumlivingllc", "4746 20 ave ne": "vellumlivingllc", "4741 18 ave ne": "vellumlivingllc", "5200 roosevelt way ne": "guidemanagement", "5107 24 ave ne": "guidemanagement", "5226 22 ave ne": "milestoneproperties", "4134 11 ave ne": "livingbode", "5625 15 ave ne": "jetcityrent", "7001 roosevelt way ne": "rpa", "1204 ne 42 st": "redside",
        "4427 5 ave ne": "wallspropmgmt", "1115 ne 43 st": "peaklivingps", "4629 21 ave ne": "trimarkprop", "4719 15 ave ne": "infinitylm", "5612 roosevelt way ne": "infinitylm", "824 ne 57 st": "infinitylm", "2727 eastlake ave e": "redside", "121 15 ave e": "redside", "4548 20 ave ne": None}
EXTRA = {"4538 18 ave ne": ["4542 18th Ave NE"], "4708 22 ave ne": ["4704 22nd Ave NE"], "4736 18 ave ne": ["4736 18th NE", "4736 18th St NE"], "5011 ravenna ave ne": [f"{n} Ravenna Ave NE" for n in range(5013, 5040, 2)], "4557 university way ne": ["1315 NE 47th St", "1315 NE 47th Street", "4559 University Way NE"], "5217 university way ne": ["5219 University Way NE", "5217-5219 University Way NE"], "4327 8 ave ne": ["4317 8th Ave NE", "4337 8th Ave NE"], "2257 ne 53 st": ["2255 NE 53rd St", "2251 NE 53rd St", "5214 Ravenna Ave NE"], "5233 brooklyn ave ne": ["5227-5233 Brooklyn Ave", "5227 Brooklyn Ave NE"], "4215 9 ave ne": ["4215-4221 9th Ave NE", "4217 9th Ave NE", "4221 9th Ave NE"], "4036 8 ave ne": ["4032 8th Ave NE"],
         "4520 7 ave ne": ["4524 7th Ave NE"], "4309 7 ave ne": ["660 NE 43rd St"], "4750 16 ave ne": ["4754 16th Ave NE"], "902 ne 43 st": ["4305 Roosevelt Way NE"], "4513 university way ne": ["4513 University Way"], "6824 oswego pl ne": ["6824 Oswego Pl NE"]}
HAND.update({"4115 brooklyn ave ne": "sea2skyestates", "4105 brooklyn ave ne": "sea2skyestates", "4315 7 ave ne": "wpirealestate", "7101 roosevelt way ne": "hive", "5241 15 ave ne": "northwest", "4134 11 ave ne": "arboreal", "700 ne 42 st": "trimarkprop", "4343 roosevelt way ne": "wpirealestate"})   # 12-16 search turn
EXTRA.update({"700 ne 42 st": ["702 NE 42nd St", "702 NE 42nd Street"], "4115 brooklyn ave ne": ["4115 Brooklyn Avenue Northeast"], "4105 brooklyn ave ne": ["4105 Brooklyn Avenue Northeast"], "1115 ne 43 st": ["1119 NE 43rd St", "1115-1119 NE 43rd St", "1119 NE 43rd Street", "1115 NE 43rd Street"],
              "4549 20 ave ne": ["4547 20th Avenue NE", "4546 19th Avenue NE", "4548 19th Avenue NE", "4548 - 19th Avenue NE"]})   # Trimark's page: University Townhomes = 4546 & 4548 19th, 4547 & 4549 20th
HAND.update({"2508 n 50 st": "vellumlivingllc", "6619 roosevelt way ne": "pacificviewrealestate"})   # 12-16 second search turn: managers named in current ads
SKIP_RX = "Parking|Motorcycle|Moorage|Storage|Garage"
for k, b in BY.items():
    f = F.get(k, []); dom = re.sub(r"https?://(www\.)?", "", b["website"] or "").split("/")[0]
    por = HAND.get(k, f[0][0] if f else PORTAL.get(dom))
    if not por: continue
    adr = [b["address"].split(",")[0]]
    for x in f:
        if x[0] != por: continue
        a = x[1].split(",")[0]; a = re.sub(r"\s*(?:-\s+|#\s*|\b(?:Unit|Apt|APT|UNIT|Apr)\b).*$", "", a) if not re.match(r"\d+ - ", a) else re.match(r"(\d+ - .*?\b(?:NE|N|E)\b)", a)[1]
        a = re.sub(r"(\bStreet|\bNE|\bN|\bE) \d{1,4}[A-Z]?$", r"\1", a.strip())
        if X._addr_norm(a) not in {X._addr_norm(z) for z in adr}: adr.append(a)
    adr += EXTRA.get(k, [])
    par = {"address_match": adr, "split_listings": True, "label_unit": True, "drop_cards": r"^[^|]*(?:parking|motorcycle|moorage|storage|garage)|\| (?:uncovered |covered |reserved )?(?:parking|garage|storage|moorage)|\bMFTE\b|[Ii]ncome.?[Rr]estricted"}
    if por == "redside": par["note"] = "some Redside ads print the rent after free weeks are spread over 12 months"
    if k == "4215 9 ave ne": par["per_person_match"] = "per person/per bed"
    if por == "vellumlivingllc": par["per_person_match"] = r"\b[3-6] bd /"   # same building: 1 bd $2,300, 5 bd $1,325: the figure is one room of the furnished unit
    if k == "4736 18 ave ne": par["per_person_match"] = "Room"
    if k == "4538 18 ave ne": par["per_person_match"] = "Large Room in"
    if k == "4029 7 ave ne": par["drop_cards"] += r"|\b507\b"   # the manager's page marks unit 507 MFTE (income-restricted); the ad itself does not
    if k == "902 ne 43 st": par["drop_cards"] += "|Pre-Leasing Spring"
    if por in ("arboreal", "guidemanagement"): par.update(pages=5)
    pin(k, "appfolio_units", f"https://{por}.appfolio.com/listings", par, "AppFolio public listings of the building's manager, exact street address; one listed_unit row per vacancy, none -> '(no active listings)'")
try: from pins_own import own; own(pin, BY)
except ImportError: pass
def key(p): return "src_" + hashlib.sha1(json.dumps([p["backend"], p["url"], {k: v for k, v in p["params"].items() if k != "location_filter"}], sort_keys=True).encode()).hexdigest()[:8]
_pg = {}
def run(p):
    r = LA._run({"backend": p["backend"], "url": p["url"], "params": p["params"], "extractor_type": p["extractor_type"]}); return r[0] or [{"unit_or_floorplan_label": "!! " + r[1], "beds": "", "baths": "", "base_rent": "", "availability": ""}]
RR = r"(?i)\bMFTE\b|\bMHA\b|\baffordable\b|income[- ]?(limited|restricted|qualified)"
DI = json.loads((D / "drop_images.json").read_text())
RESTRICTED = {"baldwyn", "owl", "augusta-apartments", "vida-apartments", "eleanor", "maude", "centerline", "fireside-flats", "nora-apartments", "rooster-apartments"}
def apply():
    f = D / "listing_config.json"; C = json.loads(f.read_text()); by = {x["objectID"]: x for x in C["properties"]}; n = 0
    last = {p["k"]: p for p in P}   # a later (own-site) pin replaces the feed pin
    for p in last.values():
        b = BY[p["k"]]; s = slugify(b["canonical_name"])
        e = {"objectID": s, "property_name": b["canonical_name"], "address": b["address"], "building_type": b["building_type"], "source_id": key(p), "backend": p["backend"], "url": p["url"], "params": p["params"], "extractor_type": p["extractor_type"],
             "source_type": p["source_type"], "locked": True, "locked_from": f"washington_live_verified_{DAY}", "note": p["note"]}
        if s in by: by[s].clear(); by[s].update(e)
        else: C["properties"].append(e); by[s] = e
        n += 1
    for x in C["properties"]:   # income-limited apartments (Seattle MFTE / MHA) are not rents a student can count on
        if x["objectID"] in RESTRICTED: x["params"] = {**(x.get("params") or {}), "drop_rows": RR}
        di = DI.get(x["objectID"]) or (["*"] if x["backend"] in ("appfolio_units", "appfolio_smart", "buildium_public") else None)   # pictures that are not plans, read on plan_check/ sheets 12-16
        if di: x["params"] = {**(x.get("params") or {}), "drop_images": di}
    live = {slugify(b["canonical_name"]) for b in R}; gone = [x["objectID"] for x in C["properties"] if x["objectID"] not in live]; C["properties"] = [x for x in C["properties"] if x["objectID"] in live]
    f.write_text(json.dumps(C, indent=1, ensure_ascii=False)); print("pins written", n, "| removed (no longer in the roster)", gone)
if __name__ == "__main__":
    if sys.argv[1] == "apply": apply()
    else:
        import functools
        real = X.HX.fetch; X.HX.fetch = functools.lru_cache(None)(real)
        for p in P:
            if len(sys.argv) > 2 and not re.search(sys.argv[2], p["name"] + p["url"], re.I): continue
            try: r = run(p)
            except Exception as e: print("ERR", p["name"], str(e)[:100]); continue
            print(f"{p['name'][:38]:38s} {len(r):3d} feed{len(F.get(p['k'], []))} | " + "; ".join(f"{x['unit_or_floorplan_label'][:40]} b{x['beds']} ba{x['baths']} ${x['base_rent']} [{x['availability'][38:90]}]" for x in r[:5]))
