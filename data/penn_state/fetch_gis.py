"""Centre County open GIS + State College Borough parcels -> cache/gis/*.json (public, read-only). bbox ~8 km round Old Main."""
import json, subprocess, sys, urllib.parse
from pathlib import Path
OUT = Path(__file__).parent/"cache"/"gis"; OUT.mkdir(parents=True, exist_ok=True)
C="https://gissites4.centrecountypa.gov/arcgis/rest/services/OpenData/MapServer"
S="https://services8.arcgis.com/5EsWsFkU1FzqtfTb/arcgis/rest/services"
BB="-77.955,40.735,-77.775,40.875"
def pull(name,url,geom=True,page=2000,centroid=False,fields="*"):
    out=[];off=0
    while True:
        q=dict(where="1=1",outFields=fields,f="json",outSR=4326,resultOffset=off,resultRecordCount=page,geometry=BB,geometryType="esriGeometryEnvelope",inSR=4326,spatialRel="esriSpatialRelIntersects",returnGeometry=str(geom).lower(),maxAllowableOffset=0.00002)
        r=subprocess.run(["curl","-s","-m","120",f"{url}/query","--data",urllib.parse.urlencode(q)],capture_output=True,text=True).stdout
        d=json.loads(r)
        if "features" not in d: print(name,d); sys.exit(1)
        f=d["features"]; out+=f; off+=len(f)
        if len(f)<page and not d.get("exceededTransferLimit"): break
        if not f: break
    (OUT/f"{name}.json").write_text(json.dumps(out)); print(name,len(out),flush=True)
pull("parcels",C+"/0"); pull("addr",C+"/1"); pull("bldg",C+"/85"); pull("afford",C+"/54"); pull("landuse",C+"/17")
pull("boro_parcels",S+"/Borough_Parcels_(view)/FeatureServer/46",page=1000)
