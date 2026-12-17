"""Free second pass over the saved Reddit posts: python3 reddit_text_scan.py <slug> [...]
The batched LLM read (discover_reddit.py --batch) finds about half of the threads that name a building (2026-12-15: StuyTown 7 of 46,
Copper Beech 9 of 14), so a building named once can be missed. This reads every post and comment in full, with no LLM and no network:
 known   - names from every candidate list and the roster, counted in raw text (real thread counts)
 phrases - capitalised names next to housing words that match no known name (leads: check each, many are noise)
Output: data/<slug>/reddit_text_scan.json. A lead is never proof that a building exists or should be kept."""
import json, re, sys
from collections import defaultdict
from common import campus, norm_name, name_sim

KIND = r"(?:Apartments?|Apts?\.?|Lofts?|Towers?|Commons|Village|Flats|Suites|Residences?|Townhom(?:es?)|Townhouses?|Manor|Terrace|Court|Place|Co-?op|Condos?|Condominiums?|Estates|Crossings?|Landings?|Gardens?|Heights|Plaza|Square)"
CAP = r"(?:[A-Z][\w'’&]*|\d{2,5})"
P1 = re.compile(rf"\b((?:The |the )?{CAP}(?: (?:at|on|of|the|and|&) {CAP}| {CAP}){{0,3}} {KIND})\b")
P2 = re.compile(rf"\b(?:live[ds]?|living|lease|leasing|sublet|sublease|rent(?:ed|ing)?|toured?|apartment|room|studio) (?:at|in|from) ((?:The |the )?[A-Z][\w'’&]+(?: {CAP}){{0,3}})")
STOP = set("""I I'm I've The This That If My It We You They There A An And But Or So For In On At To Is Are Was Does Do Any What Where How Hi Hey Hello Reddit Facebook Zillow Craigslist
Google Fall Spring Summer Winter January February March April May June July August September October November December Monday Friday Saturday Sunday US USA NYC University College Campus
Downtown North South East West""".split())


def text(p):
    return "\n".join([p.get("title") or "", p.get("body") or ""] + [c if isinstance(c, str) else (c.get("body") or c.get("text") or "") for c in p.get("comments") or []])


def scan(slug):
    cfg = campus(slug)
    d, cw = cfg["dir"], set(cfg.get("city_words", []))
    posts = [(p, text(p)) for p in json.load(open(d / "cache" / "reddit_corpus.json"))]
    names = {}                                  # lower-case name -> (spelling, file it came from)
    for f in [d / "out" / "buildings.json", d / "roster_final.json", d / "roster_merged.json", d / "reddit_mentions.json"] + sorted(d.glob("cand_*.json")):
        if not f.exists():
            continue
        j = json.load(open(f))
        for x in (j if isinstance(j, list) else j.get("buildings") or []):
            if not isinstance(x, dict):
                continue
            al = [a if isinstance(a, str) else (a.get("name") or "") for a in (x.get("aliases") or [])] + list(x.get("variants") or {})
            for n in [x.get("canonical_name") or x.get("name") or ""] + al:
                n = re.sub(r"\s+", " ", n).strip()
                bare = re.sub(r"(?i)\s+(apartments?|apts?\.?|student (housing|living)|condominiums?|condos?)$", "", n)
                for v in {n, bare}:
                    if len(v) >= 5 and (" " in v or f.name == "reddit_mentions.json") and not re.fullmatch(r"[\d\s-]+", v):
                        names.setdefault(v.lower(), (v, f.name))
    low = [t.lower() for _, t in posts]
    known = []
    for k, (v, src) in names.items():
        ids = [i for i, t in enumerate(low) if k in t]
        ids = [i for i in ids if re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", low[i])]
        if ids:
            known.append({"name": v, "threads": len(ids), "from": src, "url": posts[ids[0]][0].get("url")})
    kn = {norm_name(v, cw) for v, _ in names.values()} - {""}
    ph = defaultdict(lambda: [set(), None, None])
    for p, t in posts:
        for m in list(P1.finditer(t)) + list(P2.finditer(t)):
            s = re.sub(r"\s+", " ", m.group(1)).strip(" .,'’")
            while s and s.split()[0] in STOP - {"The", "North", "South", "East", "West"}:
                s = " ".join(s.split()[1:])
            if len(s) < 4 or s in STOP or not re.search(r"[A-Za-z]{3}", s):
                continue
            g = ph[s.lower().removeprefix("the ")]
            g[0].add(p["id"]); g[1] = g[1] or s
            g[2] = g[2] or {"url": p.get("url"), "text": re.sub(r"\s+", " ", t[max(0, m.start() - 60):m.end() + 60])}
    new = []
    for k, (ids, s, ex) in ph.items():
        n = norm_name(s, cw)
        if len(n) < 3 or any(name_sim(n, x) >= 88 for x in kn):
            continue
        new.append({"name": s, "threads": len(ids), **ex})
    out = {"known": sorted(known, key=lambda x: -x["threads"]), "phrases": sorted(new, key=lambda x: -x["threads"])}
    (d / "reddit_text_scan.json").write_text(json.dumps(out, indent=1))
    print(f"{slug}: {len(posts)} posts | known names found {len(known)} | new phrases {len(new)} ({sum(x['threads'] >= 2 for x in new)} in 2+ threads)")
    print("   ", [(x["name"], x["threads"]) for x in out["phrases"][:22]])


if __name__ == "__main__":
    for s in sys.argv[1:]:
        scan(s)
