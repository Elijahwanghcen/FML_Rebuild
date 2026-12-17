"""Miami-Dade public property layer (MD_LandInformation/24): every rental-use parcel with >= 5 units within R m of FIU MMC.
Free, plain HTTP. Output cache/parcels.json (owner names are used only to find a manager; individuals are not stored)."""
import json,sys,urllib.request,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"aggregator"))
from common import haversine_m
B="https://gisweb.miamidade.gov/arcgis/rest/services/MD_LandInformation/MapServer/24/query"
C=(25.7565,-80.3755)
def q(**k):
    k={'f':'json','outSR':4326,**k}
    return json.load(urllib.request.urlopen(urllib.request.Request(B,data=urllib.parse.urlencode(k).encode()),timeout=120))
def pull(where,R):
    out,off=[],0
    while True:
        r=q(where=where,geometry=f"{C[1]},{C[0]}",geometryType="esriGeometryPoint",inSR=4326,distance=R,units="esriSRUnit_Meter",
            outFields="FOLIO,TRUE_SITE_ADDR,TRUE_SITE_CITY,TRUE_SITE_ZIP_CODE,TRUE_OWNER1,TRUE_OWNER2,TRUE_MAILING_ADDR1,CONDO_FLAG,DOR_CODE_CUR,DOR_DESC,UNIT_COUNT,BUILDING_COUNT,FLOOR_COUNT,YEAR_BUILT,SUBDIVISION,PARENT_FOLIO",
            orderByFields="OBJECTID",resultOffset=off,resultRecordCount=1000)
        if 'error' in r: raise SystemExit(r)
        out+=r['features'];off+=len(r['features'])
        if not r.get('exceededTransferLimit') and len(r['features'])<1000: return out
        if not r['features']: return out
if __name__=="__main__":
    f=pull("UNIT_COUNT >= 5 AND CONDO_FLAG <> 'C'",9500)
    rows=[{**x['attributes'],'lat':x['geometry']['y'],'lng':x['geometry']['x'],'dist_m':round(haversine_m(*C,x['geometry']['y'],x['geometry']['x']))} for x in f]
    Path(__file__).with_name('cache').joinpath('parcels.json').write_text(json.dumps(rows,indent=1))
    from collections import Counter
    print(len(rows)); print(Counter((r['DOR_CODE_CUR'],r['DOR_DESC'],r['CONDO_FLAG']) for r in rows).most_common(40))
