"""One list of every site that refused us, per host, for Elijah to look into or ask permission from (2026-12-17).

Collects, without fetching anything:
  - data/<campus>/off_limits_sites.json (terms / robots / refusals recorded during collection)
  - raw/<id>/meta.json with status blocked_or_empty (the building's own site refused the crawler)
  - data/<campus>/amenity_reread_log.json blocked_or_empty
  - data/_orchestration/photo_wide/sv5/chrome_last_resort.json (photo pass)
  - data/_orchestration/condo_mgmt/chrome_*.json (condo manager records behind a browser step)
  - data/_orchestration/gap2/blocked_*.json (gap-pass agents)
  - MANUAL below (refusals seen by hand)

Writes data/_orchestration/blocked_sites.json and blocked_sites.md, sorted by how many buildings a host would unlock.

  python3 blocked_sites.py
"""
import json, re
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
O = DATA / "_orchestration"
MANUAL = [  # host, what, would_give, buildings (campus/objectID or a count note), note
    ("search.sunbiz.org", "Cloudflare bot check (403)", "manager", "fiu condos", "Florida corporation annual reports name the association's management company"),
    ("www.miamidade.gov", "403 to scripts", "manager", "fiu condos", "County association / code-enforcement records carry 'c/o <management company>'"),
    ("florida-condo-associations.com", "robots.txt ban", "manager, amenities", "fiu condos", "Condo association directory"),
    ("premiermiamilife.com", "robots.txt ban", "amenities", "fiu condos", ""),
    ("floridacommunitynetwork.net", "403", "amenities, manager", "fiu condos", ""),
    ("floridaluxrealestate.com", "429 + Vercel security checkpoint on /property/ pages", "rent", "fiu condos (122 matched listing URLs saved)", "Its sitemap loads; cache/flr/matched.json"),
    ("hoa.texas.gov", "management-certificate PDFs need a browser click", "manager", "texas_am / ut_austin condos", "Texas HOA management certificates"),
    ("ecorp.azcc.gov", "browser-only search", "manager", "arizona_state condos", "Arizona Corporation Commission records"),
]


def host(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].split("?")[0].lower()


def main():
    H = defaultdict(lambda: {"what": set(), "would_give": set(), "buildings": set(), "notes": set(), "sources": set()})

    def add(h, what, give, bld, note, src):
        if not h:
            return
        e = H[h]
        e["what"].add(what)
        e["would_give"].update(x.strip() for x in give.split(",") if x.strip())
        if bld:
            e["buildings"].add(bld)
        if note:
            e["notes"].add(note[:200])
        e["sources"].add(src)

    for f in sorted(DATA.glob("*/off_limits_sites.json")):
        c = f.parent.name
        J = json.loads(f.read_text())
        for s in (J if isinstance(J, list) else J.get("sites", [])):
            if not isinstance(s, dict):
                continue
            bl = s.get("buildings") or s.get("our_unpriced_communities_it_would_cover") or []
            bl = bl if isinstance(bl, list) else []
            add(host(s.get("host")), s.get("status") or "off_limits", "rent, photos, amenities", None, s.get("reason") or s.get("why") or "", f"{c}/off_limits_sites.json")
            for b in bl:
                H[host(s.get("host"))]["buildings"].add(f"{c}/{b}" if isinstance(b, str) else f"{c}/?")
    for mp in DATA.glob("*/raw/*/meta.json"):
        try:
            m = json.loads(mp.read_text())
        except Exception:
            continue
        if m.get("status") == "blocked_or_empty":
            c, oid = mp.parts[-4], mp.parts[-2]
            add(host(m.get("seed") or m.get("website") or ""), "own site refused the crawler (403 / bot check / empty render)",
                "rent, photos, amenities", f"{c}/{oid}", "", "raw meta")
    for f in DATA.glob("*/amenity_reread_log.json"):
        c = f.parent.name
        B = {b["objectID"]: b for b in json.loads((f.parent / "out/buildings.json").read_text())}
        for x in json.loads(f.read_text()):
            if x["status"] == "blocked_or_empty":
                add(host(x.get("url") or B.get(x["objectID"], {}).get("website_url")), "own site refused (403 / bot check / empty)",
                    "amenities, photos", f"{c}/{x['objectID']}", "", "amenity_reread")
    p = O / "photo_wide/sv5/chrome_last_resort.json"
    if p.exists():
        for x in json.loads(p.read_text()):
            why = " ".join(x.get("tried") or []) + " " + str(x.get("why") or "")
            what = next((w for w in ("robots", "403", "500", "502", "redirect", "unreachable", "timeout") if w in why.lower()), "blocked")
            add(host(x.get("blocked_by") or ""), what, "photos", f"{x['campus']}/{x['objectID']}", "", "photo pass")
    for p in O.glob("condo_mgmt/chrome_*.json"):
        for k, note in json.loads(p.read_text()).items():
            hs = re.findall(r"([a-z0-9.-]+\.(?:gov|org|com|net|us))", note.lower())
            h = hs[0] if hs else ("www.miamidade.gov" if "county" in note.lower() and k.startswith("fiu") else "registry (see note)")
            add(h, "needs a browser", "manager", k if "/" in k else None, note, "condo agents")
    for p in O.glob("gap2/blocked_*.json"):
        try:
            L = json.loads(p.read_text())
        except Exception:
            continue
        for x in L if isinstance(L, list) else []:
            h = host(x.get("host") or x.get("url_example"))
            for b in x.get("buildings") or [None]:
                add(h, x.get("what") or "blocked", x.get("would_give") or "", b, x.get("url_example") or "", p.stem)
    for h, what, give, b, note in MANUAL:
        add(h, what, give, None, f"{b}: {note}" if note else b, "manual")

    rows = sorted(({"host": h, "what": sorted(e["what"]), "would_give": sorted(e["would_give"]), "n_buildings": len(e["buildings"]),
                    "buildings": sorted(e["buildings"]), "notes": sorted(e["notes"]), "found_by": sorted(e["sources"])}
                   for h, e in H.items()), key=lambda r: (-r["n_buildings"], r["host"]))
    (O / "blocked_sites.json").write_text(json.dumps(rows, indent=1))
    md = ["# Sites that block scripts (for permission requests)", "",
          f"{len(rows)} hosts. Generated by `aggregator/blocked_sites.py`; nothing was fetched to make this list.", "",
          "| Host | Blocks with | Would give | Buildings | Note |", "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['host']} | {'; '.join(r['what'])[:60]} | {', '.join(r['would_give'])} | {r['n_buildings'] or ''} | "
                  f"{(r['notes'][0] if r['notes'] else '')[:110].replace('|', '/')} |")
    (O / "blocked_sites.md").write_text("\n".join(md) + "\n")
    print(len(rows), "hosts ->", O / "blocked_sites.md")


if __name__ == "__main__":
    main()
