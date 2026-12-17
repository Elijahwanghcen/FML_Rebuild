"""python reddit_aliases.py <campus>   (offline, free; run after every roster rebuild)

Turns the spellings students use on Reddit (reddit_mentions.json) into building aliases for search and autocorrect.
  data/<campus>/reddit_aliases.json         objectID -> aliases. also added to out/buildings.json here, and again by
                                            every later build_json.py run because this file exists.
  data/<campus>/reddit_aliases_review.json  near matches a person or agent must settle (never applied).
Applied only when one building alone fits: the same name apart from words like "apartments" / "the" / the city, or a small
typo of it with the same numbers. A wrong alias sends a student to the wrong building, so everything else goes to review.
Confirmed nicknames ("the rise" -> Rise on Chauncey) belong in the resolutions' `aliases_add`; this step then adds their
other spellings too. Keys follow Rate My Rent's normalizeName(): an alias two buildings claim belongs to neither."""
import json, re, sys, unicodedata
from common import campus, norm_name

MAX_ALIASES = 60            # Rate My Rent's limit per building


def site_key(s):
    """Port of normalizeName() in Rate My Rent's worker/normalize.ts."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.category(c).startswith("M")).lower()
    s = re.sub(r"['‘’`´.]", "", s.replace("&", " and "))
    return re.sub(r"[\W_]+", " ", s).strip()


def digits(s):
    return re.findall(r"\d+", s)


UNIT = re.compile(r"\b(apt|unit|#)\s*[a-z0-9]{1,4}$", re.I)


def compass(k):
    return {t[0] for t in k.split() if t in {"n", "s", "e", "w", "north", "south", "east", "west"}}


def match(v, names, cw):
    """-> (objectIDs, how). names: [(objectID, name)]"""
    from rapidfuzz import fuzz
    from rapidfuzz.distance import Levenshtein
    sk, nk = site_key(v), norm_name(v, cw)
    same = {o for o, n in names if site_key(n) == sk}
    if same:
        return same, "same"
    if nk:
        loose = {o for o, n in names if norm_name(n, cw) == nk}
        if loose:
            return loose, "word"
    c = nk.replace(" ", "")
    if len(c) < 5:
        return set(), "short"
    near, typo = {}, {}
    for o, n in names:
        k = norm_name(n, cw)
        if not k or digits(k) != digits(nk):
            continue
        kc = k.replace(" ", "")
        near[o] = max(near.get(o, 0), fuzz.ratio(c, kc))
        # a typo changes a letter or two; a missing word or a missing east / west can mean another place
        if Levenshtein.distance(c, kc) <= (1 if len(c) < 8 else 2) and compass(k) == compass(nk):
            typo[o] = near[o]
    top = max(near.values(), default=0)
    close = {o for o, s in near.items() if s >= 85 and s > top - 8}
    return (close, "typo") if close and close == set(typo) & close and not UNIT.search(v) else (close, "close")


def build(buildings, mentions, cw, skip=None):
    names = [(b["objectID"], n) for b in buildings for n in [b["canonical_name"]] + (b.get("aliases") or [])]
    title = {b["objectID"]: b["canonical_name"] for b in buildings}
    add, review = {}, []
    for m in mentions:
        for v in m["variants"]:
            v = " ".join(v.split())
            if not site_key(v) or len(v) > 80:
                continue
            who, how = match(v, names, cw)
            if how == "same":
                continue
            if len(who) == 1 and site_key(v) in {site_key(a) for a in (skip or {}).get(next(iter(who)), [])}:
                continue     # read by eye and refused
            if len(who) == 1 and how in ("word", "typo"):
                add.setdefault(next(iter(who)), {}).setdefault(site_key(v), (v, how, m["threads"]))
            elif who or m["threads"] >= 2:
                review.append({"spelling": v, "grouped_with": m["name"], "threads": m["threads"], "fits": sorted(title[o] for o in who),
                               "why": "fits more than one building" if len(who) > 1 else "close, not certain" if who else "no building matches"})
    claims = {}
    for o, ks in add.items():
        for k in ks:
            claims.setdefault(k, set()).add(o)
    out = {}
    for o, ks in add.items():
        have = len(next(b for b in buildings if b["objectID"] == o).get("aliases") or [])
        keep = sorted((v for k, v in ks.items() if len(claims[k]) == 1), key=lambda t: (t[1] != "word", -t[2], t[0]))
        if keep[:max(0, MAX_ALIASES - have)]:
            out[o] = [{"alias": a, "how": h} for a, h, _ in keep[:max(0, MAX_ALIASES - have)]]
    return out, review


def merge(aliases, extra):
    """Existing aliases first, then the Reddit ones that are new to the site's matcher."""
    seen, res = {site_key(a) for a in aliases}, list(aliases)
    for x in extra:
        if site_key(x["alias"]) not in seen:
            seen.add(site_key(x["alias"])); res.append(x["alias"])
    return res[:max(len(aliases), MAX_ALIASES)]


def main(slug, fresh=False):
    """fresh: build_json.py has just rewritten out/buildings.json, so it holds confirmed aliases only."""
    cfg = campus(slug); d = cfg["dir"]; cw = set(cfg.get("city_words", []))
    old = d / "reddit_aliases.json"
    prev = {} if fresh else {o: {x["alias"] for x in v} for o, v in (json.loads(old.read_text()) if old.exists() else {}).items()}
    B = json.loads((d / "out" / "buildings.json").read_text())
    for b in B:     # start from the confirmed aliases, not from this step's last result
        b["aliases"] = [a for a in b.get("aliases") or [] if a not in prev.get(b["objectID"], set())]
    sk = d / "reddit_aliases_skip.json"      # optional: objectID -> spellings a person refused
    skip = json.loads(sk.read_text()) if sk.exists() else {}
    out, review = build(B, json.loads((d / "reddit_mentions.json").read_text()), cw, skip)
    for b in B:
        b["aliases"] = merge(b["aliases"], out.get(b["objectID"], []))
    (d / "out" / "buildings.json").write_text(json.dumps(B, indent=1))
    old.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    (d / "reddit_aliases_review.json").write_text(json.dumps(review, indent=1, ensure_ascii=False))
    n = [x["how"] for v in out.values() for x in v]
    print(f"{slug}: {len(n)} spellings on {len(out)} buildings (same name {n.count('word')}, typo {n.count('typo')}); to review {len(review)}")


if __name__ == "__main__":
    main(sys.argv[1])
