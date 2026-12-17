"""Tippecanoe County parcels from the State of Indiana's public parcel layer (gisdata.in.gov, Parcel_Boundaries_of_Indiana_2025,
no login). DLGF class codes: 401 = 4-19 family apartments, 402 = 20-39, 403 = 40+, 510 = one family, 520/530 = two/three family,
550 = condo unit. Used for the plex rule and as a lead list. No owner names are in this layer."""
import json, time, urllib.parse, urllib.request
from pathlib import Path
U = "https://gisdata.in.gov/server/rest/services/Hosted/Parcel_Boundaries_of_Indiana_2025/FeatureServer/0/query"
F = "objectid,state_parcel_id,prop_add,prop_city,dlgf_prop_address,dlgf_prop_address_city,dlgf_prop_class_code,latitude,longitude,SHAPE__Area"
out, off = [], 0
while True:
    q = {"geometry": "-87.02,40.34,-86.78,40.53", "geometryType": "esriGeometryEnvelope", "inSR": 4326, "where": "1=1",
         "outFields": F, "returnGeometry": "false", "orderByFields": "objectid", "resultOffset": off, "resultRecordCount": 2000, "f": "json"}
    d = json.loads(urllib.request.urlopen(urllib.request.Request(U + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())
    fs = d.get("features") or []
    out += [x["attributes"] for x in fs]; off += 2000
    if len(fs) < 2000: break
    time.sleep(0.5)
Path(__file__).with_name("cache").joinpath("parcels.json").write_text(json.dumps(out)); print(len(out))
