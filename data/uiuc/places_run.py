"""Walks + ratings in unit-count order with a hard spend stop. Reuses aggregator/places_enrich.py; output private/places_enrich.json."""
import sys,json,re,csv,time
sys.path.insert(0,'../../aggregator')
import places_enrich as PE
from common import campus
STOP=24.50
cfg=campus('uiuc'); key=PE.api_key()
sl=lambda n:re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-')
spent=lambda:sum(float(r['est_usd']) for r in csv.DictReader(open('places_call_log.csv')))
def est(b):
    e=re.search(r'footprint estimate (\d+)',str(b.get('units_source'))); return int(e[1]) if e else None
def tier(b):
    u=b.get('units'); e=est(b)
    if u: return 1 if u>=12 else 4
    if e is None: return 2
    return 3 if e>=12 else 5
R=sorted(json.load(open('roster_final.json')),key=tier)
outf=cfg['dir']/'private'/'places_enrich.json'; outf.parent.mkdir(exist_ok=True)
out=json.loads(outf.read_text()) if outf.exists() else {}
left=[]; fails=[]
for phase in ('both','walk'):
    for b in R:
        t=tier(b)
        if (phase=='both')!=(t<5): continue
        o=sl(b['canonical_name']); rec=out.setdefault(o,{}); la,ln=b['lat'],b['lng']
        if la is None: fails.append((o,'no position')); continue
        rec.update(name=b['canonical_name'],lat=la,lng=ln,tier=t)
        if spent()+.04>STOP: left.append(o); continue
        edge,dest=PE.target(cfg,la,ln)
        try:
            if edge=='inside': rec.update(walk_min=0,walk_mi=0.0,walk_edge='inside',walk_source='inside_box',walk_from=[la,ln])
            elif rec.get('walk_from')!=[la,ln]:
                mi,mn=PE.walk(cfg,key,la,ln,dest); rec.update(walk_mi=mi,walk_min=mn,walk_edge=edge,walk_source='routes_api',walk_from=[la,ln])
        except Exception as e: fails.append((o,'walk',str(e)[:200]))
        if phase=='both' and 'rating_checked' not in rec:
            try:
                p,how=PE.rating(cfg,key,{'place_id':b.get('place_id'),'_geoloc':{'lat':la,'lng':ln},'canonical_name':b['canonical_name'],'address':b['address']})
                rec.update(rating_checked=time.strftime('%Y-%m-%d'),rating_match=how,place_id=(p or {}).get('id'),google_name=((p or {}).get('displayName') or {}).get('text'),google_rating=(p or {}).get('rating'),google_rating_count=(p or {}).get('userRatingCount'))
            except Exception as e: fails.append((o,'rating',str(e)[:200]))
        outf.write_text(json.dumps(out,indent=1,ensure_ascii=False))
        if len(fails)>15: sys.exit(f'too many failures, stopping: {fails[-3:]}')
print('spent',round(spent(),3),'skipped for budget',left); print('ratings not read (tier 5):',sum(tier(b)==5 for b in R)); print('FAILED',fails)
