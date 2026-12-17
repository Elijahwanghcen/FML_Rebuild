import sys,glob,json,os
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, http_extractors as HX, listing_adapters_extra as X
P='cache/pages/'
def fake(u,d=0):
    h=u.split('//')[1].split('/')[0].replace('www.',''); s='_'.join(x for x in u.split('//')[1].split('/')[1:] if x)
    for f in (P+h+'/'+s,)+tuple(glob.glob(P+h+'/'+s.split('?')[0]+'*')):
        if os.path.exists(f): return open(f).read()
    raise RuntimeError('not cached '+u)
X._polite_fetch=fake
for s in sys.argv[1:]:
    b,u=(('arpm_floor_table',f'https://www.arpm.com/property/{s[2:]}/') if s.startswith('a:') else ('aptstore_catalog','https://www.apartmentstore.com/locations/state-college/?s_market=state-college'))
    try: r=HX.EXTRACTORS[b](u,{'post_name':s[2:]})
    except Exception as e: print(s,'ERR',e); continue
    print('##',s); [print('  ',x['unit_or_floorplan_label'][:44],'|',x['beds'],x['baths'],x['base_rent'],x['price_basis'],'|',x['availability'][:110],'|',(x.get('layout_image_url') or '')[-40:]) for x in r[:9]]
