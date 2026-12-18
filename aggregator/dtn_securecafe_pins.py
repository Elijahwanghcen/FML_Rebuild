"""Re-pin DTN Management buildings (Michigan State) to their RentCafe floor-plans page (2026-12-17).

Why: DTN's Wix sites print no rents; each links "Floor Plans" to <x>.securecafe.com/onlineleasing/<slug>/floorplans.aspx.
Plain HTTP gets a 403 there, so research agents logged the portal as blocked and 42 DTN buildings had no rent. In
the shared scrape Chrome the page loads normally and prints "2 Bed - 1 Bath | Up to 875 Sq.Ft. <plan name> ...
Starting at $924.00" (rate per person on by-the-bed plans). rentcafe_inline / rentcafe_fp_detail / rentcafe_cards
don't match this theme (no ysi.floorplansList, fee button, fp-container-N, or card-title). text_rows with the
pattern below does. Plain HTTP is 403 and headless Chrome on a cloud VM can stay on the interstitial: pass
params.html_files = data/<campus>/chrome_pages/<slug>.html (a real Chrome capture) and text_rows reads that file
instead of fetching. A name that says "per person" is that resident's rent; other cards on the same page are the
whole apartment. basis_bed_match marks only those names. Do not put "per person" or "per bed" in params.note.

For each DTN building without a priced row: read the site's home page (rendered), take the securecafe floorplans
link, run text_rows, and when it returns priced rows write a locked pin (old pin backed up in the config under
"replaced_pin"). Writes under the config lock. Run refresh_listings.py <campus> --only <ids> --patch afterwards.

  python3 dtn_securecafe_pins.py [--dry]
"""
import argparse, glob, hashlib, json, re, shutil, time
from collections import defaultdict
from pathlib import Path

import listing_adapters  # noqa: F401  (legacy extractors on sys.path)
import listing_adapters_extra as X
from webtext import fetch_html

DATA = Path(__file__).resolve().parent.parent / "data"
D = DATA / "michigan_state"
# Sqft can be fractional ("Up to 837.5 Sq.Ft." on The Oaks). [\d,]+ drops that card.
# A plan name that says "per person" is that resident's rent. Do not put those words in params.note:
# basis() would then mark every row per_bed, including a whole-apartment plan on the same page.
PATTERN = (r"(?P<beds>\d+) Bed - (?P<baths>[\d.]+) Bath \| (?:Up to )?(?P<sqft>[\d,]+(?:\.\d+)?) Sq\.Ft\. (?P<name>[^$]{3,80}?) "
           r"\(img:.{0,200}? Starting at \$(?P<price>[\d,]+)(?:\.\d\d)?")
PARAMS = {"fetch": "render", "patterns": [{"pattern": PATTERN, "price_basis": "base"}],
          "basis_bed_match": "per person",
          "note": "SecureCafe floor plans page (DTN Management)",
          "empty_label": "floor plans page loaded; no plan priced today"}


def source_id(backend, url, params):
    p = {k: v for k, v in params.items() if k != "location_filter"}
    return "src_" + hashlib.sha1(json.dumps([backend, url, p], sort_keys=True).encode()).hexdigest()[:8]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    B = {b["objectID"]: b for b in json.loads((D / "out/buildings.json").read_text()) if not b.get("publish_hold")}
    U = defaultdict(list)
    for r in json.loads(Path(sorted(glob.glob(str(D / "out/units_20*.json")))[-1]).read_text()):
        U[r["property_objectID"]].append(r)
    todo = [o for o, b in B.items() if b.get("management_company") == "DTN Management" and not any(r.get("price_min") for r in U.get(o, []))]
    found, log = {}, []
    for o in todo:
        site = B[o].get("website_url")
        h = fetch_html(site, D / "cache" / "dtn", render="always") if site else ""
        links = sorted(set(re.findall(r'https://[a-z0-9-]+\.securecafe\.com/onlineleasing/[^"\'?#\s]+/floorplans\.aspx', h or "")))
        if not links:
            log.append({"objectID": o, "status": "no_securecafe_link"})
            continue
        rows = X.text_rows(links[0], PARAMS)
        priced = [r for r in rows if r.get("base_rent") not in ("", None)]
        log.append({"objectID": o, "url": links[0], "rows": len(rows), "priced": len(priced),
                    "sample": [(r["unit_or_floorplan_label"], r["base_rent"]) for r in priced[:3]]})
        print(o, len(priced), flush=True)
        if priced:
            found[o] = links[0]
        time.sleep(2)
    (D / "dtn_securecafe_log.json").write_text(json.dumps(log, indent=1))
    print(f"{len(todo)} DTN buildings without rent, {len(found)} priced from RentCafe")
    if a.dry or not found:
        return
    lock = DATA.parent / ".cfg_edit.lock"
    while True:
        try:
            lock.mkdir()
            break
        except FileExistsError:
            time.sleep(5)
    try:
        cfgp = D / "listing_config.json"
        shutil.copy(cfgp, D / "cache" / "listing_config.before_dtn.json")
        cfg = json.loads(cfgp.read_text())
        for p in cfg["properties"]:
            if p["objectID"] in found:
                old = {k: p.get(k) for k in ("backend", "url", "params", "source_id")}
                url = found[p["objectID"]]
                p.update({"backend": "text_rows", "url": url, "params": PARAMS, "extractor_type": "browser",
                          "source_type": "pms_portal", "source_id": source_id("text_rows", url, PARAMS), "locked": True,
                          "locked_from": "michigan_state_live_verified_2026-12-17", "replaced_pin": old})
        cfgp.write_text(json.dumps(cfg, indent=1))
    finally:
        lock.rmdir()
    print("pins written; next: python3 refresh_listings.py michigan_state --only", ",".join(found), "--patch")


if __name__ == "__main__":
    main()
