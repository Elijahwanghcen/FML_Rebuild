"""Wide photo pass, merge 2 (2026-12-17): Google Images sheet picks + agent outputs -> data/<campus>/photos_wide.json, then photo_wide_apply.py apply.
Sources: sheet.picks + sheet_extra.picks (rows in export/sheet_picks_rows.json), sheet_redo.picks (rows in export/sheet_redo_rows.json), sheet_round3.picks (rows in export/sheet_round3_rows.json), official_O.json, google_A.json, google_B.json.
Three piles, by the image's real host and its page's host:
  listing site (is_ils or LISTING below)  -> data/<campus>/private/photos_listing_pile.json   held: Elijah decides before any of it is published
  off-limits list host                     -> downloaded to data/<campus>/local_photos/<id>/  local only, labelled
  everything else (own site, manager, realtor/brokerage, locator, press, Yelp ...) -> photos_wide.json -> out/photos.json, only if the image loads
No cap per building (Elijah). Cover = first outside shot.
CAMPUSES="slug1 slug2" PHOTO_WIDE_DIR=<work dir> python3 aggregator/photo_wide/merge_picks.py [--dry]"""
import json, re, sys, io, collections
from pathlib import Path
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path.home() / "FML_rebuild/aggregator"))
from common import DATA, is_ils
from photo_wide_pick import fetch, norm
from PIL import Image
import os, datetime
W = Path(os.environ.get("PHOTO_WIDE_DIR", DATA / "_orchestration/photo_wide")); DRY = "--dry" in sys.argv; TODAY = datetime.date.today().isoformat()
CAMPUSES = (os.environ.get("CAMPUSES") or "florida uiuc minnesota purdue fiu washington nyu penn_state michigan_state").split()
# listing / student-housing portals the is_ils() pattern does not catch
LISTING = re.compile(r"(^|\.)(forrentuniversity|rentcafe|uhomes|uhzcdn|student|amberstudent|universityliving|hoolihome|iroomit|rentberry|rentler|brightplace|"
                     r"wheree|where-e|openigloo|after55|apartmenthomeliving|estately|houzeo|rimarketplace|propertyshark|findmyplace|udigs|dawgdigs|boilerapartments|"
                     r"purdueguru|zillowstatic|rdcpix|cdn-redfin|zumpercdn|offcampusimages|rcp-prod-uploads|apartmentlist|hotpads|transparentcity|cityrealty|"
                     r"accommodationengine|mapcarta|ibsrv)\.[a-z.]+$", re.I)
T = json.load(open(W / "google_todo.json"))
def host(u): return urlsplit(u if "://" in u else "http://" + u).netloc.lower().removeprefix("www.")
def listing(src, page):
    if host(page) in ("rentcafe.com",) or is_ils(page) or is_ils(src): return True
    if host(src).endswith("rentcafe.com") and not host(page).endswith("rentcafe.com"): return False      # Yardi image CDN on the building's own site
    return bool(LISTING.search(host(src)) or LISTING.search(host(page)))
def _sites(c):
    f = DATA / c / "off_limits_sites.json"
    if not f.exists(): return []
    d = json.load(open(f)); d = d.get("sites", []) if isinstance(d, dict) else d
    return [x for x in d if isinstance(x, dict) and x.get("host") and x.get("status", "off_limits") == "off_limits"]
OFF = {c: {host(x["host"]) for x in _sites(c)} for c in CAMPUSES}
names = {}
for c in CAMPUSES:
    for b in json.load(open(DATA / c / "out/buildings.json")): names[c + "/" + b["objectID"]] = b["canonical_name"]

# 1. collect every pick, in order: official site first, then agents, then sheet picks
rows = collections.defaultdict(list)
for f, src_lbl in (("official_O.json", "wide_official_O"), ("google_A.json", "google_images_A"), ("google_B.json", "google_images_B")):
    for k, v in json.load(open(W / f)).items():
        for x in v: rows[k].append(dict(src=x["src"], page=x.get("page") or x.get("source_page") or "", title=x.get("title") or "", w=x.get("w") or 0, h=x.get("h") or 0, outside=bool(x.get("outside")), certainty=x.get("certainty") or 8, source=src_lbl))
