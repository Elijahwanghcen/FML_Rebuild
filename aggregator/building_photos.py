"""Building photos (cover + gallery) from the property's own pages, saved by the build crawl. No LLM, no new crawl.

FML_Data's live UT buildings got their photos from Google Places (342 of 414) and hand picks. Rebuild never had a photo
step in the pipeline (reference/photo_pass is a hand-run kit), so its outputs had 0 photos. This is the automatic part
of that kit, run over data/<campus>/raw/<objectID>/{home,gallery*,amenities*}.html:

  1. candidates: og:image of the home page first, then gallery pages, then the home page, then amenity pages
     (lazy srcset / data-src / CSS backgrounds handled by plan_images._imgs). Never from a listing site (is_ils).
  2. dropped by name: logos, icons, plan-like names (plan_images.BAD_IMG / STRONG / PLANISH).
  3. downloaded and checked (plan_images.image_gate): must be photo_like (a flat border = plan or render), at least
     500x300, aspect 1:1.6 to 3.2:1 (PLAYBOOK Part 2 5c). Same image at two sizes kept once.
  4. no cap per building: every true photo (Elijah, 2026-12-16 later; was 10, before that 5), an exterior first as the cover; caption from alt text, else from words in the file name, else "<name> photo".

Writes data/<campus>/out/photos.json: {objectID: {"cover": url, "gallery": [{src, title, source_page, w, h}]}}.
Every photo still needs a look by eye before it is published (reference/photo_pass/sheet.py makes contact sheets);
publish only through tools/rmr-building-publisher (gallery is filled only when the live profile has none).

  python3 building_photos.py <campus> [--only objectID] [--max 8]
"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

import lxml.html
from common import campus, is_ils
import plan_images as PI
import listing_adapters as LA

MIN_W, MIN_H = 500, 300          # PLAYBOOK Part 2 5c (small condo sites top out near 450-600 px)
CAPTIONS = [(r"pool", "Pool"), (r"fitness|gym|weight", "Fitness center"), (r"kitchen", "Apartment kitchen"),
            (r"living", "Living room"), (r"bedroom|bed[-_ ]?room", "Bedroom"), (r"bath", "Bathroom"),
            (r"clubhouse|lounge|lobby", "Resident lounge"), (r"study", "Study room"), (r"courtyard|patio", "Courtyard"),
            (r"roof|sky", "Rooftop"), (r"aerial|drone", "Aerial view"), (r"exterior|building|facade|outside|front", "Building exterior")]
PAGE_ORDER = [r"^gallery", r"^photos?", r"^home$", r"^amenit"]
# not the place (PLAYBOOK Part 2 5a): the campus, landmarks, maps, team shots, promo graphics, AI-generated images
# (base44 "*_generated_*"), a realtor home page's slider. Names only; the eye check decides.
NOT_PLACE = re.compile(r"ut[-_]?tower|stadium|capitol|skyline|downtown|campus[-_]?map|[-_]map[-_.]|neighborhood|"
                       r"team|staff|headshot|award|promo|special|move[-_]?in[-_]?special|apply[-_]?now|opengraph[-_]default|"
                       r"instagram|fbcdn|^\d{6,}_\d{6,}_\d+_n|_generated_|^slide\d+\.",
                       re.I)


def caption(alt, src, name):
    alt = re.sub(r"\s+", " ", alt or "").strip()
    sloganish = len(alt.split()) <= 4 and alt.count(".") >= 2
    if 4 <= len(alt) <= 120 and not sloganish and not re.search(r"^(image|photo|img|picture)\s*\d*$|\.(jpe?g|png|webp)$", alt, re.I):
        return alt[:200]
    words = src.split("?")[0].rsplit("/", 1)[-1].lower()
    for rx, cap in CAPTIONS:
        if re.search(rx, words):
            return cap
    return f"{name} photo"


def candidates(rd, meta, website, live=None):
    pages = live or {f.stem: f for f in rd.glob("*.html")}
    urls = meta.get("pages") or {}
    out, seen = [], set()

    def add(src, alt, page):
        key = re.sub(r"[-_]?\d{2,4}x\d{2,4}(?=\.\w+$)|\?.*$", "", src)
        if src and key not in seen and not is_ils(src):
            seen.add(key)
            out.append((src, alt, page))

    home = pages.get("home")
    if home:
        t = home if isinstance(home, str) else home.read_text(errors="replace")
        for m in re.finditer(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', t):
            add(urljoin(urls.get("home") or website or "", m.group(1)), "", urls.get("home") or website)
    for rx in PAGE_ORDER:
        for stem in sorted(s for s in pages if re.search(rx, s)):
            base = urls.get(stem) or website or ""
            try:
                pg = pages[stem]
                doc = lxml.html.fromstring(pg.encode() if isinstance(pg, str) else pg.read_bytes())
            except Exception:
                continue
            for src, alt in PI._imgs(doc, base):
                fname = src.split("?")[0].rsplit("/", 1)[-1]
                if PI.STRONG.search(fname) or (PI.PLANISH.search(fname) and not PI.PHOTO.search(fname)):
                    continue
                add(src, alt, base)
    return [c for c in out if not NOT_PLACE.search(c[0].split("?")[0].rsplit("/", 1)[-1] + " " + c[1])]


def pick(oid, b, rd, cap):
    mp = rd / "meta.json"
    meta = json.loads(mp.read_text()) if mp.exists() else {}
    cands = [c for c in candidates(rd, meta, b.get("website_url")) if c[0].startswith(("http://", "https://"))][:300]  # was [:30]; no cap on photos (2026-12-16) so read every candidate
    got, sizes, dead, relive = [], set(), 0, False
    i = 0
    while i < len(cands):
        src, alt, page = cands[i]
        i += 1
        if dead >= 3 and len(got) < 3 and not relive:
            # the saved pages are old and their images are gone (404): re-read the live gallery/home pages once
            relive = True
            live = {}
            for stem, url in (meta.get("pages") or {}).items():
                if re.search(r"^(gallery|photos?|home|amenit)", stem) and url and not is_ils(url):
                    try:
                        live[stem] = LA.HX.fetch(url)
                    except Exception:
                        pass
            if live:
                fresh = [c for c in candidates(rd, meta, b.get("website_url"), live)
                         if c[0].startswith(("http://", "https://")) and c[0] not in {x[0] for x in cands}][:300]
                cands = cands[:i] + fresh

        if len(got) >= cap:
            break
        g = PI.image_gate(src)
        if "404" in str(g.get("error", "")) or "403" in str(g.get("error", "")):
            dead += 1
        if not g.get("ok") or g["verdict"] != "photo_like":
            continue
        w, h = g["w"], g["h"]
        if w < MIN_W or h < MIN_H or not (1 / 1.6 <= w / h <= 3.2):
            continue
        if (w, h, g.get("border_uniformity")) in sizes:
            continue
        sizes.add((w, h, g.get("border_uniformity")))
        url = re.sub(r"^http://", "https://", g["final_url"])
        got.append({"src": url, "title": caption(alt, src, b.get("canonical_name") or oid), "source_page": page,
                    "w": w, "h": h})
    ext = [g for g in got if re.search(r"exterior|building|aerial|facade|outside|entrance|community", g["title"], re.I)]
    return oid, {"cover": (ext or got or [{"src": None}])[0]["src"], "gallery": got, "candidates": len(cands),
                 "check_by_eye": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--only")
    ap.add_argument("--max", type=int, default=999)   # no cap, every true photo, cover first (Elijah, 2026-12-16 later; was 10, before that 5)
    a = ap.parse_args()
    cfg = campus(a.campus)
    bl = json.loads((cfg["dir"] / "out" / "buildings.json").read_text())
    bl = bl if isinstance(bl, list) else list(bl.values())
    out_f = cfg["dir"] / "out" / "photos.json"
    res = json.loads(out_f.read_text()) if out_f.exists() and a.only else {}
    jobs = [(b["objectID"], b, cfg["dir"] / "raw" / b["objectID"]) for b in bl
            if (not a.only or b["objectID"] == a.only) and (cfg["dir"] / "raw" / b["objectID"]).is_dir()]
    with ThreadPoolExecutor(6) as ex:
        for oid, r in ex.map(lambda j: pick(*j, a.max), jobs):
            res[oid] = r
            print(f"  {oid[:40]:40} {len(r['gallery'])} photos (of {r['candidates']} candidates)", flush=True)
    out_f.write_text(json.dumps(res, indent=1, sort_keys=True))
    n = sum(1 for r in res.values() if r["gallery"])
    print(f"{n}/{len(bl)} buildings with photos, {sum(len(r['gallery']) for r in res.values())} photos -> {out_f}")


if __name__ == "__main__":
    sys.exit(main())
