"""Overture has 0 address points for Champaign County (2026-12). Fill the address cache from open city/OSM data instead:
Champaign: City open data Address Points; Urbana: city rental-inspection list (Socrata) + OSM addr tags. Union files per area placeholder."""
import json,re
from pathlib import Path
import sys; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from common import campus
cfg=campus('uiuc'); c=cfg['dir']/'cache'
out=[];n=0
def put(num,street,la,lo,src):
    global n; n+=1
    out.append(json.dumps({"type":"Feature","id":f"{src}-{n}","geometry":{"type":"Point","coordinates":[lo,la]},"properties":{"id":f"{src}-{n}","number":str(num),"street":street,"src":src}}))
# the same number+street exists in both cities (Green, Springfield, University ...): such a point would be averaged into nowhere,
# so ambiguous pairs stay out of the index and the roster row's own (city-aware) position is used.
import math
sys.path.insert(0,str(cfg['dir']))
from common import norm_addr
for f in json.load(open(c/'champaign_addr.json')):
    p=f['properties']
    if not f['geometry'] or not p['AddNum'] or not p['StreetName']: continue
    put(p['AddNum'],' '.join(x for x in (p['StreetPreDir'],p['StreetName'],p['StreetPostType']) if x),f['geometry']['coordinates'][1],f['geometry']['coordinates'][0],'champaign_gis')
osm=set()
for e in json.load(open(c/'osm_addr_urbana.json')):
    t=e['tags']; la=e.get('lat') or e['center']['lat']; lo=e.get('lon') or e['center']['lon']
    if t.get('addr:city','Urbana')!='Urbana': continue
    for h in re.split(r'[;,]',t['addr:housenumber']):
        put(h.strip(),t['addr:street'],la,lo,'osm'); osm.add((h.strip(),t['addr:street'].lower()))
for r in json.load(open(c/'urbana_rental.json')):
    m=re.match(r'(\d+)\s+(.*)',r.get('property_address') or ''); g=(r.get('georeference') or {}).get('coordinates')
    if not m or not g or (m[1],m[2].lower()) in osm: continue
    put(m[1],re.sub(r'\s+(Unit|Apt|#).*','',m[2]),g[0],g[1],'urbana_rental')
pos={}
for l in out:
    f=json.loads(l); pos.setdefault(norm_addr(f['properties']['number']+' '+f['properties']['street']),[]).append(f['geometry']['coordinates'])
amb={k for k,v in pos.items() if max(p[0] for p in v)-min(p[0] for p in v)>0.0035 or max(p[1] for p in v)-min(p[1] for p in v)>0.0027}
W={'first':'1st','second':'2nd','third':'3rd','fourth':'4th','fifth':'5th','sixth':'6th','seventh':'7th'}
keep=[]
for l in out:
    f=json.loads(l); st=f['properties']['street']
    if norm_addr(f['properties']['number']+' '+st) in amb: continue
    keep.append(l); v=' '.join(W.get(x.lower(),x) for x in st.split())
    if v!=st: f['properties']['street']=v; f['id']+='b'; f['properties']['id']+='b'; keep.append(json.dumps(f))
print('ambiguous number+street pairs left out:',len(amb)); out=keep
tags=["core"]+[x["name"].lower().replace(" ","_") for x in cfg["neighborhoods"]]
for t in tags:
    (c/f"overture_address_{t}.geojsonseq").write_text("\n".join(out)+"\n" if t=="core" else "\n")
    for k in("place","building"):
        (c/f"overture_{k}_{t}.geojsonseq").write_text(open(c/f"ov_union_{k}.geojsonseq").read() if t=="core" else "\n")
print(n,len(osm))
