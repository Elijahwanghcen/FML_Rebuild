"""Wide photo pass, step 5: picks made by eye -> data/<campus>/photos_wide.json -> out/photos.json.
python3 photo_wide_apply.py picks <tag>     reads sheets/<tag>.picks: one line per building "n: outside,outside ; drop,drop" (n! = reject every image; "~6" at the end = certainty 6 instead of 9). Outside shots lead, in
                                            that order; images neither listed nor dropped follow; a building missing from the file is an error.
python3 photo_wide_apply.py apply           merges every photos_wide.json into out/photos.json, up to 10 a building, existing photos first. Safe to repeat; run it after
                                            anything that rewrites photos.json. Photos of off-limits-list sites never go there: they are saved to data/<campus>/local_photos/."""
import json, re, sys, hashlib
from common import DATA
from photo_wide_pick import W, fetch, norm
CAP = 999   # no cap: keep every true photo of the building (Elijah, 2026-12-16 later; was 10)
def picks(tag):
    idx = {x["n"]: x for x in json.load(open(W / f"sheets/{tag}.json"))}; P = json.load(open(W / "picked.json")); got = {}; cert = {}; today = "2026-12-16"
    for l in open(W / f"sheets/{tag}.picks"):
        m = re.match(r"\s*(\d+)(!?)\s*:?\s*([\d, ]*)(?:;([\d, ]*))?", l)
        if m: got[int(m[1])] = (bool(m[2]), [int(x) for x in re.findall(r"\d+", m[3] or "")], {int(x) for x in re.findall(r"\d+", m[4] or "")}); z = re.search(r"~(\d)", l); cert[int(m[1])] = int(z[1]) if z else 9
    miss = [n for n in idx if n not in got]; assert not miss, ("not decided", miss[:20])
    out, loc = {}, {}
    for n, x in idx.items():
        bad, o, d = got[n]
        if bad: continue
        c, oid = x["k"].split("/", 1); by = {g["src"]: g for g in P[x["k"]]["new"]}; L = len(x["srcs"])
        assert all(i < L for i in o) and all(i < L for i in d), (n, x["k"], L)
        order = o + [i for i in range(L) if i not in o and i not in d]
        for i in order:
            g = by[x["srcs"][i]]; t = g["title"]
            if re.fullmatch(re.escape(P[x["k"]]["name"]) + " photo", t): t = P[x["k"]]["name"] + (" exterior" if i in o else " interior")
            r = {"src": re.sub("^http:", "https:", g["src"]), "title": t, "source_page": g["page"], "w": g["w"], "h": g["h"], "source": g["source"], "outside": i in o, "certainty": g.get("certainty", cert[n]), "checked_by_eye": today}
            (loc if g["source"].startswith("off") else out).setdefault(c, {}).setdefault(oid, []).append(r)
    for c, m in out.items():
        f = DATA / c / "photos_wide.json"; D = json.load(open(f)) if f.exists() else {}
        for k, v in m.items(): have = {norm(g["src"]) for g in D.get(k, [])}; D[k] = D.get(k, []) + [g for g in v if norm(g["src"]) not in have]
        json.dump(D, open(f, "w"), indent=1, ensure_ascii=False)
    for c, m in loc.items():
        for k, v in m.items():
            fo = DATA / c / "local_photos" / k; fo.mkdir(parents=True, exist_ok=True); rec = []
            for g in v[:CAP]:
                code, b, _ = fetch(g["src"])
                if code != "200": continue
                ext = re.search(r"\.(jpe?g|png|webp|avif)(?:\?|$)", g["src"], re.I); fn = f"{c}__{k}__{len(rec) + 1:02d}.{(ext[1] if ext else 'jpg').lower()}"; (fo / fn).write_bytes(b); rec.append({"file": fn, "campus": c, "building": k, **g})
            json.dump({"label": f"{c} / {P[c + '/' + k]['name']}", "address": P[c + "/" + k]["address"], "note": "Downloaded from a site on our off-limits list (Elijah's OK, 2026-12-16). Local only: not committed, not published.", "photos": rec}, open(fo / "labels.json", "w"), indent=1, ensure_ascii=False)
    print(tag, "buildings", sum(len(m) for m in out.values()), "photos", sum(len(v) for m in out.values() for v in m.values()), "| local-only buildings", sum(len(m) for m in loc.values()))
def apply():
    tot = 0
    for f in sorted(DATA.glob("*/photos_wide.json")):
        c = f.parent.name; D = json.load(open(f)); p = DATA / c / "out/photos.json"; out = json.load(open(p)); ids = {b["objectID"] for b in json.load(open(DATA / c / "out/buildings.json"))}; n = 0
        for k, v in D.items():
            if k not in ids: print("not in buildings:", c, k); continue
            if not v: continue   # every pick dropped by eye (2026-12-17: an empty list crashed the cover line)
            e = out.setdefault(k, {"candidates": 0, "cover": None, "gallery": []}); g = e["gallery"] = [x for x in e["gallery"] or [] if not x.get("wide")]; have = {norm(x["src"]) for x in g}; o0 = any(re.search("exterior|building|outside|aerial|entrance|sign", x.get("title") or "", re.I) for x in g)
            add = [{**{a: x[a] for a in ("src", "title", "source_page", "w", "h", "certainty", "source")}, **({"listing_site": True} if x.get("listing_site") else {}), "wide": True} for x in v if norm(x["src"]) not in have][:CAP - len(g)]; g += add; n += len(add)
            if g and (not e.get("cover") or (not o0 and v[0]["outside"])): e["cover"] = v[0]["src"] if v[0]["outside"] else (e.get("cover") or g[0]["src"])
            e["candidates"] = max(e.get("candidates") or 0, len(g)); e["checked_by_eye"] = "2026-12-16"; e.pop("check_by_eye", None)
            if len(g) >= 3:
                for q in ("fewer_than_3", "reason", "photo_reason", "photo_reason_detail"): e.pop(q, None)
        json.dump(out, open(p, "w"), indent=1, ensure_ascii=False); L = [len((out.get(i) or {}).get("gallery") or []) for i in ids]; tot += n
        print(c, "added", n, "| buildings", len(L), "under 5:", sum(x < 5 for x in L), "zero:", sum(x == 0 for x in L))
    print("added", tot)
if __name__ == "__main__": picks(sys.argv[2]) if sys.argv[1] == "picks" else apply()
