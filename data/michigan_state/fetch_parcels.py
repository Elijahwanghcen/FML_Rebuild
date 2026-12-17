"""Ingham County parcels 2025 (public ArcGIS layer, no login): street address, use class, owner when it is a company.
PROPCLASS is the Michigan assessor class: 201 = commercial improved (apartment complexes sit here), 401 = residential improved.
No unit counts in this layer. A person's name is never written: owner becomes "individual owner"."""
import json, re, time, urllib.parse, urllib.request
from pathlib import Path
U = "https://services3.arcgis.com/ySzhFSJfYeginRjx/arcgis/rest/services/Ingham_County_Parcels_2025_view/FeatureServer/1/query"
F = "OBJECTID,PARCELNUM,OWNERNAME,PROPADDRNU,PROPADDRDI,PROPSTREET,UNITORAPT,PROPCITY,PROPZIP,PROPCLASS,TOTALACRES"
CO = re.compile(r"\b(LLC|L L C|LP|LLP|LTD|INC|CORP|CO|COMPANY|PARTNERS\w*|ASSOC\w*|APART\w*|APTS?|PROPERT\w*|INVEST\w*|MANAGEMENT|MGMT|HOLDINGS?|VILLAGE|HOUSING|COOP\w*|CO-OP\w*|CITY|UNIVERSITY|TRUSTEES|TOWNSHIP|COUNTY|STATE|CHURCH|CONDO\w*|GROUP|REALTY|RENTALS?|ENTERPRISES?|FOUNDATION|LIMITED|DEVELOPMENT|VENTURES?|CAPITAL|HOMES|REAL ESTATE|LDHA)\b", re.I)
out, off = [], 0
while True:
    q = {"geometry": "-84.56,42.68,-84.38,42.78", "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326, "where": "1=1",
         "outFields": F, "returnGeometry": "false", "returnCentroid": "true", "orderByFields": "OBJECTID", "resultOffset": off, "resultRecordCount": 2000, "f": "json"}
    d = json.loads(urllib.request.urlopen(urllib.request.Request(U + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())
    if d.get("error"): raise SystemExit(d["error"])
    fs = d.get("features") or []
    for x in fs:
        a = {k: (v.strip() if isinstance(v, str) else v) for k, v in x["attributes"].items()}; c = x.get("centroid") or {}
        if not CO.search(a.get("OWNERNAME") or ""): a["OWNERNAME"] = "individual owner" if a.get("OWNERNAME") else ""
        a["lat"], a["lng"] = c.get("y"), c.get("x"); out.append(a)
    off += 2000
    if len(fs) < 2000: break
    time.sleep(0.5)
Path(__file__).with_name("cache").joinpath("parcels.json").write_text(json.dumps(out)); print(len(out))
