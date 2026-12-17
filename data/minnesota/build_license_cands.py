"""Minneapolis 'Active Rental Licenses' open data (city ArcGIS, plain HTTP) -> cand_manual.json: every licensed building with
5+ units in the student neighbourhoods. Gives address, unit count, pin and the manager's e-mail domain. Owner names are
never stored (cache keeps company names only). Subsidised / public-housing managers go to license_excluded.json."""
import json, re
from pathlib import Path
D = Path(__file__).resolve().parent
L = json.load(open(D / "cache" / "mpls_rental_licenses.json"))
MINU = {"Marcy Holmes": 5, "Como": 5, "Prospect Park - East River Road": 5, "Cedar Riverside": 5, "University of Minnesota": 5,
        "Mid - City Industrial": 5, "Seward": 15, "Nicollet Island - East Bank": 20}
SUB = {"mplspha.org": "Minneapolis Public Housing Authority", "ppl-inc.org": "Project for Pride in Living (income-restricted)",
       "aeon.org": "Aeon (income-restricted)", "trellismn.org": "Trellis (income-restricted)", "tcbinc.org": "The Community Builders (Section 8)",
       "mutualmgmtcompany.com": "West Bank CDC (income-restricted)"}
def title(a):
    a = re.sub(r"\s*#.*$", "", a)
    t = " ".join(w if re.match(r"^(SE|NE|S|N|E|W)$", w) else (w.lower() if re.match(r"^\d+(ST|ND|RD|TH)$", w) else w.title()) for w in a.split())
    return t
out, ex, agg = [], [], {}
for x in L:
    if x["nb"] not in MINU: continue
    k = title(x["address"])
    g = agg.setdefault(k, dict(x, address=k, units=0)); g["units"] += x["units"]
for k, x in sorted(agg.items()):
    if x["units"] < MINU[x["nb"]]: continue
    row = {"name": k, "address": f"{k}, Minneapolis, MN", "lat": x["lat"], "lng": x["lng"], "type": "apartment", "units": x["units"],
           "nb": x["nb"], "manager_domain": x["dom"], "owner_company": None if x["owner"] == "individual" else x["owner"], "sources": ["mpls_rental_license"]}
    (ex if x["dom"] in SUB else out).append(dict(row, reason=SUB.get(x["dom"])) if x["dom"] in SUB else row)
json.dump(out, open(D / "cand_manual.json", "w"), indent=1); json.dump(ex, open(D / "license_excluded.json", "w"), indent=1)
print("candidates", len(out), "excluded subsidised", len(ex))
