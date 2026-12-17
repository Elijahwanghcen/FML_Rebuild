"""Seattle RRIO (rental registration, public domain, data.seattle.gov j2xh-c7vt) joined with the King County assessor apartment file.
No contact person names are read or stored."""
import json, math, re
from pathlib import Path
D = Path(__file__).resolve().parent
def hav(a, b, c, d):
    k = math.cos(math.radians((a + c) / 2)); return math.hypot((a - c) * 110574, (b - d) * 111320 * k)
HOODS = {  # centre, radius
 "University District": (47.6622, -122.3135, 1150), "Roosevelt": (47.6765, -122.3165, 750), "Ravenna": (47.6755, -122.3010, 900),
 "U Village": (47.6630, -122.2985, 750), "Wallingford": (47.6605, -122.3340, 1050), "Eastlake": (47.6420, -122.3262, 900),
 "Montlake": (47.6405, -122.3020, 750), "Northgate": (47.7060, -122.3265, 1000), "Capitol Hill": (47.6205, -122.3205, 1000)}
def hood(lat, lng):
    best = None
    for n, (a, b, r) in HOODS.items():
        d = hav(lat, lng, a, b) / r
        if d <= 1 and (best is None or d < best[0]): best = (d, n)
    return best[1] if best else None
def rrio():
    for x in json.load(open(D / "cache" / "rrio_raw.json")):
        if not x.get("latitude"): continue
        yield dict(id=x["permitnum"], units=int(float(x.get("rentalhousingunits") or 0)), name=(x.get("propertyname") or "").strip(),
                   address=re.sub(r"\s+", " ", x.get("originaladdress1") or "").strip(), zip=(x.get("originalzip") or "")[:5], lat=float(x["latitude"]), lng=float(x["longitude"]))
