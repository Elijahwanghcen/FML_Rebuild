"""One plain request per lead website -> cache/site_probe.json (status, title, platform markers, bytes)."""
import guard; guard.install()
import json,re,html,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import common
D=Path(__file__).parent; P=json.load(open(D/'cand_places.json')); R=json.load(open(D/'cand_rcp.json'))
BAD=re.compile(r'msu\.edu|marriott|hilton|hyatt|lcc\.edu|facebook|instagram|google\.|yelp|michigan\.gov|lansingmi|cityof',re.I)
KEEP=re.compile(r'apart|condo|townho|housing|realt|propert|manage|real_estate|lofts?|village|living|rent|co-?op|house|flats|square|place|commons|residen',re.I)
u={}
for x in P:
    w=x['website']
    if w and not BAD.search(w) and x['dist_m']<7000 and KEEP.search(' '.join([x['name'] or '',x['primary_type'] or '',w])): u.setdefault(w.split('?')[0],x['name'])
for x in R:
    w=x.get('landlord_website')
    if w and w.lower().startswith('http'): u.setdefault(w,x['name'])
MK=['sightmap.com','knock','rentcafe','securecafe','entrata','prospectportal','appfolio','apts247','apartments247','jonah','repli360','realpage','leaseleads','managebuilding','myresman','g5','wixsite','duda','rentvine','doorway','funnelleasing','engrain','rentmanager','application/ld+json']
def go(kv):
    w,n=kv
    if common.is_ils(w): return w,{'name':n,'st':'ils'}
    try:
        h=common.http_get(w,D/'cache'/'probe',timeout=25); t=re.search(r'<title[^>]*>([^<]*)',h,re.I)
        return w,{'name':n,'st':200,'len':len(h),'title':html.unescape(t[1]).strip()[:90] if t else '','mk':[m for m in MK if m in h.lower()]}
    except Exception as e: return w,{'name':n,'st':str(e)[:70]}
out=dict(ThreadPoolExecutor(6).map(go,u.items())); (D/'cache/site_probe.json').write_text(json.dumps(out,indent=1))
for w,v in sorted(out.items(),key=lambda x:str(x[1]['st'])): print(v['st'],'|',v['name'][:34],'|',w.split('//')[-1][:48],'|',v.get('title','')[:50],'|',','.join(v.get('mk',[])))
