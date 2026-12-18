"""Re-collect photos and amenities for buildings whose site re-opened under UT's ladder (2026-12-17).

block_check.py found 155 of 182 "blocked" hosts open with plain HTTP or the shared scrape Chrome. The 183 buildings on
those hosts still had gaps (photos under 5, no amenities) because nothing re-read them after the re-test. For each one:
  1. re-read the site's home page and up to 4 same-site pages whose link or path says gallery / photos / tour /
     amenities / features (webtext.fetch_html: plain HTTP, the shared scrape Chrome on a block), save them in
     raw/<id>/ (meta.json backed up as meta.before_refill.json) and record them in meta.json pages;
  2. amenities empty and not a condo: enrich_amenities.extract on the saved pages (old file kept as
     amenities.before_refill.json); patches out/amenities.json + n_amenities;
  3. photos under 5: building_photos.pick on the saved pages; only photos NOT already in the gallery are kept, as
     picks in data/_orchestration/reopened_refill/picks.json for the eye check (sheet) - photos.json is never rebuilt
     here, so photos removed by hand earlier stay removed. After the check, merge via photos_wide.json +
     photo_wide_apply.py.

  python3 reopened_refill.py [--only campus/id,...] [--dry]
"""
import argparse, json, re, shutil
from collections import defaultdict
from pathlib import Path

from common import campus as campus_cfg, is_ils, is_locator, site_enabled
from webtext import fetch_html, links, to_text
import enrich_amenities as EA
import building_photos as BP

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "_orchestration" / "reopened_refill"
HINT = re.compile(r"gallery|photos?|tour|amenit|feature|lifestyle|communit", re.I)
BLOCK = re.compile(r"just a moment|access denied|captcha|are you a human|verify you are human|attention required", re.I)


def host(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].lower()


def targets():
    B = {x["host"]: x for x in json.loads((DATA / "_orchestration/block_check.json").read_text())}
    S = {r["host"]: r for r in json.loads((DATA / "_orchestration/blocked_sites.json").read_text())}
    out = set()
    for h, x in B.items():
        if str(x.get("result", "")).startswith("works"):
            out.update(b for b in S.get(h, {}).get("buildings", []) if "/" in b)
    return sorted(out)


