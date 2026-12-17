"""Buildings with no current rent, ordered by how badly they need another search: python3 double_check_list.py <slug> [...]
Priority 1: no website and not found / never searched by name / search rested on a method we no longer use.
Priority 2: no website, manager known. Priority 3: has a website but no rent. Output: data/<slug>/double_check.json"""
import glob, json, re, sys
from collections import Counter
from common import campus
for slug in sys.argv[1:]:
    d = campus(slug)["dir"]
    b = json.load(open(d / "out" / "buildings.json")); b = b if isinstance(b, list) else b["buildings"]
    uf = sorted(glob.glob(str(d / "out" / "units_20*.json")))[-1]
    u = json.load(open(uf)); u = u if isinstance(u, list) else u.get("units") or u.get("rows")
    priced, dp = {r["property_objectID"] for r in u if r.get("price_min")}, {}
    for p in sorted(glob.glob(str(d / "deep_pass_*.json"))):
        for x in json.load(open(p)):
            dp[x["objectID"]] = x
    second = d / "pricing_second_pass.json"
    old = json.load(open(second)) if second.exists() else []
    old = list(old.values()) if isinstance(old, dict) else old
    old = {x.get("objectID"): x for x in old if isinstance(x, dict)}
    out = []
    for x in b:
        if x["objectID"] in priced or x.get("entity_type") == "condo_community":   # condos get their own name search (condo list), not this one
            continue
        e = dp.get(x["objectID"]) or {}
        v = e.get("verdict") or "never"
        weak = bool(re.search("bing", json.dumps([e.get("searched"), e.get("notes")]), re.I))
        site = x.get("website_url")
        pr = 3 if site else 1 if v in ("never", "not_searched", "not_found", "identity_question", "blocked") or weak else 2
        o = old.get(x["objectID"]) or {}
        out.append({"priority": pr, "objectID": x["objectID"], "name": x["canonical_name"], "aliases": x.get("aliases"), "address": x.get("address"),
                    "units_est": x.get("units_est"), "website": site, "site_status": x.get("site_status"), "manager": x.get("management_company") or e.get("manager"),
                    "price_status": x.get("price_status"), "hold": x.get("publish_hold"), "last_verdict": v, "search_must_be_redone": weak, "last_searched": e.get("searched"),
                    "last_notes": e.get("notes") or o.get("notes") or o.get("note") or o.get("evidence")})
    out.sort(key=lambda r: (r["priority"], -(r["units_est"] or 0)))
    (d / "double_check.json").write_text(json.dumps(out, indent=1))
    print(slug, "no rent", len(out), "| priority", dict(sorted(Counter(r["priority"] for r in out).items())), "| redo", sum(r["search_must_be_redone"] for r in out), "|", [r["name"] for r in out if r["priority"] == 1][:6])
