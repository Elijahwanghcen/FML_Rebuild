"""Names of condo associations near campus from Miami-Dade's public property layer (free): parcels whose owner is an association, by site address.
Only names that read as an association are kept (a LIKE query can also match a surname); nothing else is saved or printed. -> cache/condo_assoc.json"""
import json, re, time, parcels as P
W = " OR ".join(f"TRUE_OWNER1 LIKE '%{k}%'" for k in ("CONDO", " ASSN", " ASSOC", "HOMEOWNERS", "MAINTENANCE"))
out = []; off = 0
while True:
    r = P.q(where=f"({W})", geometry=f"{P.C[1]},{P.C[0]}", geometryType="esriGeometryPoint", inSR=4326, distance=5600, units="esriSRUnit_Meter",
            outFields="TRUE_SITE_ADDR,TRUE_OWNER1,TRUE_OWNER2,CONDO_FLAG,PARENT_FOLIO,FOLIO,SUBDIVISION,YEAR_BUILT", orderByFields="OBJECTID", resultOffset=off, resultRecordCount=1000)
    if "error" in r: raise SystemExit(r["error"])
    out += r["features"]; off += len(r["features"])
    if len(r["features"]) < 1000 and not r.get("exceededTransferLimit"): break
    time.sleep(1)
KEEP = re.compile(r"CONDO|ASS(?:N|OC)|HOMEOWN|MAINT|\bINC\b|PHASE|\bNO\b", re.I)
rows = [{"addr": f["attributes"]["TRUE_SITE_ADDR"], "assoc": " ".join(x.strip() for x in (f["attributes"]["TRUE_OWNER1"], f["attributes"]["TRUE_OWNER2"] if KEEP.search(f["attributes"]["TRUE_OWNER2"] or "") else "") if x and x.strip()),
         "flag": f["attributes"]["CONDO_FLAG"], "parent": f["attributes"]["PARENT_FOLIO"], "folio": f["attributes"]["FOLIO"], "lat": f["geometry"]["y"], "lng": f["geometry"]["x"]} for f in out]
OK = re.compile(r"\bCONDO(?:MINIUM)?S?\b.*\b(?:ASSN|ASSOC\w*|ASS|INC|NO)\b|\b(?:ASSN|ASSOC\w*)\b.*\bINC\b|HOMEOWNERS|PROP OWNERS", re.I)
rows = [x for x in rows if OK.search(x["assoc"]) and not re.search(r"\bLLC\b|BANK|MORTGAGE|NATL", x["assoc"])]
json.dump(rows, open("cache/condo_assoc.json", "w"), indent=1); print(len(rows))
