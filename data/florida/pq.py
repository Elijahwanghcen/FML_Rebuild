import json,sys
from parcels import q
from geo_adds import pin
from collections import Counter,defaultdict
F='PARCEL_ID,DOR_UC,PHY_ADDR1,NO_RES_UNT,ACT_YR_BLT,S_LEGAL'
def near(la,ln,d=0.0014):
    return q({'where':'1=1','outFields':F,'geometry':f"{ln-d:.6f},{la-d*.87:.6f},{ln+d:.6f},{la+d*.87:.6f}",'geometryType':'esriGeometryEnvelope','inSR':'4326','spatialRel':'esriSpatialRelIntersects'}) or []
if __name__=="__main__":
  pass
for a in (sys.argv[1:] if __name__=="__main__" else []):#[1:]:
    g=pin(a+', Gainesville, FL')
    if not g: print('##',a,'no geocode'); continue
    r=near(g[0],g[1]); d=defaultdict(list)
    for x in r: d[x.get('PHY_ADDR1') or ''].append(x)
    num=a.split()[0]; hit=[(k,v) for k,v in d.items() if k.startswith(num+' ')]
    print('##',a,[round(g[0],5),round(g[1],5)],'parcels',len(r))
    for k,v in (hit or sorted(d.items(),key=lambda z:-len(z[1]))[:3])[:3]: print('    ',k,len(v),'units',sum(x['NO_RES_UNT'] or 0 for x in v),'yr',v[0]['ACT_YR_BLT'],Counter(x['DOR_UC'] for x in v).most_common(2),Counter((x['S_LEGAL'] or '')[:34] for x in v).most_common(3))
