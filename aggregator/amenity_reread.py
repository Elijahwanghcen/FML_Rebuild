"""Second amenity read for buildings that have a website but ended up with no amenities (2026-12-17).

Why: enrich_amenities reads only the pages enrich_site saved. On the 12 new campuses 173 live apartments had none:
56 had only their home page saved, 18 got their website after the crawl (meta still "no_website"), 14 were
"manager_home_only", 6 were never crawled, and 14 had an amenities page but the read still found nothing. This
re-reads the live site: the home page plus up to 3 same-site pages whose link text or path says amenities, features,
community or lifestyle. It saves them as amenities*.html, records them in meta.json, and runs the normal
enrich_amenities.extract on them, so the output format and evidence rules are unchanged.

Backups: meta.json -> meta.before_reread.json, amenities.json -> amenities.before_reread.json. Only buildings whose
amenities are empty are touched. Blocked sites (403, bot check, empty render) are listed in
data/<campus>/amenity_reread_log.json for Elijah. Patches out/amenities.json and n_amenities afterwards, like
realvista_amenities.py.

  python3 amenity_reread.py <campus> [--only id,id] [--dry]
"""
import argparse, json, re, shutil
from pathlib import Path

from common import campus as campus_cfg, is_ils, is_locator
from webtext import fetch_html, links, to_text
import enrich_amenities as EA

HINT = re.compile(r"amenit|feature|communit|lifestyle|perks|living|residents?-life|the-property|about", re.I)
BLOCKED = re.compile(r"access denied|attention required|just a moment|captcha|are you a robot|request blocked|403 forbidden", re.I)


def pages_for(url, cache):
    h = fetch_html(url, cache)
    if not h or BLOCKED.search(h[:4000]) or len(to_text(h, url)) < 300:
        return None, "blocked_or_empty"
    out = {"home": (url, h)}
    seen = {url.rstrip("/")}
    cands = sorted(((u, t) for u, t in links(h, url) if HINT.search(u.split("//", 1)[-1].split("/", 1)[-1] + " " + t)),
                   key=lambda x: 0 if re.search(r"amenit|feature", x[0] + x[1], re.I) else 1)
    for u, _ in cands:
        u = u.split("?")[0].rstrip("/")
        if u in seen or is_ils(u) or is_locator(u) or re.search(r"\.(pdf|jpg|png)$|/blog/|/news/|apply|login|portal", u, re.I):
            continue
        seen.add(u)
        p = fetch_html(u, cache)
        if p and not BLOCKED.search(p[:4000]):
            out[f"amenities{'' if len(out) == 1 else len(out)}"] = (u, p)
        if len(out) >= 4:
            break
    return out, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--only")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    cfg = campus_cfg(a.campus)
    d = cfg["dir"]
    B = json.loads((d / "out/buildings.json").read_text())
    A = {x["objectID"]: x for x in json.loads((d / "out/amenities.json").read_text())}
    only = set(a.only.split(",")) if a.only else None
    todo = [b for b in B if b.get("website_url") and b.get("property_type") != "condo" and not b.get("publish_hold")
            and (only is None or b["objectID"] in only) and not any((A.get(b["objectID"]) or {}).get("features", {}).values())]
    log, got = [], {}
    for b in todo:
        oid, url = b["objectID"], b["website_url"]
        if is_ils(url):
            log.append({"objectID": oid, "status": "skipped_ils", "url": url})
            continue
        rd = d / "raw" / oid
        rd.mkdir(parents=True, exist_ok=True)
        try:
            pages, why = pages_for(url, d / "cache" / "reread")
        except Exception as e:
            pages, why = None, f"error: {str(e)[:120]}"
        if not pages:
            log.append({"objectID": oid, "status": why, "url": url})
            print(oid, why, flush=True)
            continue
        if a.dry:
            log.append({"objectID": oid, "status": "dry", "pages": {k: u for k, (u, _) in pages.items()}})
            continue
        mp = rd / "meta.json"
        meta = json.loads(mp.read_text()) if mp.exists() else {"slug": oid}
        if mp.exists():
            shutil.copy(mp, rd / "meta.before_reread.json")
        for k, (u, h) in pages.items():
            (rd / f"{k}.html").write_text(h)
        meta.update({"status": "ok", "seed": url, "pages": {**{k: v for k, v in (meta.get("pages") or {}).items()
                     if (rd / f"{k}.html").exists()}, **{k: u for k, (u, _) in pages.items()}}})
        mp.write_text(json.dumps(meta, indent=1))
        ap_ = rd / "amenities.json"
        if ap_.exists():
            shutil.move(ap_, rd / "amenities.before_reread.json")
        res = EA.extract(cfg, oid)
        n = res.get("n", 0)
        log.append({"objectID": oid, "status": "ok" if n else "read_nothing", "n": n, "pages": list(pages),
                    "llm_failed": res.get("llm_failed", False)})
        if n:
            got[oid] = res
        print(oid, n, flush=True)
    (d / "amenity_reread_log.json").write_text(json.dumps(log, indent=1))
    print(f"{len(todo)} tried, {len(got)} filled -> {d / 'amenity_reread_log.json'}")
    if a.dry or not got:
        return
    shutil.copy(d / "out/amenities.json", d / "cache/amenities.before_reread.json")
    shutil.copy(d / "out/buildings.json", d / "cache/buildings.before_reread.json")
    order = [x["objectID"] for x in json.loads((d / "out/amenities.json").read_text())]
    for oid, r in got.items():
        e = A.setdefault(oid, {"objectID": oid})
        e.update({"features": r["features"], "amenities": r["amenities"], "amenity_data": "ok"})
    (d / "out/amenities.json").write_text(json.dumps([A[k] for k in order] + [A[k] for k in A if k not in order], indent=1))
    for b in B:
        if b["objectID"] in got:
            b["n_amenities"] = got[b["objectID"]]["n"]
    (d / "out/buildings.json").write_text(json.dumps(B, indent=1))


if __name__ == "__main__":
    main()
