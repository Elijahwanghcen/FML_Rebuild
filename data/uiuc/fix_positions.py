"""Final positions: the city address point / curated pin picks the footprint, city by city (the shared geocoder averages same-number streets and unit points)."""
import json,sys
sys.path.insert(0,'../../aggregator'); import geo
from common import campus,haversine_m
cfg=campus('uiuc'); M={x['name']:x for x in json.load(open('cache/manual_full.json'))}; n=0; seen={}
for fn in('roster_final.json','roster_enrich.json'):
    R=json.load(open(fn))
    for b in R:
        x=M.get(b['canonical_name'])
        if not x or not x['lat']: continue
        fp=geo.footprint(cfg,x['lat'],x['lng']); la,lo=(fp['lat'],fp['lng']) if fp else (round(x['lat'],6),round(x['lng'],6))
        d=haversine_m(la,lo,b['lat'],b['lng'])
        if d>15: n+=fn=='roster_final.json'; b['lat'],b['lng']=la,lo; b['coord_method']='city_address_point'+('+footprint_centroid' if fp else ''); b['dist_campus_m']=round(haversine_m(*cfg['center'],la,lo)); b['footprint_m2']=fp and fp['area_m2']
        b['coord_review']=False; b['address']=x['address']; b['units']=x['units']; b['units_source']=x['units_src']
        if x['units']: b['units_est']=x['units']
    json.dump(R,open(fn,'w'),indent=1)
    for b in R:
        if fn=='roster_final.json': seen.setdefault((b['lat'],b['lng']),[]).append(b['canonical_name'])
for fn in('roster_final.json','roster_enrich.json'):
    R=json.load(open(fn)); sh={k for k,v in seen.items() if len(v)>1}
    for b in R:
        x=M.get(b['canonical_name'])
        if x and (b['lat'],b['lng']) in sh: b['lat'],b['lng']=round(x['lat'],6),round(x['lng'],6); b['coord_method']='city_address_point'   # two buildings on one outline
    json.dump(R,open(fn,'w'),indent=1)
print('moved',n); print('same footprint:',[v for v in seen.values() if len(v)>1])
