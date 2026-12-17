import json,urllib.request,urllib.parse
from shapely.geometry import shape,Polygon,Point
u='https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/Parcels_Composite_NJ_WM/FeatureServer/0/query?'
def q(w): return json.load(urllib.request.urlopen(u+urllib.parse.urlencode(dict(where=w,outFields='PROP_LOC,BLDG_DESC,YR_CONSTR',returnGeometry='true',outSR=4326,f='json')),timeout=60)).get('features',[])
W={"Atlantic at Newport":"31 RIVER COURT","Riverside at Newport":"1 RIVER COURT","Waterside Square North at Newport":"55&35 RIVER DR.","Waterside Square South at Newport":"55&35 RIVER DR.","East Hampton at Newport":"30 RIVER COURT","Southampton at Newport":"20 RIVER COURT","Parkside West at Newport":"30 & 40 NEWPORT PARKWAY","Parkside East at Newport":"30 & 40 NEWPORT PARKWAY","Bisby at Newport":"30 PARK LANE NORTH","The Pier":"1 HARBORSIDE PLACE","Haus25":"25 COLUMBUS DR.","485 Marin":"485 MARIN BLVD.","The Morgan at Provost Square":"160 MORGAN ST.","50 Columbus":"50 COLUMBUS DR.","Grove Pointe":"100 COLUMBUS DR.","The Journal":"36 JOURNAL SQ.","351 Marin":"351 MARIN BLVD","The Hendrix":"180 MORGAN ST.","70 Greene":"70 GREENE ST.","The Journal Squared x":"615 PAVONIA AVE.","Pacific at Newport":"25 RIVER DRIVE","Aquablu at Newport":"110 RIVER DRIVE"}
F=[]
for l in open('cache/overture_building_jc.geojsonseq'):
    l=l.strip('\x1e\n ');
    if l:
        j=json.loads(l); g=shape(j['geometry'])
        if g.area*111000*84300>250: F.append((g,j['properties']))
B={b['canonical_name']:b for b in json.load(open('out/buildings.json'))}
import math
for n,w in W.items():
    b=B.get(n,{'lat':0,'lng':0})
    for a in q(f"MUN_NAME LIKE 'JERSEY CITY%' AND PROP_LOC='{w}'"):
        d=a['attributes']['BLDG_DESC'] or ''
        if 'U' not in d or 'VACANT' in d or 'PARK' in d: continue
        R=[Polygon(r) for r in a['geometry']['rings']]; P=max(R,key=lambda p:p.area).buffer(0); c=P.centroid
        fs=sorted([(round(g.intersection(P).area*111000*84300),g,p) for g,p in F if g.intersects(P) and g.intersection(P).area>.5*g.area],key=lambda x:-x[0])[:4]
        print(n,'|',d,'| parcel',round(c.y,6),round(c.x,6),'| ours off',round(math.hypot((c.y-b['lat'])*111000,(c.x-b['lng'])*84300)))
        for s,g,p in fs: print('     bldg',s,'m2 h',p.get('height'),p.get('num_floors'),(p.get('names') or {}) and (p['names'] or {}).get('primary'),round(g.centroid.y,6),round(g.centroid.x,6),'off',round(math.hypot((g.centroid.y-b['lat'])*111000,(g.centroid.x-b['lng'])*84300)))
