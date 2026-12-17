"""Street addresses that belong to each condo complex, from the public cadastral layer: condo units (use 004) sharing the
complex's parcel group (first 5 digits of PARCEL_ID). Output condo_ranges.json {name: {pid, units, prefixes}}."""
import json,re
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from parcels import q,key
R=[b for b in json.load(open('roster_enrich.json')) if b['building_type']=='condo']
def one(b):
    d=0.0032; la,ln=b['lat'],b['lng']
    r=q({'where':"1=1",'geometry':f"{ln-d:.6f},{la-d*.87:.6f},{ln+d:.6f},{la+d*.87:.6f}",'geometryType':'esriGeometryEnvelope','inSR':'4326','spatialRel':'esriSpatialRelIntersects'})
    if r is None: return b['canonical_name'],{'error':1}
    trunc=len(r)>=2000
    c=[x for x in r if x['DOR_UC'] in('004','04')]; k=key(b.get('address') or '')
    g=defaultdict(list)
    for x in c: g[re.split(r'-',x['PARCEL_ID'] or '')[0][:5]].append(x)
    hit=Counter((x['PARCEL_ID'] or '')[:5] for x in c if k and (x['PHY_ADDR1'] or '').startswith(f"{k[0]} {k[1]} {k[2]}"))
    pid=hit.most_common(1)[0][0] if hit else None
    u=g.get(pid,[])
    pre=Counter(re.sub(r'\s+(#|UNIT|APT|BLDG).*$|\s+[A-Z]?-?\d+[A-Z]?$','',x['PHY_ADDR1'] or '').strip() for x in u)
    return b['canonical_name'],{'address':b['address'],'pid':pid,'units':len(u),'trunc':trunc,'prefixes':dict(pre.most_common(60)),'sample':[x['PHY_ADDR1'] for x in u[:2]],'other':{p:[len(v),v[0]['PHY_ADDR1']] for p,v in sorted(g.items(),key=lambda z:-len(z[1]))[:4]}}
if __name__=='__main__':
    with ThreadPoolExecutor(3) as ex: O=dict(ex.map(one,R))
    json.dump(O,open('condo_ranges.json','w'),indent=1)
    for n,o in O.items(): print(n[:36],'|',(o.get('address') or '')[:26],'|',o.get('pid'),o.get('units'),'T' if o.get('trunc') else '','|',list(o.get('prefixes',{}).items())[:5],len(o.get('prefixes',{})),'' if o.get('units') else o.get('other'))
