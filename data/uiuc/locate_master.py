"""city-aware positions + footprints for master entries -> cache/located.json"""
import json,re,sys,math
from collections import defaultdict
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator'); sys.path.insert(0,'.')
from build_master import key,dist
from common import campus
import geo
cfg=campus('uiuc'); C='cache/'
I=defaultdict(list)
for f in json.load(open(C+'champaign_addr.json')):
    p=f['properties']
    if f['geometry'] and p['AddNum'] and p['StreetName']:
        k=key(' '.join(str(x) for x in (p['AddNum'],p['StreetPreDir'],p['StreetName'],p['StreetPostType']) if x)); c=f['geometry']['coordinates']
        ci='Savoy' if p['City']=='Savoy' else 'Champaign'
        if k: I[(k,ci)].append((c[1],c[0]))
for e in json.load(open(C+'osm_addr_urbana.json')):
    t=e['tags']; la=e.get('lat') or e['center']['lat']; lo=e.get('lon') or e['center']['lon']
    for h in re.split(r'[;,]',t['addr:housenumber']):
        k=key(h.strip()+' '+t['addr:street'])
        if k: I[(k,t.get('addr:city','Urbana'))].append((la,lo))
for r in json.load(open(C+'urbana_rental.json')):
    k=key(r.get('property_address') or ''); g=(r.get('georeference') or {}).get('coordinates')
    if k and g and (k,'Urbana') not in I: I[(k,'Urbana')].append((g[0],g[1]))
m=json.load(open(C+'master.json')); G=m['gis']; miss=[]
for e in m['entries']:
    cs=[e['city']] if e['city'] else ['Champaign','Urbana']
    p=next((I[(e['key'],c)] for c in cs if (e['key'],c) in I),None)
    if not p:   # try without the direction, unique only
        pk=e['key'].split(); 
        if pk[1] not in 'nsew':
            c=[k for k in I if k[1] in cs and k[0].split()[0]==pk[0] and k[0].split()[2:]==pk[1:]]
            if len(c)==1: p=I[c[0]]; e['key']=c[0][0]; e['city']=c[0][1]; e['gis']=e.get('gis') or G.get(c[0][0]) or {}
    e['how']='address' if p else 'gis' if e.get('gis') else 'source_pin' if e['lat'] else ''
    if p: e['lat'],e['lng']=sum(x[0] for x in p)/len(p),sum(x[1] for x in p)/len(p)
    elif e.get('gis'): e['lat'],e['lng']=e['gis']['lat'],e['gis']['lng']
    if not e['lat']: miss.append((e['address'],e['city'],e['src'][0]['src'])); continue
    e['lat'],e['lng']=float(e['lat']),float(e['lng']); e['d']=round(dist(40.1080,-88.2280,e['lat'],e['lng']))
    fp=geo.footprint(cfg,e['lat'],e['lng'])
    if fp: e['fp']={k:fp[k] for k in('area_m2','floors','height','footprint_id','footprint_name')}; e['flat'],e['flng']=fp['lat'],fp['lng']
json.dump(m['entries'],open(C+'located.json','w'),indent=0)
from collections import Counter
print(Counter(e['how'] for e in m['entries'])); print(len(miss)); print([x for x in miss if x[2]!='Places'][:60])
