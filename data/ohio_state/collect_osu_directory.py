"""OSU Off-Campus and Commuter Student Engagement housing search (offcampus.osu.edu/myoffcampus) -> lead list.
LEAD LIST ONLY (PLAYBOOK Part 1 Source 4): names, addresses, coordinates, owner. Never rent, photos, amenities or website.
Plain HTTP works (no bot wall, 2026-12-14). The map view of page 1 carries every marker (lat/lng, type, property id);
each in-network owner's detail page lists its property ids. Output: cache/ocp_rows.txt (discover_ocp.py format) and
cache/osu_dir_rows.json (with owner)."""
import html, json, re, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
from common import UA

D = Path(__file__).resolve().parent / "cache" / "osu_dir"
BASE = "https://offcampus.osu.edu/myoffcampus/search-housing.aspx"


def get(url, name):
    p = D / name
    if p.exists():
        return p.read_text()
    h = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")
    p.write_text(h)
    time.sleep(1.5)
    return h


def main():
    D.mkdir(parents=True, exist_ok=True)
    m = get(BASE + "?page=1&pricefrom=0&campus=1&sort=1&alllandlords=0&view=map", "map.html")
    rows = {}
    for la, props in re.findall(r'<div class="marker-location"(.*?)>\s*((?:<div class="marker-property".*?</div>\s*)+)</div>', m, flags=re.S):
        g = dict(re.findall(r'data-([a-z]+)="([^"]*)"', la))
        for p in re.findall(r'<div class="marker-property"(.*?)></div>', props):
            q = dict(re.findall(r'data-([a-z]+)="([^"]*)"', p))
            pid = re.search(r"property=(\d+)", q.get("navigateurl", "")).group(1)
            rows[pid] = dict(id=pid, address=re.sub(r"\s+", " ", html.unescape(q["address"])).strip(),
                             csz=html.unescape(g.get("citystatezip", "")), lat=float(g["latitude"]), lng=float(g["longitude"]),
                             type=(q.get("type") or "").strip(), sector=q.get("locationsectorname"), owner=None)
    s = get(BASE, "search.html")
    owners = re.findall(r"<option value=\"(\d+)\">([^<]+)</option>", re.search(r"<select[^>]*DdlLandlord[^>]*>(.*?)</select>", s, re.S).group(1))
    for oid, oname in owners:
        h = get(BASE + f"?landlorddetail={oid}", f"landlord_{oid}.html")
        for pid in set(re.findall(r"property=(\d+)", h)):
            if pid in rows:
                rows[pid]["owner"] = html.unescape(oname).strip()
    out = list(rows.values())
    (D.parent / "osu_dir_rows.json").write_text(json.dumps(out, indent=1))
    with open(D.parent / "ocp_rows.txt", "w") as f:
        seen = set()
        for r in out:
            if r["type"] in ("House", "Half Double", "Rooming House"):
                continue
            street = re.sub(r"\s*(\(Sublet\)|,?\s*(Unit|Apt|#|Suite)\b.*)$", "", r["address"], flags=re.I).strip()
            if street.lower() in seen:
                continue
            seen.add(street.lower())
            city = (r["csz"].split(",")[0] or "Columbus").strip()
            f.write(f"{street}|{street}|{city}|{r['lat']}|{r['lng']}|0|{r['id']}\n")
    print(len(out), "rows;", sum(1 for r in out if r["owner"]), "with owner;", len(seen), "distinct buildings")


if __name__ == "__main__":
    main()
