"""For kept buildings with no site: try domains made from the building's own name; accept only when the page shows the street number and street."""
import json, re, time, urllib.request, concurrent.futures as cf
from pathlib import Path
D = Path(__file__).resolve().parent; import sys; sys.path.insert(0, str(D.parents[1] / "aggregator"))
from decisions import REJECT
C = D / "cache/guess.json"; done = json.loads(C.read_text()) if C.exists() else {}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"}), timeout=12) as r: return r.geturl(), r.read(900000).decode("utf8", "replace")
    except Exception as e: return None, type(e).__name__
def one(r):
    k = r["street_key"]; n = re.sub(r"\(.*?\)|\bapartments?\b|\bthe\b|\bapts?\b", " ", r["canonical_name"], flags=re.I); w = re.sub(r"[^a-z0-9]", "", n.lower())
    if len(w) < 3 or re.match(r"^\d+(st|nd|rd|th|ne|\d)", w): return k, None
    num, st = re.match(r"(\d+)\s+(.*?),", r["address"]).groups(); st1 = re.search(r"\d+|[A-Za-z]{4,}", st)[0]; tried = []
    for d in dict.fromkeys([w + "apartments.com", w + "apts.com", w + "seattle.com", w + ".com", "liveat" + w + ".com", "live" + w + ".com", w + "udistrict.com", "the" + w + ".com", w + "uw.com", w + "roosevelt.com", w + "northgate.com"]):
        u, t = get("https://" + d + "/"); tried.append((d, t[:40] if not u else "ok"))
        if u and re.search(rf"\b{num}\b.{{0,12}}{re.escape(st1)}", re.sub(r"<[^>]+>|&nbsp;", " ", t), re.I | re.S): return k, {"site": u, "domain": d, "tried": tried}
    return k, {"site": None, "tried": tried}
todo = [r for r in json.load(open(D / "roster_merged.json")) if r["street_key"] not in REJECT and not r["website"] and r["street_key"] not in done]
with cf.ThreadPoolExecutor(6) as ex:
    for k, v in ex.map(one, todo): done[k] = v
C.write_text(json.dumps(done, indent=1)); N = {r["street_key"]: r["canonical_name"] for r in todo}
for k, v in done.items():
    if v and v["site"]: print(k, "|", N.get(k), "|", v["site"])
print(len(todo), "tried")
