"""Last step of run_roster.sh. A building with neither a rent nor a layout in the latest refresh gets publish_hold with the reason; nothing else is lifted here."""
import json, glob, sys
from pathlib import Path
from urllib.parse import urlparse
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); from enrich_site import slugify
U = json.loads(Path(sorted(glob.glob(str(D / "out/units_2026-*.json")))[-1]).read_text()); BL = json.loads((D / "blocked_hosts.json").read_text())
cfg = {p["objectID"]: p for p in json.loads((D / "listing_config.json").read_text())["properties"]}
have = {u["property_objectID"] for u in U if u.get("price_min") is not None or not (u.get("name") or "(").startswith("(")}
f = D / "roster_enrich.json"; R = json.loads(f.read_text()); n = 0; warn = []
for b in R:
    s = slugify(b["canonical_name"]); h = urlparse(b.get("website") or "").netloc
    if s in have:
        if (b.get("publish_hold") or "").startswith("not_searched"): b.pop("publish_hold"); continue   # a manager feed was found since
        if b.get("publish_hold"): warn.append((b["canonical_name"], b["publish_hold"][:110]))
        continue
    if (b.get("publish_hold") or "").startswith("not_searched"):
        if s not in cfg: continue
        b.pop("publish_hold")   # a manager feed is known now: say so instead
    if b.get("publish_hold"): continue
    b["publish_hold"] = ("own site shows automated visits a check, so it was not read; no rent or layout" if h in BL else "manager's live listing feed read 2026-12-16 has no unit here; no rent or layout published. Lift when a refresh finds one" if s in cfg
                         else "own or manager page read 2026-12-16 prints no rent and no layout" if b.get("website") else "manager known from the city registry, no listing page found"); n += 1
f.write_text(json.dumps(R, indent=1)); print("auto hold +", n, "| held", sum(bool(b.get("publish_hold")) for b in R), "of", len(R)); print("held but has rent or layout:", *warn, sep="\n  ")
