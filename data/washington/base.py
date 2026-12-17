"""Join every free source by street address: RRIO registration + county apartment/condo record + Google Places + Overture + UW directory."""
import csv, json, re, sys
from collections import defaultdict
from rrio_lib import D, hav, hood, rrio
sys.path.insert(0, str(D.parents[1] / "aggregator"))
from common import norm_addr, street_number, is_ils
ORD = {"first":"1st","second":"2nd","third":"3rd","fourth":"4th","fifth":"5th","sixth":"6th","seventh":"7th","eighth":"8th","ninth":"9th","tenth":"10th","eleventh":"11th","twelfth":"12th"}
DIR = {"northeast":"NE","northwest":"NW","southeast":"SE","southwest":"SW"}
def fix(a):
    a = re.sub(r"\s+", " ", (a or "")).strip()
    a = re.sub(r"(NE|NW|SE|SW|\b[NSEW])(Seattle)", r"\1, \2", a)
    a = re.sub(r"\bWy\b", "Way", a); a = re.sub(r"^[^\d,]+,\s*(?=\d)", "", a); a = re.sub(r"\bAve\. ", "Ave ", a)
    a = re.sub(r"\b(" + "|".join(DIR) + r")\b", lambda m: DIR[m[1].lower()], a, flags=re.I)
    a = re.sub(r"\bN\.\s?E\.?(?=\W|$)", "NE", a)
    a = re.sub(r"^(\d+)\s?-\s?\d+\s", r"\1 ", a)
    a = re.sub(r"^(\d+)\s*[A-D]\s+(?=\d|[A-Z][a-z]|[A-Z]{3})", r"\1 ", a)
    a = re.sub(r"^(\d+)\s*(?:1/2)\s", r"\1 ", a)
    a = re.sub(r"\b(" + "|".join(ORD) + r")\b", lambda m: ORD[m[1].lower()], a, flags=re.I)
    m = re.match(r"^(\d+)\s+NE\s+(\d+\w*|[A-Z][a-z]+)\s+Ave\b", a)          # "4700 NE Brooklyn Ave"
    return a
def key(a):
    a = fix(a); k = norm_addr(a)
    if not street_number(k): return ""
    s = re.search(r"\b(?:ave|avenue|way|pl|place|dr|drive|blvd|ct|court)\.?\s+(ne|nw|e|n|s|w|sw|se)\b", a.split(",")[0], re.I)
    return k + (" " + s[1].lower() if s else "")
def base():
    B = {}
    def get(k, lat, lng):
        return B.setdefault(k, {"key": k, "lat": lat, "lng": lng, "units": 0, "rrio": [], "names": [], "kc": [], "places": [], "overture": [], "rcp": []})
    for r in rrio():
        k = key(r["address"])
        if not k: continue
        b = get(k, r["lat"], r["lng"]); b["units"] += r["units"]; b["rrio"].append(r["id"]); b["address"] = b.get("address") or r["address"]
        if r["name"] and r["name"] not in b["names"]: b["names"].append(r["name"])
    for x in csv.DictReader(open(D / "cache/kc_apt/EXTR_AptComplex.csv")):
        k = key(re.sub(r"\s+98\d{3}$", "", x["Address"].strip()))
        if k in B: B[k]["kc"].append([x["ComplexDescr"].strip(), int(x["NbrUnits"] or 0), x["YrBuilt"], x["Major"] + x["Minor"]])
    for fn, f in (("cand_places.json", "places"), ("cand_overture.json", "overture"), ("cand_rcp.json", "rcp")):
        for x in json.load(open(D / fn)):
            k = key(x.get("address") or "")
            row = {n: x.get(n) for n in ("name", "address", "website", "landlord_website", "rating_count", "primary_type", "manager", "type", "status") if x.get(n) is not None}
            if k and k in B and (x.get("lat") is None or hav(x["lat"], x["lng"], B[k]["lat"], B[k]["lng"]) < 500): B[k][f].append(row)
            else:
                b = get("?" + f + ":" + (k or "") + ":" + (x.get("name") or ""), x.get("lat") or 0, x.get("lng") or 0); b[f].append(row); b["address"] = x.get("address")
    for b in B.values(): b["hood"] = hood(b["lat"], b["lng"])
    return B
if __name__ == "__main__":
    B = base(); json.dump(B, open(D / "cache/base.json", "w"), indent=0)
    from collections import Counter
    print(len(B), Counter((b["hood"], "rrio" if b["rrio"] else "noRRIO") for b in B.values() if b["hood"]))
