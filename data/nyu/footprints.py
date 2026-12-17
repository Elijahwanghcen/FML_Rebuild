"""footprints.py: official NYC building footprints (by lot) + Overture footprints for Jersey City/Hoboken -> cache/overture_building_*.geojsonseq; address points -> cache/overture_address_nyu.geojsonseq (what aggregator/geo.py reads)"""
import sys,json,subprocess,concurrent.futures as cf
sys.path.insert(0,'../../aggregator')
from common import http_get
P={'485 Marin':(40.7272232,-74.0408267),'70 Columbus':(40.7190224,-74.0404217),'90 Columbus':(40.7194557,-74.0409684),'Aquablu at Newport':(40.7301342,-74.0315883),'Aria 7 Platt':(40.7076272,-74.0063197),'Bisby at Newport':(40.7320886,-74.0321552),'City Tower':(40.6910379,-73.9830456),'Hudson Square North':(40.7394629,-74.0287418),'Hudson Square South':(40.738662,-74.028835),'One Grove':(40.7155658,-74.0451449),'The Journal':(40.730979,-74.0636079),'The Pier':(40.7193229,-74.0310041)}
f=json.load(open('cache/final.json')); f.pop('The Agnes',None)
for n,(a,b) in P.items():
    if n in f: f[n]['lat'],f[n]['lng'],f[n]['pt']=a,b,'map pin'
def fp(n):
    d=f[n]; 
    if d['lng']<-74.02 and d['lat']>40.712: return []
    u="https://data.cityofnewyork.us/resource/5zhs-2jue.json?$limit=60&$where=within_circle(the_geom,%.6f,%.6f,60)"%(d['lat'],d['lng'])
    return json.loads(http_get(u,'cache/geo') or '[]')
seen={}
with cf.ThreadPoolExecutor(4) as ex:
    for rs in ex.map(fp,list(f)):
        for r in rs:
            if r.get('the_geom'): seen[r.get('doitt_id') or r.get('objectid')]=r
with open('cache/overture_building_nyc.geojsonseq','w') as o:
    BB={d.get('bbl') for d in f.values() if d.get('bbl')}|{x for x in ()}
    LOT=lambda r:(r.get('mappluto_bbl') or r.get('base_bbl') or '')
    print(list(next(iter(seen.values()))), sum(LOT(r) in BB or (r.get('base_bbl') in BB) for r in seen.values()))
    for k,r in seen.items():
      if LOT(r) in BB or r.get('base_bbl') in BB or not BB: o.write(json.dumps({'type':'Feature','id':'nyc'+str(k),'geometry':r['the_geom'],'properties':{'id':'nyc'+str(k),'height':float(r.get('height_roof') or 0)*.3048 or None}})+'\n')
with open('cache/overture_address_nyu.geojsonseq','w') as o:
    for n,d in f.items():
        if 'row' not in d or not d.get('lat'): continue
        num,st=d['row'][1].split(',')[0].split(' ',1)
        o.write(json.dumps({'type':'Feature','id':n,'geometry':{'type':'Point','coordinates':[d['lng'],d['lat']]},'properties':{'number':num,'street':st}})+'\n')
json.dump(f,open('cache/final.json','w'),indent=1)
for tag,bb in (('jc','-74.0700,40.7130,-74.0270,40.7420'),):
    0 and subprocess.run(['overturemaps','download','--bbox='+bb,'-f','geojsonseq','-t','building','-o',f'cache/overture_building_{tag}.geojsonseq'],check=False)
print(len(seen),len(f),[n for n in f if not f[n].get('lat')])
