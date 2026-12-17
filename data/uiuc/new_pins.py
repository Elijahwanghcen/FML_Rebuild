"""Pins for the buildings added by the Reddit merge (12-15); appended to cache/pins_manager.json. Own-site pins are in own_pins.py."""
import json,sys
sys.argv=['x']; import gen_config as G
N=['Campus Center','303 S Fifth St','507 S Second St','809 W Stoughton St','Colorado Oaks','1005 E Colorado Ave','808 W Springfield Ave']
a=[p for p in json.load(open('cache/pins_manager.json')) if p['property_name'] not in N+['209 E Armory Ave']]
for b in [b for b in G.R if b['canonical_name'] in N]:
    _,res=G.run(b)
    if b['canonical_name']=='808 W Springfield Ave' and not res:
        bk,u,p=G.bailey('808 W\\.? Springfield'); rows=G.HX.EXTRACTORS[bk](u,p) or []; res=[dict(backend=bk,url=u,params=p,status='ok',rows=len(rows),plans=len(rows),priced=sum(r['base_rent']!='' for r in rows),labels=[(r['unit_or_floorplan_label'],r['base_rent'],r['availability'][:80]) for r in rows[:6]])]
    if not res: print('NONE',b['canonical_name']); continue
    best=max(res,key=lambda r:(r['priced']>0,r['plans']>0,r['rows']>0,r['priced'],r['plans'])); print(b['canonical_name'],best['backend'],best['status'],best['rows'],best['priced'],best['labels'][:5])
    a.append(dict(objectID=G.slugify(b['canonical_name']),property_name=b['canonical_name'],address=b['address'],building_type=b['building_type'],source_id=G.sid(best['backend'],best['url'],best['params']),backend=best['backend'],url=best['url'],params=best['params'],_manager=b.get('manager') or '',_test={k:best[k] for k in('rows','plans','priced','status')}))
json.dump(a,open('cache/pins_manager.json','w'),indent=1); print(len(a))
