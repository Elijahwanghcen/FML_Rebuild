"""Rents we already have on disk but did not read: python3 missed_rent_scan.py <slug> [...]
For every building without a rent, look in its saved pages (data/<slug>/raw/<id>/*.html) for a dollar amount next to bedroom / rent words.
No network. Output: data/<slug>/missed_rent_scan.json, leads to check by eye (banners, fees, sister buildings and old pages are common)."""
import glob, html, json, re, sys
from common import campus
PR = re.compile(r"\$\s?(\d{1,2},\d{3}|\d{3,4})(?!\d)(?:\.\d\d)?")
GOOD = re.compile(r"bed|\bbr\b|\bbd\b|studio|/ ?mo|per month|monthly|rent|starting at|from", re.I)
BAD = re.compile(r"deposit|pet|parking|garage|fee\b|fees|application|gift|off\b|special|waive|credit|storage|insurance|million|sale price|save|bonus|raffle|win\b|income|sq ?ft lot", re.I)


def words(h):
    h = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", h, flags=re.S | re.I)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)))


for slug in sys.argv[1:]:
    d = campus(slug)["dir"]
    b = json.load(open(d / "out" / "buildings.json")); b = b if isinstance(b, list) else b["buildings"]
    u = json.load(open(sorted(glob.glob(str(d / "out" / "units_20*.json")))[-1])); u = u if isinstance(u, list) else u.get("units") or u.get("rows")
    priced = {r["property_objectID"] for r in u if r.get("price_min")}
    out, pages = [], 0
    for x in b:
        if x["objectID"] in priced:
            continue
        hits = {}
        for f in glob.glob(str(d / "raw" / x["objectID"] / "*.html")):
            pages += 1
            t = words(open(f, errors="replace").read())
            for m in PR.finditer(t):
                v = int(m.group(1).replace(",", "")); near = t[max(0, m.start() - 70):m.end() + 50]
                if 350 <= v <= 12000 and GOOD.search(near) and not BAD.search(near):
                    hits.setdefault(v, {"page": f.split("/")[-1], "text": near})
        if hits:
            out.append({"objectID": x["objectID"], "name": x["canonical_name"], "address": x.get("address"), "website": x.get("website_url"), "hold": x.get("publish_hold"),
                        "prices": sorted(hits), "samples": list(hits.values())[:4]})
    (d / "missed_rent_scan.json").write_text(json.dumps(out, indent=1))
    print(f"{slug}: {sum(x['objectID'] not in priced for x in b)} without rent, {pages} saved pages, {len(out)} buildings with a possible rent")
    for o in out[:12]:
        print("   ", o["name"][:38], o["prices"][:5], "|", o["samples"][0]["text"][:120])
