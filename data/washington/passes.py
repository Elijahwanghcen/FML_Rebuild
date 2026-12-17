"""Unpriced-pass files (pricing_second_pass, realtor_pass, third_pass .json/.md) and completeness.json, from what was really read. No web calls."""
import json, glob, sys, collections
from pathlib import Path
D = Path(__file__).resolve().parent; J = lambda p: json.loads((D / p).read_text()); sys.path[:0] = [str(D), str(D.parents[1] / "aggregator")]
R = {x["objectID"]: x for x in J("double_check_results.json")}; B = J("out/buildings.json"); S = J("dc_searches.json"); C = {p["objectID"]: p for p in J("listing_config.json")["properties"]}; LC = J("licence_contacts.json")
from enrich_site import slugify
RO = {slugify(b["canonical_name"]): b for b in J("roster_enrich.json")}
s2, rp, s3 = [], [], []
for b in B:
    i = b["objectID"]; r = R.get(i); n = b["canonical_name"]; c = C.get(i)
    if n in S: s2.append({"slug": i, "name": n, "verdict": r["verdict"] if r else b["price_status"], "searches": S[n]["searches"], "note": "; ".join(S[n]["notes"])})
    if b["price_status"] == "listed" or (r and r["verdict"] == "layouts_only"): continue
    rp.append({"slug": i, "name": n, "verdict": "manager_feed_read_no_vacancy" if c else "no_manager_feed", "feed": c["url"] if c else None})
    v = sorted({x.split(" , ")[0] for x in LC.get(n, []) if x != "(a person)"}); m = "; ".join(v) or ("a private person (name not stored)" if LC.get(n) else None)
    s3.append({"slug": i, "name": n, "verdict": "manager_feed_read_no_vacancy" if c else "blocked" if r and r["verdict"] == "blocked" else "own_page_no_rent" if b.get("website_url") else "registry_contact_only_no_listing_page" if m else "no_manager_found", "units": b.get("units_est"), "registry_company": m})
for nm, L, t in (("pricing_second_pass", s2, "Second pass: web searches by name and address (standard mode, listing sites blocked); only searches that ran are listed"), ("realtor_pass", rp, "Local managers pass: every manager portal read in full and matched by exact street address"), ("third_pass", s3, "Third pass: managing company from the Seattle rental registration (RRIO), then its portal or site. People's names are not stored")):
    (D / f"{nm}.json").write_text(json.dumps(L, indent=1)); q = collections.Counter(x["verdict"] for x in L)
    (D / f"{nm}.md").write_text(f"# {t}\n\n{len(L)} buildings, {dict(q)}\n\n" + "\n".join(f"- {x['name']}: {x['verdict']}" + (f" ({x['note']})" if x.get("note") else "") for x in L) + "\n"); print(nm, len(L), dict(q))
base = J("cache/base.json"); ink = {r["street_key"] for r in RO.values()} | {a for r in RO.values() for a in r.get("also_addresses") or []}
import decisions as DE
rej = set(getattr(DE, "REJECT", {})); sm = {x["address"] for x in J("small_unsourced.json")}; rt = {x["address"] for x in J("ring_no_tie.json")}; out = collections.Counter(); un = []; uu = 0
for k, b in base.items():
    if b["hood"] not in ("University District", "U Village") or (b["units"] or 0) < 5: continue
    s = "roster" if k in ink else "rejected with reason" if k in rej else "small or rooming, listed in small_unsourced.json" if b["address"] in sm else "unaccounted"; out[s] += 1
    if s == "unaccounted": un.append((b["address"], b["units"], (b["names"] or [None])[0]))
(D / "completeness.json").write_text(json.dumps({"registered 5+ units, U District + U Village": dict(out), "unaccounted": un}, indent=1)); print(dict(out), un[:25])
