"""Wide photo pass, step 1: which buildings are short of photos, and which pages may be read.  python3 photo_wide_targets.py [min=5]
Writes data/_orchestration/photo_wide/targets.json. Held buildings are skipped. A host is skipped when it is in any campus's off_limits_sites.json, is a listing
site, or its robots.txt disallows the page for us (User-agent * or ClaudeBot)."""
import json, glob, re, sys, urllib.robotparser as rp, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from common import is_ils, UA, DATA
CAMP = "florida uiuc minnesota purdue fiu washington nyu penn_state michigan_state".split()
MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 5
OK = {"allowed_last_resort"}
off = set()
for f in glob.glob(str(DATA / "*/off_limits_sites.json")):
    d = json.load(open(f)); d = d if isinstance(d, list) else d.get("sites") or []
    for x in d:
        if x.get("status") == "reopened":      # re-tested 2026-12-17 with the UT ladder and owner OK
            continue
        for h in re.split(r"[,\s]+", x.get("host") or x.get("site") or ""):
            if "." in h: off.add(re.sub(r"^www\.", "", h.lower().split("/")[0]))
okf = json.load(open(DATA / "_orchestration/manager_ok_2026-12-16.json"))
host = lambda u: re.sub(r"^www\.", "", urlsplit(u).netloc.lower())
T = []
for c in CAMP:
    P = json.load(open(DATA / c / "out/photos.json")); us = sorted(glob.glob(str(DATA / c / "out/units_20??-??-??.json")))[-1]
    af = collections.defaultdict(set)
    for r in json.load(open(us)):
        m = re.search(r"https?://([a-z0-9-]+)\.appfolio\.com", r.get("source_url") or "")
        if m: af[r["property_objectID"]].add(m[1])
    cfg = {p["objectID"]: p for p in json.load(open(DATA / c / "listing_config.json"))["properties"]}
    for b in json.load(open(DATA / c / "out/buildings.json")):
        if b.get("publish_hold"): continue
        g = (P.get(b["objectID"]) or {}).get("gallery") or []
        if len({x["src"] for x in g}) >= MIN: continue
        rd = DATA / c / "raw" / b["objectID"] / "meta.json"
        pages = (json.load(open(rd)).get("pages") or {}) if rd.exists() else {}
        T.append(dict(campus=c, id=b["objectID"], name=b["canonical_name"], aliases=b.get("aliases") or [], address=b["address"], url=b.get("website_url"), type=b.get("entity_type"),
                      have=[x["src"] for x in g], appfolio=sorted(af[b["objectID"]]), pages=pages, seo=((cfg.get(b["objectID"]) or {}).get("params") or {}).get("seo_url")))
def robots(h):
    r = subprocess.run(["curl", "-sL", "-m", "15", "-A", UA, "-w", "\n%{http_code}", f"https://{h}/robots.txt"], capture_output=True, text=True, errors="replace").stdout
    body, _, code = r.rpartition("\n"); p = rp.RobotFileParser()
    if code != "200" or "<html" in body[:500].lower(): body = ""
    p.parse(body.splitlines()); return h, (code, p)
hosts = {urlsplit(t["url"]).netloc for t in T if t["url"]}
with ThreadPoolExecutor(12) as ex: R = dict(ex.map(robots, hosts))
for t in T:
    u = t["url"]; t["skip"] = None
    if not u: t["skip"] = "no website"
    elif is_ils(u): t["skip"] = "listing site"
    elif host(u) in off: t["skip"] = "off limits list"
    else:
        code, p = R[urlsplit(u).netloc]
        if code in ("401", "403", "429"): t["skip"] = "robots.txt refused " + code
        elif not (p.can_fetch("*", u) and p.can_fetch("ClaudeBot", u)): t["skip"] = "robots.txt disallows"
json.dump(T, open(DATA / "_orchestration/photo_wide/targets.json", "w"), indent=1)
print(len(T), "short buildings;", collections.Counter(t["skip"] for t in T), "| hosts", len(hosts), "| with appfolio", sum(bool(t["appfolio"]) for t in T))
for k, v in collections.Counter((t["skip"], host(t["url"])) for t in T if t["skip"] and t["url"]).most_common(40): print(v, k)
