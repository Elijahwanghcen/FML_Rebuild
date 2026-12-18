"""Condo amenities from RealVista building pages (South Florida campuses: FIU first, 2026-12-17).

Why: FIU's condo complexes have no website of their own, so enrich_amenities had nothing to read and 167 live profiles
went out with no amenities. realvista.com (Miami + Beaches MLS brokerage, already the FIU condo rent source,
PLAYBOOK Part 2 section 4) has a page per building with an "Amenities ... According to listings in the building" block.
robots.txt allows /building/ and /listing/ for Claude (checked 2026-12-17); facts only, link kept (relay rule 2026-12-16).

Finding the building page, in order:
  1. website_url (or a source url) that is already a realvista.com/building/ page;
  2. an active listing in the sitemap at the building's street address -> that listing's "in this building" link;
  3. guessed /building/<name>-<city>/ slugs.
A page from step 2 or 3 is kept only when it names the building's street (number + street) or its name.

Writes data/<campus>/raw/<objectID>/amenities.json in enrich_amenities' format (method "realvista_building",
evidence = the label as RealVista prints it) only for buildings with no amenities yet; the old file is copied to
amenities.before_realvista.json. Then patches out/amenities.json and n_amenities in out/buildings.json for those
buildings (what build_json would write), so no full rebuild is needed. Labels with no clear taxonomy term are skipped
(Security, Maintenance, Trash, Cable TV, Playground, Picnic Area ...), and so are per-listing pet counts.

  python3 realvista_amenities.py <campus> [--only id,id] [--dry]
"""
import argparse, html, json, re, shutil, sys
from pathlib import Path

import listing_adapters  # noqa: F401  (puts the legacy extractors on sys.path for listing_adapters_extra)
import listing_adapters_extra as X
from common import campus as campus_cfg

LAYER = {k: v["layer"] for k, v in json.loads((Path(__file__).parent / "assets" / "scoring_weights.json").read_text())["weights"].items()}
MAP = [  # RealVista label (lower case) -> taxonomy term; first match wins
    (r"^(community |heated |resort[- ]style )?(swimming )?pools?( area)?$|^pool\b", "Swimming Pool"),
    (r"club ?house|community room|recreation (room|facilit)|party room|social room", "Resident Lounge/Clubhouse"),
    (r"^elevators?$", "Elevators"),
    (r"^(common |community )?laundry( room| facilit\w*)?$", "On-Site Laundry"),
    (r"tennis|pickleball", "Pickleball/Tennis Court"),
    (r"exercise|fitness|^gym\b|health club|workout", "Fitness Center"),
    (r"sauna|steam room", "Sauna/Steam Room"),
    (r"^spa$|hot ?tub|jacuzzi|whirlpool", "Hot Tub"),
    (r"bbq|barbe?cue|grill", "BBQ/Grill Stations"),
    (r"gated|gate ?guard|guard ?gate|controlled access|card access|access control", "Controlled Access/Gated"),
    (r"^(extra |additional )?storage", "Storage Units"),
    (r"bike|bicycle", "Bicycle Parking/Storage"),
    (r"concierge|doorman|front desk", "Concierge Service"),
    (r"business cent", "Business Center"),
    (r"basketball", "Basketball Court"),
    (r"volleyball", "Volleyball Court"),
    (r"billiard|game room", "Game Room"),
    (r"^(parking garage|garage parking|covered garage)", "Parking Garage"),
    (r"^(assigned |guest |covered |open |surface )?parking$", "On-Site Parking"),
    (r"dog park|pet park|dog run", "Pet Park/Dog Run"),
    (r"ev charg|electric (car|vehicle)", "EV Charging"),
    (r"package", "Package Service/Lockers"),
    (r"valet trash", "Valet Trash"),
    (r"movie|theat", "Movie/Screening Room"),
    (r"sun ?deck|roof ?top deck", "Rooftop Sun Deck"),
]


def term(label):
    l = " ".join(label.lower().split())
    for rx, t in MAP:
        if re.search(rx, l):
            return t
    return None


