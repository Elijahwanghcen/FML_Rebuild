"""Final outputs for one campus (shape mirrors the three UT catalogs the app already reads):
  out/buildings.json   one record per building: identity, aliases, owned coords, type, area, sources, photos
  out/amenities.json   per building: features by layer + per-amenity status/evidence/source (unknown is implicit)
  out/units.json       one row per floor plan / listed unit with rent + rent basis
  out/qc_report.md     counts, gaps, everything flagged for a human
"""
import json, sys, time
from collections import Counter
from common import campus, norm_name, name_sim, is_ils
from enrich_site import slugify


def main(slug, roster_file="roster_final.json"):
    cfg = campus(slug)
    cw = set(cfg.get("city_words", []))
    out = cfg["dir"] / "out"; out.mkdir(exist_ok=True)
    roster = json.load(open(cfg["dir"] / roster_file))
    today = time.strftime("%Y-%m-%d")
    B, A, U, flagged, adapters = [], [], [], [], Counter()
    seen = set()
    for b in roster:
        s = slugify(b["canonical_name"]); rd = cfg["dir"] / "raw" / s
        if s in seen:                 # one row per objectID; apply_resolutions.py merges duplicates upstream
            continue
        seen.add(s)
        ld = lambda n: json.loads((rd / n).read_text()) if (rd / n).exists() else {}
        meta, am, li = ld("meta.json"), ld("amenities.json"), ld("listings.json")
        names = [norm_name(n, cw) for n in [b["canonical_name"]] + b["aliases"]]
        B.append({"objectID": s, "canonical_name": b["canonical_name"], "aliases": b["aliases"], "address": b.get("address"),
                  "lat": b["lat"], "lng": b["lng"], "coord_method": b["coord_method"], "coord_review": b["coord_review"],
                  "property_type": b["building_type"], "area": b.get("neighborhood"),
                  "dist_campus_m": b["dist_campus_m"], "units_est": b.get("units_est"), "floors_est": b.get("floors_est"),
                  "website_url": next((u for u in (meta.get("seed"), b.get("website")) if u and not is_ils(u, cfg)), None), "management_company": b.get("manager"),
                  "site_platform": meta.get("platforms", []), "site_status": meta.get("status", "not_crawled"),
                  "photos": [], "student_score": b["student_score"], "tier": b["tier"],
                  "reddit_threads": b.get("reddit_threads", 0), "source_families": b["source_families"],
                  "source_urls": [u for u in [meta.get("seed")] + list(meta.get("pages", {}).values()) if u and not is_ils(u, cfg)][:8],
                  "n_amenities": am.get("n", 0),
                  "entity_type": b.get("entity_type") or "community", "identity_status": (b.get("resolution") or {}).get("status", "auto"),
                  "needs_review": bool(b.get("needs_review")), "website_source_type": b.get("source_type"),
                  "property_status": b.get("property_status", "open"), "leasing_office_address": b.get("leasing_office_address"), "price_status": li.get("price_status", "not_scraped"), "publish_hold": b.get("publish_hold"), "verifiedAt": today, **({"publish_wave": b["publish_wave"]} if "publish_wave" in b else {})})
        A.append({"objectID": s, "canonical_name": b["canonical_name"], "features": am.get("features", {}),
                  "amenities": am.get("amenities", {}), "amenity_data": "ok" if am.get("n") else "unknown"})
        adapters[li.get("adapter") or "none"] += 1
        if li.get("coverage_flags"):
            flagged.append(f"- {b['canonical_name']} - {len(li.get('listings', []))} rows via {li.get('adapter')} - {'; '.join(li['coverage_flags'])} - "
                           f"tried: {', '.join(t['backend'] + '=' + str(t['rows']) for t in li.get('adapters_tried', [])) or 'nothing'}")
        for i, r in enumerate(li.get("listings", [])):
            U.append({"objectID": f"{s}__{i}", "property_objectID": s, **r, "scraped_at": today})
    # Google place ids never go in a tracked file (public repo): data/<campus>/private/ is gitignored
    pid = {slugify(b["canonical_name"]): b.get("place_id") for b in roster if b.get("place_id")}
    (cfg["dir"] / "private").mkdir(exist_ok=True)
    (cfg["dir"] / "private" / "place_ids.json").write_text(json.dumps(pid, indent=1, sort_keys=True))
    for n, d in (("buildings", B), ("amenities", A), ("units", U)):
        (out / f"{n}.json").write_text(json.dumps(d, indent=1))
    if (cfg["dir"] / "reddit_aliases.json").exists():      # opt-in: reddit_aliases.py has been run for this campus
        import reddit_aliases
        reddit_aliases.main(slug, fresh=True)
        B = json.loads((out / "buildings.json").read_text())
    q = [f"# {cfg['name']} - QC report ({today})", "",
         f"- buildings: **{len(B)}**  by type: {dict(Counter(b['property_type'] for b in B))}",
         f"- by area: {dict(Counter(b['area'] for b in B))}",
         f"- coord methods: {dict(Counter(b['coord_method'] for b in B))}",
         f"- with amenities: {sum(1 for b in B if b['n_amenities'])}  (median {sorted(b['n_amenities'] for b in B)[len(B)//2]})",
         f"- price status: {dict(Counter(b['price_status'] for b in B))}  unit rows: {len(U)}",
         f"- with aliases: {sum(1 for b in B if b['aliases'])}",
         f"- held back from publishing (publish_hold): {sum(1 for b in B if b.get('publish_hold'))}", "",
         "## Coordinates needing a manual right-click check", ""] + \
        [f"- {b['canonical_name']} ({b['address']}) - {b['coord_method']}" for b in B if b["coord_review"]] + \
        ["", "## Listings likely undercounted (feed platform with no adapter rows, or page shows more prices than rows)", "",
         f"listing source per building: {dict(adapters.most_common())}", ""] + flagged + \
        ["", "## No amenity data (site missing / blocked / condo without a page)", ""] + \
        [f"- {b['canonical_name']} - {b['site_status']} - {b['website_url']}" for b in B if not b["n_amenities"]]
    (out / "qc_report.md").write_text("\n".join(q))
    print("\n".join(q[:9]))


if __name__ == "__main__":
    main(*sys.argv[1:3])
