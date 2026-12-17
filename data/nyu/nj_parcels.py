"""nj_parcels.py: every New Jersey building of ours against the state parcel layer (address -> parcel centroid), company data only"""
import json,re,math,urllib.request,urllib.parse
u='https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/Parcels_Composite_NJ_WM/FeatureServer/0/query?'
def q(**k): return json.load(urllib.request.urlopen(u+urllib.parse.urlencode(dict(outFields='PROP_LOC,FAC_NAME,YR_CONSTR,BLDG_DESC,ST_ADDRESS',returnGeometry='true',outSR=4326,f='json',**k)),timeout=60)).get('features',[])
for b in json.load(open('out/buildings.json')):
    if ', NJ' not in b['address']: continue
    num=re.match(r'\d+',b['address'])[0]; w=[x for x in re.sub(r'[^\w ]','',b['address'].split(',')[0]).upper().split()[1:] if x not in('ST','AVE','BLVD','DR','N','S','E','W','CHRISTOPHER','STREET','ROAD','RD','PL')]
    def inpoly():
        f=q(geometry=f"{b['lng']},{b['lat']}",geometryType='esriGeometryPoint',inSR=4326,spatialRel='esriSpatialRelIntersects'); return [a['attributes']['PROP_LOC'] for a in f][:2]
    f=q(where=f"(MUN_NAME LIKE 'JERSEY CITY%' OR MUN_NAME LIKE 'HOBOKEN%') AND PROP_LOC LIKE '{num}%{w[0]}%'")
    c=[]
    for a in f[:300]:
        r=a['geometry']['rings'][0]; la=sum(p[1] for p in r)/len(r); lo=sum(p[0] for p in r)/len(r); d=math.hypot((la-b['lat'])*111000,(lo-b['lng'])*84300); c.append((round(d),a['attributes']['PROP_LOC'],a['attributes']['BLDG_DESC'],a['attributes']['YR_CONSTR'],round(la,6),round(lo,6)))
    print(b['canonical_name'],'|',b['address'],'|on',inpoly(),'|',sorted(c,key=lambda x:x[0])[:2],flush=True)
