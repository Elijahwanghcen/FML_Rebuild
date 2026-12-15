"""Fix 3 of docs/POSTMORTEM_PRICING_2026-12-14.md: evidence for `no_public_pricing` pins.

A `no_public_pricing` pin is valid only with a quoted phrase ("Call for pricing", "Contact us for rates", "pricing
coming soon" ...) found on the building's home or floor-plans page, AND no leasing-portal link on those pages (a portal
link means: follow it first, price_fallback.hop). Five of the 33 postmortem buildings had the label while prices were
on the page.

  python3 no_pricing_evidence.py <campus>                  # check every no_public_pricing pin on the saved pages
  python3 no_pricing_evidence.py <campus> --live           # fetch the pin URL + home / floor-plans pages today
  python3 no_pricing_evidence.py <campus> --live --write   # store {quote, url, checked_at, how} on valid pins

--write only ADDS `no_public_pricing_evidence` to pins whose check is valid (rows never change; other fields untouched),
under the .cfg_edit.lock, re-reading listing_config.json first. The refresh report lists every no_public_pricing pin
with its quote and age, flags evidence older than 30 days, and lists pins without evidence as "unverified".
"""
import json
import os
import sys
import time
from pathlib import Path

from common import ROOT, campus, is_ils
import listing_adapters as LA  # noqa: F401  (HX.UA, extractors)
import price_fallback as PF

KINDS = ("home", "floorplans", "floorplans2", "fpdetail")


def raw_dir(cfg, p):
    """raw/<objectID>, else the raw dir whose build pages include the pin's URL (UT pins: town-lake-apartments -> town-lake)."""
    rd = cfg["dir"] / "raw" / p["objectID"]
    if rd.exists() or not p.get("url"):
        return rd
    want = p["url"].split("?")[0].rstrip("/").replace("http://", "https://").replace("://www.", "://")
    for mp in (cfg["dir"] / "raw").glob("*/meta.json"):
        try:
            pages = json.loads(mp.read_text()).get("pages") or {}
        except ValueError:
            continue
        if any((u or "").split("?")[0].rstrip("/").replace("http://", "https://").replace("://www.", "://") == want
               for u in pages.values()):
            return mp.parent
    return rd


def check(cfg, p, live=False):
    rd = raw_dir(cfg, p)
    meta = json.loads((rd / "meta.json").read_text()) if (rd / "meta.json").exists() else {"pages": {}}
    pages = dict(meta.get("pages") or {})
    htmls, how = {}, "saved page"
    if live:
        how = "live page"
        urls = {"home": pages.get("home") or meta.get("seed"), "floorplans": pages.get("floorplans"), "pin": p.get("url")}
        seen = set()
        for k, u in urls.items():
            if not u or u in seen or is_ils(u, cfg):
                continue
            seen.add(u)
            try:
                h = PF._live_html(u)
            except Exception:
                h = ""
            if h:
                kk = k if k != "pin" else ("floorplans" if "floorplans" not in htmls else "fpdetail")
                htmls[kk], pages[kk] = h, u
        when = time.strftime("%Y-%m-%d")
    else:
        for k in KINDS:
            f = rd / f"{k}.html"
            if f.exists():
                htmls[k] = f.read_text(errors="replace")
        stamps = [os.path.getmtime(rd / f"{k}.html") for k in htmls]
        when = time.strftime("%Y-%m-%d", time.localtime(max(stamps))) if stamps else time.strftime("%Y-%m-%d")
    meta2 = dict(meta, pages=pages)
    texts = PF.saved_texts(htmls, meta2)
    tg = PF.hop_targets(htmls, meta2, cfg, {"canonical_name": p.get("property_name") or "", "address": p.get("address")})
    ev = PF.evidence(texts, tg["portal_links"], when)
    ev["how"] = how
    stated = PF.rows_from_texts(texts)
    return ev, stated, bool(htmls)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    live, write = "--live" in sys.argv, "--write" in sys.argv
    cfg = campus(a[0])
    conf = json.load(open(cfg["dir"] / "listing_config.json"))["properties"]
    found = {}
    for p in conf:
        if p.get("backend") != "no_public_pricing":
            continue
        ev, stated, any_page = check(cfg, p, live)
        tag = "VALID" if ev["valid"] else "unverified"
        print(f"{p['objectID'][:36]:36} {'L' if p.get('locked') else 'u'} {tag:10} {ev['why'][:60]}", flush=True)
        if ev["quote"]:
            print(f"    quote: \"{ev['quote'][:140]}\" ({ev['url']}, {ev['checked_at']}, {ev['how']})")
        for u in ev["portal_links"][:3]:
            print(f"    portal link: {u[:120]}")
        for r in stated[:3]:
            print(f"    page states a rent: {r['unit_or_floorplan_label']} ${int(r['base_rent'])}")
        if not any_page:
            print("    no page to check (no saved page / not fetched)")
        if ev["valid"]:
            found[p["objectID"]] = {k: ev[k] for k in ("quote", "url", "checked_at", "how")}
    print(f"{len(found)} valid of {sum(1 for p in conf if p.get('backend') == 'no_public_pricing')} no_public_pricing pins")
    if write and found:
        lock = ROOT / ".cfg_edit.lock"
        while True:
            try:
                os.mkdir(lock)
                break
            except FileExistsError:
                time.sleep(5)
        try:
            path = cfg["dir"] / "listing_config.json"
            j = json.loads(path.read_text())          # re-read under the lock
            n = 0
            for p in j["properties"]:
                if p.get("backend") == "no_public_pricing" and p["objectID"] in found:
                    p["no_public_pricing_evidence"] = found[p["objectID"]]
                    n += 1
            path.write_text(json.dumps(j, indent=1, ensure_ascii=False))
            print(f"wrote evidence on {n} pins -> {path}")
        finally:
            os.rmdir(lock)


if __name__ == "__main__":
    main()
