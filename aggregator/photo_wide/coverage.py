# photo coverage: buildings (not held) with 5+ non-layout photos, plus the under-5 list. Run from ~/FML_rebuild:
#   CAMPUSES="slug1 slug2" python3 aggregator/photo_wide/coverage.py
import json,re,sys,collections
import os; sys.path.insert(0,'aggregator'); from photo_wide_pick import norm
LAY=re.compile(r'floor[-_ +%20]*plan|floorplan|site[-_ ]?plan|site[-_ ]?map|\blayout|blueprint|[-_/ ]fp[-_ \d]|[-_]2d[-_.]|[-_]3d[-_.]|unit[-_ ]?plan|bed[-_ ]?\d?[-_ ]?bath[-_ ]?plan|\blogo',re.I)
C=(os.environ.get('CAMPUSES') or 'florida uiuc minnesota purdue fiu washington nyu penn_state michigan_state').split()
P=os.environ.get('PHOTO_WIDE_DIR','data/_orchestration/photo_wide')+'/'
sv={e['campus']+'/'+e['id'] for e in json.load(open(P+'queue_redo2_sitevisit.json'))} if os.path.exists(P+'queue_redo2_sitevisit.json') else set()
T=collections.Counter(); under=[]
for c in C:
    d=json.load(open(f'data/{c}/out/photos.json')); B=[b for b in json.load(open(f'data/{c}/out/buildings.json')) if not b.get('publish_hold')]
    lpf=f'data/{c}/private/photos_listing_pile.json'; lp=json.load(open(lpf))['buildings'] if os.path.exists(lpf) else {}
    lo={}
    import os
    for b in B:
        oid=b['objectID']; g=(d.get(oid) or {}).get('gallery') or []
        k={norm(i['src']) for i in g if not (LAY.search(i['src'].split('/',3)[-1]) or LAY.search(i.get('title') or ''))}
        k2=k|{norm(i['src']) for i in lp.get(oid,[]) if not LAY.search(i['src'])}
        loc=os.path.isdir(f'data/{c}/local_photos/{oid}')
        T['n']+=1; T['5']+=len(k)>=5; T['5L']+=len(k2)>=5
        if len(k)<5: under.append(dict(campus=c,id=oid,name=b['canonical_name'],n=len(k),with_listing=len(k2),site=b.get('website_url') or '',sitevisit=(c+'/'+oid) in sv,local=loc))
print(f"now {T['5']}/{T['n']} ({100*T['5']/T['n']:.1f}%)   if listing pile approved {T['5L']}/{T['n']} ({100*T['5L']/T['n']:.1f}%)")
json.dump(under,open(P+'under5_now.json','w'),indent=1)
u=under
print('under5',len(u),'| fixed by listing pile',sum(x['with_listing']>=5 for x in u),'| have local off-limits photos',sum(x['local'] for x in u))
rest=[x for x in u if x['with_listing']<5]
print('still under even w/ listing:',len(rest),'| with website',sum(bool(x['site']) for x in rest),'| in sitevisit queue',sum(x['sitevisit'] for x in rest))
print(collections.Counter(x['campus'] for x in rest))
