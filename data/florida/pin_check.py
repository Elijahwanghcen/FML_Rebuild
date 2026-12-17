import json,sys; sys.path.insert(0,'../../aggregator')
from common import haversine_m
from geo_adds import pin
from concurrent.futures import ThreadPoolExecutor
R=json.load(open('roster_enrich.json')); out=[]
for b in R:
    try: g=pin(b['address']) if b.get('address') else None
    except Exception as e: g=None
    la,ln=b.get('lat') or b.get('pin_lat'),b.get('lng') or b.get('pin_lng')
    if not la: out.append((b['canonical_name'],'no pin',b.get('address'))); continue
    d=round(haversine_m(la,ln,g[0],g[1])) if g else None
    if d is None or d>220: out.append((b['canonical_name'],d,b['address'],(la,ln),g and g[:2],b.get('coord_method')))
json.dump(out,open('pin_check.json','w'),indent=1); print('DONE',len(out))