def fetch_pages(url, cache):
    h = fetch_html(url, cache)
    if not h or BLOCK.search(h[:5000]) or len(to_text(h, url)) < 300:
        return None
    pages = {"home": (url, h)}
    seen = {url.rstrip("/")}
    cands = [(u.split("?")[0].rstrip("/"), t) for u, t in links(h, url) if HINT.search(u.split("//", 1)[-1].split("/", 1)[-1] + " " + t)]
    for u, t in cands:
        if u in seen or is_ils(u) or is_locator(u) or re.search(r"\.(pdf|jpg|png)$|apply|login|portal|blog", u, re.I):
            continue
        seen.add(u)
        p = fetch_html(u, cache)
        if not p or BLOCK.search(p[:5000]):
            continue
        kind = "gallery" if re.search(r"gallery|photo|tour", u + " " + t, re.I) else "amenities"
        n = sum(1 for k in pages if k.startswith(kind))
        pages[f"{kind}{'' if n == 0 else n + 1}"] = (u, p)
        if len(pages) >= 5:
            break
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    T = a.only.split(",") if a.only else targets()
    OUT.mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    for k in T:
        c, oid = k.split("/", 1)
        by[c].append(oid)
    log, picks = [], {}
    for c, ids in by.items():
        try:
            cfg = campus_cfg(c)
        except Exception:
            continue
        d = cfg["dir"]
        if not (d / "out/buildings.json").exists():
            continue
        B = {b["objectID"]: b for b in json.loads((d / "out/buildings.json").read_text())}
        A = {x["objectID"]: x for x in json.loads((d / "out/amenities.json").read_text())}
        P = json.loads((d / "out/photos.json").read_text())
        amen_got = {}
        for oid in ids:
            b = B.get(oid)
            if not b or b.get("publish_hold") or not b.get("website_url"):
                continue
            n_ph = len((P.get(oid) or {}).get("gallery") or [])
            need_am = not any((A.get(oid) or {}).get("features", {}).values()) and b.get("property_type") != "condo"
            if n_ph >= 5 and not need_am:
                continue
            if not site_enabled(b["website_url"])[0]:
                log.append({"id": f"{c}/{oid}", "status": "site_switched_off"})
                continue
            try:
                pages = fetch_pages(b["website_url"], d / "cache" / "refill")
            except Exception as e:
                pages = None
                log.append({"id": f"{c}/{oid}", "status": f"error {str(e)[:80]}"})
                continue
            if not pages:
                log.append({"id": f"{c}/{oid}", "status": "still_blocked_or_empty"})
                continue
            entry = {"id": f"{c}/{oid}", "status": "read", "pages": {k: u for k, (u, _) in pages.items()}}
            if a.dry:
                log.append(entry)
                continue
            rd = d / "raw" / oid
            rd.mkdir(parents=True, exist_ok=True)
            mp = rd / "meta.json"
            meta = json.loads(mp.read_text()) if mp.exists() else {"slug": oid}
            if mp.exists() and not (rd / "meta.before_refill.json").exists():
                shutil.copy(mp, rd / "meta.before_refill.json")
            for k, (u, h) in pages.items():
                (rd / f"{k}.html").write_text(h)
            meta.update({"status": "ok", "seed": b["website_url"],
                         "pages": {**(meta.get("pages") or {}), **{k: u for k, (u, _) in pages.items()}}})
            mp.write_text(json.dumps(meta, indent=1))
            if need_am:
                ap_ = rd / "amenities.json"
                if ap_.exists():
                    if (rd / "amenities.before_refill.json").exists():   # a re-run: keep the first backup
                        ap_.unlink()
                    else:
                        shutil.move(ap_, rd / "amenities.before_refill.json")
                r = EA.extract(cfg, oid)
                entry["amenities"] = r.get("n", 0)
                if r.get("n"):
                    amen_got[oid] = r
                elif (rd / "amenities.before_refill.json").exists() and not ap_.exists():
                    shutil.move(rd / "amenities.before_refill.json", ap_)
            if n_ph < 5:
                have = {g["src"].split("?")[0] for g in (P.get(oid) or {}).get("gallery") or []}
                r = BP.pick(oid, b, rd, 999)[1]
                new = [g for g in r["gallery"] if g["src"].split("?")[0] not in have]
                entry["new_photos"] = len(new)
                if new:
                    picks[f"{c}/{oid}"] = [{**g, "source": "own_site", "certainty": 8, "outside": None,
                                            "note": "reopened_refill 2026-12-17; needs eye check"} for g in new]
            log.append(entry)
            print(entry["id"], entry.get("amenities", "-"), entry.get("new_photos", "-"), flush=True)
        if amen_got:
            shutil.copy(d / "out/amenities.json", d / "cache/amenities.before_refill.json")
            order = list(A)
            for oid, r in amen_got.items():
                A.setdefault(oid, {"objectID": oid}).update({"features": r["features"], "amenities": r["amenities"], "amenity_data": "ok"})
            (d / "out/amenities.json").write_text(json.dumps([A[k] for k in order] + [A[k] for k in A if k not in order], indent=1))
            BL = json.loads((d / "out/buildings.json").read_text())
            for x in BL:
                if x["objectID"] in amen_got:
                    x["n_amenities"] = amen_got[x["objectID"]]["n"]
            (d / "out/buildings.json").write_text(json.dumps(BL, indent=1))
    (OUT / "log.json").write_text(json.dumps(log, indent=1))
    (OUT / "picks.json").write_text(json.dumps(picks, indent=1))
    from collections import Counter
    print(Counter(x["status"] for x in log), "| amenities filled:", sum(1 for x in log if x.get("amenities")),
          "| buildings with new photos:", len(picks), "photos:", sum(len(v) for v in picks.values()))


if __name__ == "__main__":
    main()
