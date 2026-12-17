import json,math,re
from shapely.geometry import shape,Point
from shapely.strtree import STRtree
N=lambda s:re.sub(r'[^a-z0-9]','',re.sub(r'\b(the|apartments?|at|newport|residences?|street|st|avenue|ave|luxury)\b','',s.lower()))
F=[]
for f in ('jc','nyc'):
    for l in open(f'cache/overture_building_{f}.geojsonseq'):
        l=l.strip('\x1e\n ')
        if l:
            j=json.loads(l); nm=((j['properties'].get('names') or {}) or {}).get('primary')
            if nm: F.append((nm,shape(j['geometry'])))
print(len(F))
B=json.load(open('out/buildings.json')); ok=bad=0
for b in B:
    p=Point(b['lng'],b['lat']); ks={N(x) for x in [b['canonical_name']]+b['aliases']}-{''}
    m=[]
    for nm,g in F:
        k=N(nm)
        if k and len(k)>2 and any(k==x or (len(x)>5 and len(k)>5 and (x in k or k in x)) for x in ks):
            d=p.distance(g)*95000
            if d<1500: m.append((round(d),nm,round(g.centroid.y,6),round(g.centroid.x,6),round(g.area*111000*84300)))
    if m:
        m.sort(); 
        if m[0][0]>15: bad+=1; print(b['canonical_name'],'|',b['address'],'|',m[:3])
        else: ok+=1
print('ok',ok,'off',bad)