cert, order = {}, collections.defaultdict(list)
for fn in ("sheet.picks", "sheet_extra.picks"):
    for l in open(W / fn):
        m = re.match(r"^(\d+):([^#]*)", l)
        if not m: continue
        i = int(m[1]); z = re.search(r"~(\d+)", m[2]); cert.setdefault(i, int(z[1]) if z else 8)
        order[i] += [int(x) for x in re.sub(r"~\d+", "", m[2]).split() if x.isdigit() and int(x) not in order[i]]
by = {(r["i"], r["n"]): r for r in json.load(open(W / "export/sheet_picks_rows.json"))}
for i, ns in order.items():
    t = T[i]; k = t["campus"] + "/" + t["id"]
    for j, n in enumerate(ns):
        r = by.get((i, n))
        if not r: continue
        rows[k].append(dict(src=r["src"], page=r["page"], title=names.get(k, t["name"]) + (" exterior" if j == 0 else " photo"), w=r["w"], h=r["h"], outside=j == 0, certainty=cert[i], source="google_images_sheet"))
# redo round (sheet_redo.picks): its own rows file, since the redo searches reused some indexes (0, 4, 5, 7 ...) with new results
rr = W / "export/sheet_redo_rows.json"
if rr.exists():
    by2 = {(r["i"], r["n"]): r for r in json.load(open(rr))}
    for l in open(W / "sheet_redo.picks"):
        m = re.match(r"^(\d+):([^#]*)", l)
        if not m: continue
        i = int(m[1]); z = re.search(r"~(\d+)", m[2]); c2 = int(z[1]) if z else 8
        ns = list(dict.fromkeys(int(x) for x in re.sub(r"~\d+", "", m[2]).split() if x.isdigit()))
        t = T[i]; k = t["campus"] + "/" + t["id"]
        for j, n in enumerate(ns):
            r = by2.get((i, n))
            if not r: continue
            rows[k].append(dict(src=r["src"], page=r["page"], title=names.get(k, t["name"]) + (" exterior" if j == 0 else " photo"), w=r["w"], h=r["h"], outside=j == 0, certainty=c2, source="google_images_sheet_redo"))

# round 3 (sheet_round3.picks, 2026-12-17): rows in export/sheet_round3_rows.json (marker GR3DUMP)
r3 = W / "export/sheet_round3_rows.json"
if r3.exists():
    by3 = {(r["i"], r["n"]): r for r in json.load(open(r3))}
    for l in open(W / "sheet_round3.picks"):
        m = re.match(r"^(\d+):([^#]*)", l)
        if not m: continue
        i = int(m[1]); z = re.search(r"~(\d+)", m[2]); c3 = int(z[1]) if z else 8
        ns = list(dict.fromkeys(int(x) for x in re.sub(r"~\d+", "", m[2]).split() if x.isdigit()))
        t = T[i]; k = t["campus"] + "/" + t["id"]; first = True
        for n in ns:
            r = by3.get((i, n))
            if not r: continue
            rows[k].append(dict(src=r["src"], page=r["page"], title=names.get(k, t["name"]) + (" exterior" if first else " photo"), w=r["w"], h=r["h"], outside=first, certainty=c3, source="google_images_round3"))
            first = False

# 2. sort into piles
pile = {"keep": collections.defaultdict(list), "listing": collections.defaultdict(list), "off": collections.defaultdict(list)}
skipped = collections.Counter()
for k, v in rows.items():
    c, oid = k.split("/", 1)
    if c not in CAMPUSES or k not in names: skipped["not a building: " + k] += 1; continue
    seen = set()
    for x in v:
        x["src"] = re.sub(r"^http:", "https:", x["src"]); n = norm(x["src"])
        if n in seen: continue
        seen.add(n)
        p = "listing" if listing(x["src"], x["page"]) else "off" if (host(x["src"]) in OFF.get(c, ()) or host(x["page"]) in OFF.get(c, ())) else "keep"
        pile[p][k].append(x)
