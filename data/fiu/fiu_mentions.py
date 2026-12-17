"""Does a building's OWN site mention FIU? (student evidence for buildings 4.5-8.5 km out). Read-only plain fetches."""
import sys,json,re
from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'aggregator'))
import webtext
from common import is_ils,haversine_m
C=(25.7565,-80.3735); cache=R/'data/fiu/cache/fiu_mentions'; cache.mkdir(exist_ok=True)
RX=re.compile(r'\bFIU\b|Florida International Univ',re.I)
rows=json.load(open(R/'data/fiu/cand_places.json')); rows=rows if isinstance(rows,list) else list(rows.values())
seen={}
for r in rows:
    u=r.get('url') or r.get('website') or ''
    if not u.startswith('http') or is_ils(u) or 'cyou' in u: continue
    d=haversine_m(*C,r['lat'],r['lng'])
    if 4500<d<8600: seen.setdefault(u.split('?')[0],(r['name'],round(d),r.get('address')))
def one(it):
    u,(n,d,a)=it; hits=[]; size=0
    try:
        h=webtext.fetch_html(u,cache) or ''; size=len(h)
        links=[urljoin(u,x) for x in re.findall(r'href=["\']([^"\'#]+)',h) if re.search(r'neighborhood|location|area|map|about|student',x,re.I)]
        for p in [u]+list(dict.fromkeys(links))[:4]:
            if re.search(r'\.(css|js|png|jpe?g|svg|pdf|xml)(\?|$)',p) or 'google' in p: continue
            t=webtext.to_text(webtext.fetch_html(p,cache) or '',p,limit=200000)
            m=RX.search(t)
            if m: hits.append((p,' '.join(t[max(0,m.start()-60):m.end()+40].split())))
    except Exception as e: return dict(name=n,dist=d,address=a,url=u,size=size,error=str(e)[:80],hits=hits)
    return dict(name=n,dist=d,address=a,url=u,size=size,hits=hits)
with ThreadPoolExecutor(6) as ex: out=sorted(ex.map(one,seen.items()),key=lambda r:r['dist'])
json.dump(out,open(R/'data/fiu/fiu_mentions.json','w'),indent=1)
print(len(out))
for r in out: print(r['dist'],r['name'],'|',r['url'][:60],r['size'],'|',(r['hits'][0][1][:110] if r['hits'] else '-'),r.get('error',''))
