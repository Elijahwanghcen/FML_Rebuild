"""raw/<slug>/home.html for buildings whose page sits on a manager's portfolio site: one page per building, no site-wide crawl
(enrich_site would follow the manager's nav to pages about every building). Own-domain sites go through enrich_site as usual."""
import json,os,re,sys
sys.path.insert(0,'../../aggregator')
from enrich_site import slugify,fingerprint,alive
from webtext import fetch_html,to_text
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
PORT={'www.greenstrealty.com','ugroupcu.com','www.smilestudentliving.com','jsmliving.com','ramshaw.com','www.roland-realty.com','www.tltproperties.com','www.jsjmanagement.com','www.roysebrinkmeyer.com','www.moissonproperties.net','wamplerapartments.com','bankierapartments.com','www.mhmproperties.com','baileyapartments.com','www.weinercompanies.com','www.cpm-apts.com','tricountymg.com','www.tricountymg.com','www.nevesgroup.com','nevesgroup.com','cmtapartments.com','www.fairlawncu.com','www.colony-property.com','rdi.properties','www.rentchampaignurbana.com','www.champaign-apartments.net','www.pacificmgt.net'}
GENERIC=re.compile(r'(fairlawncu\.com/Residential|/availability$|management\.com/$|rental-search$|ramshaw\.com/$|/communities\.html$|/properties$|m2regroup\.com/$|rentchampaignurbana\.com/(?:availability)?$|pacificmgt\.net/$|bankierapartments\.com/$)')
R=json.load(open('roster_final.json'))
def go(b):
    u=b.get('website')
    if not u or urlparse(u).netloc not in PORT: return 'own'
    s=slugify(b['canonical_name']); d=f'raw/{s}'; os.makedirs(d,exist_ok=True)
    if GENERIC.search(u): 
        json.dump(dict(slug=s,seed=u,pages={},platforms=[],status='manager_home_only'),open(d+'/meta.json','w'),indent=1); return 'generic'
    h=fetch_html(u,f'cache/site/{s}') or ''
    if not alive(h,u): json.dump(dict(slug=s,seed=u,pages={},platforms=[],status='blocked_or_empty'),open(d+'/meta.json','w'),indent=1); return 'dead '+u
    open(d+'/home.html','w').write(h); json.dump(dict(slug=s,seed=u,pages={'home':u},platforms=fingerprint(h),status='ok',seed_rule='manager_building_page'),open(d+'/meta.json','w'),indent=1); return 'ok'
from collections import Counter
with ThreadPoolExecutor(4) as ex: r=list(ex.map(go,R))
print(Counter(x if not x.startswith('dead') else 'dead' for x in r)); print([x for x in r if x.startswith('dead')][:20])
json.dump([b for b,x in zip(R,r) if x=='own'],open('cache/roster_own.json','w'))