def lines(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [x.strip() for x in t.split("\n") if x.strip()]


def amenity_labels(L):
    if "Amenities" not in L:
        return []
    out = []
    for x in L[L.index("Amenities") + 1:L.index("Amenities") + 40]:
        if x.startswith("According to"):
            return out
        out.append(x)
    return []          # no closing line: not the building block


def street_key(addr):
    a = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", (addr or "").split(",")[0].lower())
    return " ".join(X._DIR.get(w) or X._SUF.get(w) or w for w in re.findall(r"[a-z0-9]+", a))


def page_names_building(L, b):
    text = " ".join(L).lower()
    k = street_key(b.get("address"))
    m = re.match(r"(\d+)\s+(.*)", k)
    if m:
        num, rest = m.group(1), m.group(2).split()
        st = " ".join(re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", w) for w in re.findall(r"[a-z0-9]+", text))
        if re.search(rf"\b{num}\b", st) and all(w in st.split() for w in rest[:2]):
            return True
    core = [w for w in re.findall(r"[a-z0-9]+", re.sub(r"\(.*?\)", "", b["canonical_name"].lower()))
            if w not in ("the", "condominium", "condominiums", "condo", "condos", "no", "of", "at", "apartments")]
    return bool(core) and all(w in text for w in core[:2])


def find_page(b, urls):
    """(building page url, how) or (None, why)."""
    for u in [b.get("website_url"), *(b.get("source_urls") or [])]:
        if u and "realvista.com/building/" in u:
            return u.split("?")[0], "stored link"
    k = street_key(b.get("address"))
    m = re.match(r"(\d+)\s+(.*)", k)
    if m:
        num, rest = m.group(1), m.group(2).split()
        for s, u in urls:
            if s.startswith(num + " ") and all(w in s.split() for w in rest):
                page = X._rv_fetch(u)
                link = re.findall(r'href="(?:https://realvista\.com)?(/buildings?/[^"?#]+)"[^>]*>(?:(?!</a>).)*?in this building', page, re.S)
                if link:
                    return "https://realvista.com" + link[0], "listing at the address"
    city = re.search(r",\s*([^,]+),\s*[A-Z]{2}\b", b.get("address") or "")
    city = re.sub(r"\W+", "-", city.group(1).strip().lower()) if city else "miami"
    name = re.sub(r"\(.*?\)", "", b["canonical_name"].lower())
    name = re.sub(r"\b(condominiums?|condos?|the|no\.?|number|apartments?)\b", " ", name)
    slug = re.sub(r"[^a-z0-9]+", "-", name).strip("-")
    for g in dict.fromkeys([f"{slug}-{city}", f"the-{slug}-{city}"]):
        try:
            X._rv_fetch(f"https://realvista.com/building/{g}/")
            return f"https://realvista.com/building/{g}/", "guessed slug"
        except Exception:
            continue
    return None, "no building page found"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--only")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    d = campus_cfg(a.campus)["dir"]
    B = json.loads((d / "out" / "buildings.json").read_text())
    A = {x["objectID"]: x for x in json.loads((d / "out" / "amenities.json").read_text())}
    only = set(a.only.split(",")) if a.only else None
    todo = [b for b in B if (only is None or b["objectID"] in only) and not any((A.get(b["objectID"]) or {}).get("features", {}).values())]
    urls = X._rv_urls()
    log, got = [], {}
    for b in todo:
        oid = b["objectID"]
        try:
            url, how = find_page(b, urls)
        except Exception as e:      # 403/429 from the site: stop, do not push harder
            log.append({"objectID": oid, "status": "error", "why": str(e)[:200]})
            if re.search(r"\b(403|429)\b", str(e)):
                print("RealVista refused a request; stopping:", e)
                break
            continue
        if not url:
            log.append({"objectID": oid, "status": "not_found", "why": how})
            continue
        page = X._rv_fetch(url)
        L = lines(page)
        if how != "stored link" and not page_names_building(L, b):
            log.append({"objectID": oid, "status": "rejected", "url": url, "why": f"{how}: page does not name the street or the name"})
            continue
        labels = amenity_labels(L)
        found = {}
        for lab in labels:
            t = term(lab)
            if t and t not in found:
                found[t] = {"status": "present", "evidence": lab, "evidence_type": "stated", "source_url": url,
                            "method": "realvista_building"}
        skipped = [lab for lab in labels if not term(lab)]
        log.append({"objectID": oid, "status": "ok" if found else "empty", "url": url, "how": how,
                    "labels": labels, "terms": sorted(found), "skipped": skipped})
        if found:
            got[oid] = found
        print(f"{oid}: {len(found)} ({how})", flush=True)
    (d / "realvista_amenities_log.json").write_text(json.dumps(log, indent=1))
    print(f"{len(todo)} without amenities, {len(got)} filled, log -> {d / 'realvista_amenities_log.json'}")
    if a.dry or not got:
        return
    for oid, found in got.items():
        rd = d / "raw" / oid
        rd.mkdir(parents=True, exist_ok=True)
        p = rd / "amenities.json"
        if p.exists():
            shutil.copy(p, rd / "amenities.before_realvista.json")
        feats = {L_: sorted(t for t in found if LAYER.get(t) == L_) for L_ in ("apartment", "community", "premium")}
        p.write_text(json.dumps({"slug": oid, "amenities": found, "features": feats, "n": len(found),
                                 "pages_read": [found[next(iter(found))]["source_url"]]}, indent=1))
        e = A.setdefault(oid, {"objectID": oid})
        e.update({"features": feats, "amenities": found, "amenity_data": "ok"})
    shutil.copy(d / "out" / "amenities.json", d / "cache" / "amenities.before_realvista.json")
    shutil.copy(d / "out" / "buildings.json", d / "cache" / "buildings.before_realvista.json")
    order = [x["objectID"] for x in json.loads((d / "out" / "amenities.json").read_text())]
    (d / "out" / "amenities.json").write_text(json.dumps([A[k] for k in order] + [A[k] for k in A if k not in order], indent=1))
    for b in B:
        if b["objectID"] in got:
            b["n_amenities"] = len(got[b["objectID"]])
    (d / "out" / "buildings.json").write_text(json.dumps(B, indent=1))
    print("patched out/amenities.json and out/buildings.json (backups in cache/)")


if __name__ == "__main__":
    main()
