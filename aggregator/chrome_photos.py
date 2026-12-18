"""Photo candidates from the 2026-12-17 Chrome captures and the reopened-site re-read -> size check -> contact sheets.

  python3 chrome_photos.py sheets     download every candidate (Chrome UA, 6 at a time), keep >= 500x300 and aspect
                                      1:1.6 .. 3.2:1, drop exact duplicates; one numbered contact sheet per building in
                                      data/_orchestration/chrome_capture_2026-12-17/sheets/; candidates.json lists them.
  python3 chrome_photos.py apply      reads sheets/drops.txt ("campus/id: 3,7,12" or "campus/id: !" = drop all; lines
                                      starting "out campus/id: 1,4" mark exterior shots, which lead) and appends the kept
                                      photos to data/<campus>/photos_wide.json (backup cache/photos_wide.before_chrome.json).
                                      Then run photo_wide_apply.py apply.
RentCafe paths ("s3/...") become resource.rentcafe.com/image/upload/q_auto,f_auto,c_limit,w_1600/<path>; RentCafe
thumbnail transforms (c_fill,w_576...) are swapped for the same c_limit,w_1600 form.
"""
import hashlib, io, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw

DATA = Path(__file__).resolve().parent.parent / "data"
CAP = DATA / "_orchestration" / "chrome_capture_2026-12-17"
SH = CAP / "sheets"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
RC = "https://resource.rentcafe.com/image/upload/q_auto,f_auto,c_limit,w_1600/"


def full(u):
    if u.startswith("s3/"):
        return RC + u
    m = re.match(r"https://resource\.rentcafe\.com/image/upload/.*?/(s3/.+)$", u)
    return RC + m[1] if m else u


def cands():
    out = {}
    for f in sorted(CAP.glob("*__*.json")):
        c, oid = f.stem.split("__", 1)
        d = json.loads(f.read_text())
        page = next((p for p in d.get("pages", []) if re.search(r"gallery|photo", p, re.I)), d["site"])
        out[f"{c}/{oid}"] = [{"src": full(p), "source_page": page, "source": "own_site_chrome_capture"} for p in d.get("photos", [])]
    rp = DATA / "_orchestration/reopened_refill/picks.json"
    if rp.exists():
        for k, v in json.loads(rp.read_text()).items():
            out.setdefault(k, []).extend({"src": full(g["src"]), "source_page": g["source_page"], "source": "own_site",
                                          "title0": g.get("title")} for g in v)
    return out


def get(u):
    try:
        r = subprocess.run(["curl", "-sL", "--max-time", "25", "-A", UA, u], capture_output=True)
        im = Image.open(io.BytesIO(r.stdout)); im.load()
        return r.stdout, im
    except Exception:
        return None, None


def sheets():
    SH.mkdir(parents=True, exist_ok=True)
    C = cands()
    keep = {}
    for k, L in C.items():
        seen, ok = set(), []
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda g: (g, *get(g["src"])), L))
        for g, raw, im in res:
            if im is None:
                continue
            w, h = im.size
            a = w / h
            hsh = hashlib.md5(im.convert("L").resize((16, 16)).tobytes()).hexdigest()
            if w < 500 or h < 300 or not (1 / 1.6 <= a <= 3.2) or hsh in seen:
                continue
            seen.add(hsh)
            ok.append({**g, "w": w, "h": h, "_im": im})
        keep[k] = ok
        # sheet
        n = len(ok)
        if not n:
            print(k, 0); continue
        cols = 6; tw, th = 220, 150; rows = (n + cols - 1) // cols
        S = Image.new("RGB", (cols * tw, rows * (th + 18)), "white"); D = ImageDraw.Draw(S)
        for i, g in enumerate(ok):
            t = g["_im"].convert("RGB"); t.thumbnail((tw - 6, th - 6))
            x, y = (i % cols) * tw, (i // cols) * (th + 18)
            S.paste(t, (x + 3, y + 3)); D.text((x + 4, y + th + 2), f"{i}  {g['w']}x{g['h']}", fill="black")
        S.save(SH / (k.replace("/", "__") + ".jpg"), quality=70)
        print(k, n, flush=True)
    for v in keep.values():
        for g in v:
            g.pop("_im", None)
    (SH / "candidates.json").write_text(json.dumps(keep, indent=1))


def apply():
    K = json.loads((SH / "candidates.json").read_text())
    drops, outs = {}, {}
    for l in (SH / "drops.txt").read_text().splitlines():
        m = re.match(r"\s*(out\s+)?(\S+?/\S+?)\s*:\s*(!|[\d, ]*)", l)
        if not m:
            continue
        tgt = outs if m[1] else drops
        tgt[m[2]] = "all" if m[3] == "!" else {int(x) for x in re.findall(r"\d+", m[3])}
    by = {}
    for k, L in K.items():
        if drops.get(k) == "all":
            continue
        c, oid = k.split("/", 1)
        name = oid.replace("-", " ").title()
        o = outs.get(k, set())
        idx = [i for i in o if i < len(L)] + [i for i in range(len(L)) if i not in o and i not in drops.get(k, set())]
        by.setdefault(c, {})[oid] = [{"src": L[i]["src"], "title": f"{name} " + ("exterior" if i in o else "photo"),
                                      "source_page": L[i]["source_page"], "w": L[i]["w"], "h": L[i]["h"],
                                      "source": L[i]["source"], "outside": i in o, "certainty": 8,
                                      "checked_by_eye": "2026-12-17"} for i in idx]
    for c, m in by.items():
        f = DATA / c / "photos_wide.json"
        D = json.loads(f.read_text()) if f.exists() else {}
        bk = DATA / c / "cache/photos_wide.before_chrome.json"
        if f.exists() and not bk.exists():
            bk.write_text(f.read_text())
        n = 0
        for oid, v in m.items():
            have = {g["src"].split("?")[0] for g in D.get(oid, [])}
            new = [g for g in v if g["src"].split("?")[0] not in have]
            D[oid] = D.get(oid, []) + new; n += len(new)
        f.write_text(json.dumps(D, indent=1))
        print(c, len(m), "buildings", n, "photos")


if __name__ == "__main__":
    {"sheets": sheets, "apply": apply}[sys.argv[1]]()
