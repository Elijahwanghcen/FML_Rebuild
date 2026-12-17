"""Overture has 0 address points for Ingham County (2026-11-18.0). Address cache = county parcel centroids (2025). A number+street that
exists in two places (Michigan Ave, Grand River Ave in Lansing and East Lansing) is left out rather than averaged."""
import json,sys; from pathlib import Path
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator'); from common import norm_addr
import re
c=Path(__file__).parent/'cache'; g={}
TY=r' (street|avenue|road|drive|lane|court|boulevard|circle|way|place|parkway|trail|terrace|highway|square|loop|run|path|pass|point|ridge|cove|crossing)$'
BASE={}
for n in json.load(open(c/'osm_streets.json')):
    m=re.sub(r'^(north|south|east|west) ','',n.lower()); b=re.sub(TY,'',m); b=b.replace('.','').replace('m a c','m a c')
    if b!=m: BASE.setdefault(re.sub(r'[^a-z0-9]','',b),set()).add(m.replace('.',''))
def full(st):
    st=st.lower().strip()
    if re.search(r' (st|ave|rd|dr|ln|ct|blvd|cir|way|pl|pkwy|trl|ter|hwy|sq|loop|run|path|pass|pt|ridge|cv|xing)$',st): return [st]
    return sorted(BASE.get(re.sub(r'[^a-z0-9]','',st),[])) or [st]
for p in json.load(open(c/'parcels.json')):
    if not p['PROPADDRNU'] or not p['lat']: continue
    n=str(int(p['PROPADDRNU']))
    for f in full(p['PROPSTREET']):
        for v in ({f,'mac avenue'} if f=='m a c avenue' else {f}):
            st=' '.join(x for x in (p['PROPADDRDI'],v) if x); g.setdefault(norm_addr(n+' '+st),[]).append((n,st.title(),p['lat'],p['lng'],p['PROPCLASS'],p['OWNERNAME'],p['PROPCITY'],p['TOTALACRES']))
out=[];amb=0
for k,v in g.items():
    if max(x[2] for x in v)-min(x[2] for x in v)>.0027 or max(x[3] for x in v)-min(x[3] for x in v)>.0035: amb+=1; continue
    n,st=v[0][:2]; la=sum(x[2] for x in v)/len(v); lo=sum(x[3] for x in v)/len(v)
    out.append(json.dumps({"type":"Feature","id":f"p{len(out)}","geometry":{"type":"Point","coordinates":[lo,la]},"properties":{"id":f"p{len(out)}","number":n,"street":st,"src":"ingham_parcels_2025"}}))
(c/'ov_union_address.geojsonseq').write_text('\n'.join(out)+'\n'); json.dump(g,open(c/'parcel_index.json','w')); print(len(out),'points, ambiguous left out',amb)
