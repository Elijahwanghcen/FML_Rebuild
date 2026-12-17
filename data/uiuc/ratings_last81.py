"""The last 81 rating reads (no walks). Coordinator 2026-12-15: Elijah approved passing $25 for these 81 only; hard stop $26.50. Cached reads are never repeated."""
import sys,json,re,csv,time
sys.path.insert(0,'../../aggregator')
import places_enrich as PE
from common import campus
STOP=26.50; cfg=campus('uiuc'); key=PE.api_key(); sl=lambda n:re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-')
spent=lambda:sum(float(r['est_usd'] or 0) for r in csv.DictReader(open('places_call_log.csv')))
outf=cfg['dir']/'private'/'places_enrich.json'; out=json.loads(outf.read_text()); R={sl(b['canonical_name']):b for b in json.load(open('roster_final.json'))}
todo=[o for o,v in out.items() if o in R and not v.get('rating_checked')]; assert len(todo)<=81,len(todo)
a=spent(); n=0; fails=[]
for o in todo:
    if spent()+.04>STOP: print('STOP at cap'); break
    b,rec=R[o],out[o]
    try: p,how=PE.rating(cfg,key,{'place_id':b.get('place_id'),'_geoloc':{'lat':b['lat'],'lng':b['lng']},'canonical_name':b['canonical_name'],'address':b['address']})
    except Exception as e:
        fails.append((o,type(e).__name__))
        if len(fails)>=5: print('too many failures'); break
        continue
    n+=1; p=p or {}
    rec.update(rating_checked=time.strftime('%Y-%m-%d'),rating_match=how,place_id=p.get('id'),google_name=(p.get('displayName') or {}).get('text'),google_address=p.get('formattedAddress'),google_rating=p.get('rating'),google_rating_count=p.get('userRatingCount'),last81=True)
    outf.write_text(json.dumps(out,indent=1,ensure_ascii=False))
print('lookups',n,'failed',fails,'spent before/after',round(a,2),round(spent(),2))
for o in todo:
    r=out[o]
    if r.get('google_name') and (r.get('google_rating') or 'place_id' in r['rating_match']): print(o,'|',r['google_name'],'|',r.get('google_address'),'|',r['google_rating'],r['google_rating_count'],'|',r['rating_match'])
print('matched without rating',sum(bool(out[o].get('google_name')) and not out[o].get('google_rating') for o in todo),'no match',sum(not out[o].get('google_name') for o in todo))
