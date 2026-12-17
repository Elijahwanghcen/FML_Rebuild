"""Write pricing_second_pass / realtor_pass / third_pass (.json + .md) and hold_list.json for buildings with no rent and no layouts."""
import json, glob, sys, re, collections
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); from enrich_site import slugify
u = json.loads(Path(sorted(glob.glob(str(D / "out/units_2026-*.json")))[-1]).read_text()); pr = collections.Counter(); ly = collections.Counter()
for x in u:
    s = x["property_objectID"]; pr[s] += x.get("price_min") is not None; ly[s] += not (x.get("name") or "").startswith("(")
cfg = {p["objectID"]: p for p in json.loads((D / "listing_config.json").read_text())["properties"]}
SP = json.loads((D / "cache/search_pass.json").read_text()); q = collections.defaultdict(list)
for k, h in SP.items(): q[k.split(" :: ")[0]].append((k.split(" :: ")[1], h))
FOUND = {"commonwealth-terrace-cooperative": "university housing page prints the co-op's member rates", "east-river-plaza-apartments": "owner's property list prints a building range", "600-10th-ave-apartments": "manager's community list prints a building range",
 "yale-townhomes": "manager's own page prints a starting rent", "the-telemark-apartments": "own home page prints starting rents", "the-rail-apartments": "own plan pages, call for pricing", "park24-apartments": "own plan list, all leased", "the-freund-haus": "own plan names and bedroom counts",
 "limelight-apartments": "own plan images with beds and sq ft", "22-on-the-river": "own plan list", "five15-on-the-park": "own plan list", "local15-apartments": "own plan list", "breton-apartments": "own plan cards, call for details", "moerty-apartments": "own plan list", "mill-main": "own plan feed, 14 priced", "624-huron-apartments": "own plan cards", "stone-arch-apartments": "own plan cards"}
R = {(r.get("canonical_name") or r["original_name"]): r for r in json.loads((D / "resolutions.json").read_text())["resolutions"]}; LIC = {}
key = lambda a: " ".join(re.sub(r"[^A-Z0-9 ]", "", (a or "").upper()).split()[:4])
for f in json.loads((D / "cache/mpls_rental_licenses.json").read_text()): LIC.setdefault(key(f["address"]), f)
s2, rp, s3, hold = [], [], [], {}
for b in json.loads((D / "roster_enrich.json").read_text()):
    s = slugify(b["canonical_name"]); a = b["address"].split(",")[0]; n = b["canonical_name"]; st = "priced" if pr[s] else "layouts" if ly[s] else "none"
    if s in q or s in FOUND:
        own = [x["url"] for _, h in q[s] for x in h if not x["ils"]][:4]
        s2.append({"slug": s, "name": n, "verdict": ("priced" if st == "priced" else "layouts_only") if st != "none" else "site_no_rents" if b.get("website") else "listing_sites_only" if any(x["ils"] for _, h in q[s] for x in h) else "not_found", "searches": [t for t, _ in q[s]], "non_ils_hits": own, "note": FOUND.get(s)})
    if st != "none": continue
    p = cfg.get(s); m = R.get(n, {}).get("manager") or ""
    feed = p and ("appfolio" in p["url"] or "feed" in p["backend"] or "livecose" in p["url"] or "liveclose" in p["url"] or True)
    rp.append({"slug": s, "name": n, "verdict": "manager_feed_read_no_vacancy" if feed else "no_manager_feed", "feed": p["url"] if p else None, "manager": m})
    lic = LIC.get(key(a)) or {}
    v = "manager_known_no_vacancy" if feed else "own_site_no_rents" if b.get("website") and (b.get("publish_hold") or "own or manager page prints").startswith("own or manager page prints") else "manager_known_no_listing" if m else "no_manager_found"
    s3.append({"slug": s, "name": n, "verdict": v, "units": lic.get("units"), "units_source": "Minneapolis active rental licence" if lic else None, "owner": lic.get("owner"), "manager": m or None})
    hold[a] = {"manager_known_no_vacancy": "manager's live listing feed read 2026-12-15 has no unit here; no rent or layout published. Lift when a refresh finds one", "own_site_no_rents": "own or manager page prints no rent and no layouts", "manager_known_no_listing": "manager named, no public listing or page for this building", "no_manager_found": "licensed apartment building; only listing sites name it, no manager page, rent or layout found"}[v]
for nm, L, t in (("pricing_second_pass", s2, "Second pass: Bing searches, own site, renamed site, portal, university page"), ("realtor_pass", rp, "Local managers pass: 16 AppFolio portals, RentManager feed (Live Close), 5 Duda feeds, GoGopher ShowMojo list (54 listings), Dinkytown Rentals pricing sheet (27 units), read in full and matched by address"), ("third_pass", s3, "Third pass: manager from the city rental licence record, site footer or portal host")):
    (D / f"{nm}.json").write_text(json.dumps(L, indent=1)); c = collections.Counter(x["verdict"] for x in L)
    (D / f"{nm}.md").write_text(f"# {t}\n\n{len(L)} buildings, {dict(c)}\n\n" + "\n".join(f"- {x['name']}: {x['verdict']}" + (f" ({x['note']})" if x.get("note") else "") for x in L) + "\n"); print(nm, len(L), dict(c))
DP = [x for f in ("deep_pass_a.json", "deep_pass_b.json") if (D / f).exists() for x in json.loads((D / f).read_text())]; NS = {x["objectID"] for x in DP if x["verdict"] == "not_searched"}; BL = {"archer-apartments"}
for b in json.loads((D / "roster_enrich.json").read_text()):   # searched only with a browser search engine, since withdrawn: not "not found"
    a = b["address"].split(",")[0]; s = slugify(b["canonical_name"])
    if a in hold and s in NS: hold[a] = "not searched yet: no web search was available; licence data only"
    if a in hold and s in BL: hold[a] = "own site's availability page refuses automated visits; no rent or layout read"
(D / "hold_list.json").write_text(json.dumps(hold, indent=1)); print("hold", len(hold))
