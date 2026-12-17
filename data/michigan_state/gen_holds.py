"""holds.json: publish_hold reason per building with neither rent nor layout today, from the units file and the blocked-site list."""
import json, guard; from collections import defaultdict
from pathlib import Path; D = Path(__file__).parent; import sys; sys.path.insert(0, str(D.parents[1] / "aggregator")); from enrich_site import slugify
import glob; U = defaultdict(list)
for u in json.load(open(sorted(glob.glob(str(D / "out/units_2026-*.json")))[-1])): U[u["property_objectID"]].append(u)
SPECIAL = {"jack-larson-apartments": "apartment parcels 1019-1029 Kimberly Dr (K & D Affiliates); no manager page or first-party site found", "montie-house": "independent student co-op (548 MAC); its own application terms not read: question 4 in QUESTIONS.md", "220-mac-condominiums": "owner-sold condo units, no rental office known: question 5", "albert-place-condominiums": "owner-sold condo units, no rental office known: question 5",
 "motor-wheel-lofts": "its lease portal shows a bot check; its own page prints only an undated range ($1,450-$3,250) and no layouts", "tammany-hills-apartments": "manager's floor-plan page says 'coming soon'; no rent", 
 "arbor-forest-apartments": "its web address is a parked domain; no manager or first-party site found by search 2026-12-16", "the-venue": "The Gillespie Company's site prints no layouts or rent and sends applicants to a listing site", "provident-place": "The Gillespie Company's site prints no layouts or rent and sends applicants to a listing site",
 "cedarwood-townhomes": "owner Cedarwood Enterprises LLC; no manager site found by search 2026-12-16, and MTH's portal has no ad for it", "avenue-flats": "run by The Gillespie Company (its page: 13 units); the site prints no layouts or rent and sends applicants to a listing site"}
SEARCHED = {"wedgewood-apartments", "river-house-apartments", "cedar-east-apartments", "milford-apartments", "union-place-apartments", "college-park-apartments", "senate-place-apartments", "kimberly-house-apartments", "trowbridge-manor-apartments", "river-glen-apartments", "wilshire-apartments"}
H = {}; NF = {r["objectID"] for r in json.load(open(D / "double_check_results.json")) if r["verdict"] == "not_found"}
for b in json.load(open(D / "roster_enrich.json")):
    s = slugify(b["canonical_name"]); r = U.get(s, []); w = b.get("website") or ""
    if any(x["price_min"] or (x["beds"] is not None and "no active listings" not in (x["name"] or "").lower()) for x in r): continue
    H[s] = SPECIAL.get(s) or ("its own site showed a bot check on one plain request; not read, not retried: question 3 in QUESTIONS.md" if w and guard.blocked(w) else
        "apartment parcel confirmed, but no manager or first-party site: searched by name, address, name variant and owner, only listing sites answered" if s in NF else
        "apartment parcel confirmed, but no manager or first-party site: searched by name and address, only listing sites answered" if s in SEARCHED else
        "manager's feed loads but prints neither rent nor layout for it today" if r else "apartment parcel confirmed, no manager or first-party site known; not searched by name on the web (not_searched)")
json.dump(H, open(D / "holds.json", "w"), indent=1); print(len(H), "holds"); [print(" ", k, "|", v[:95]) for k, v in H.items()]