print({p: (len(m), sum(map(len, m.values()))) for p, m in pile.items()}, dict(skipped) or "")

# 3. keep pile: only images that load (curl, no referer)
def ok(u):
    try:
        code, b, _ = fetch(u)
        if code != "200" or len(b) < 3000: return False, code
        im = Image.open(io.BytesIO(b)); return True, im.size
    except Exception as e: return False, str(e)[:40]
flat = [(k, x) for k, v in pile["keep"].items() for x in v]
with ThreadPoolExecutor(16) as ex: res = list(ex.map(lambda kx: ok(kx[1]["src"]), flat))
bad = [(k, x["src"], r[1]) for (k, x), r in zip(flat, res) if not r[0]]
for (k, x), r in zip(flat, res):
    if r[0] and isinstance(r[1], tuple) and not (x["w"] and x["h"]): x["w"], x["h"] = r[1]
good = collections.defaultdict(list)
for (k, x), r in zip(flat, res):
    if r[0]: good[k].append(x)
print("keep pile checked", len(flat), "loads", sum(r[0] for r in res), "fails", len(bad))
json.dump(bad, open(W / "export/merge2_failed_loads.json", "w"), indent=0)
if DRY: sys.exit()

# 4. write
for c in CAMPUSES:
    f = DATA / c / "photos_wide.json"; D = json.load(open(f)) if f.exists() else {}; n = 0
    for k, v in good.items():
        cc, oid = k.split("/", 1)
        if cc != c: continue
        have = {norm(g["src"]) for g in D.get(oid, [])}
        add = [dict(src=x["src"], title=x["title"], source_page=x["page"], w=x["w"], h=x["h"], source=x["source"], outside=x["outside"], certainty=x["certainty"], checked_by_eye=TODAY) for x in v if norm(x["src"]) not in have]
        if add and add[0]["outside"] is False and any(a["outside"] for a in add): add.sort(key=lambda a: not a["outside"])
        D[oid] = D.get(oid, []) + add; n += len(add)
    json.dump(D, open(f, "w"), indent=1, ensure_ascii=False)
    L = {k.split("/", 1)[1]: [dict(src=x["src"], title=x["title"], source_page=x["page"], w=x["w"], h=x["h"], source=x["source"], outside=x["outside"], certainty=x["certainty"], listing_site=True, checked_by_eye=TODAY) for x in v] for k, v in pile["listing"].items() if k.startswith(c + "/")}
    (DATA / c / "private").mkdir(exist_ok=True)
    json.dump({"note": "Photos whose image or page is on a listing site (Zillow, Apartments.com, Realtor, Redfin, Zumper ...), found through Google Images (1 search, 1 click, 1 copy). Held: Elijah decides before any of it is published. Not in out/photos.json.", "buildings": L}, open(DATA / c / "private/photos_listing_pile.json", "w"), indent=1, ensure_ascii=False)
    print(c, "photos_wide +", n, "| listing pile", len(L), "bldgs", sum(map(len, L.values())), "photos")
for k, v in pile["off"].items():
    c, oid = k.split("/", 1); fo = DATA / c / "local_photos" / oid; fo.mkdir(parents=True, exist_ok=True); lf = fo / "labels.json"
    lab = json.load(open(lf)) if lf.exists() else {"label": f"{c} / {names[k]}", "note": "Downloaded from a site on our off-limits list (Elijah's OK, 2026-12-16). Local only: not committed, not published.", "photos": []}
    have = {norm(p["src"]) for p in lab["photos"]}
    for x in v:
        if norm(x["src"]) in have: continue
        code, b, _ = fetch(x["src"])
        if code != "200": continue
        ext = re.search(r"\.(jpe?g|png|webp|avif)$", x["src"], re.I); fn = f"{c}__{oid}__{len(lab['photos']) + 1:02d}.{(ext[1] if ext else 'jpg').lower()}"
        (fo / fn).write_bytes(b); lab["photos"].append({"file": fn, "campus": c, "building": oid, **x})
    json.dump(lab, open(lf, "w"), indent=1, ensure_ascii=False)
print("local-only (off-limits) buildings", len(pile["off"]))
