import sys,re,json,concurrent.futures as cf
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from common import campus
from webtext import fetch_html,to_text,links
from urllib.parse import urlparse
from collections import Counter
cfg=campus('uiuc'); d=cfg['dir']/'cache/pmprobe'
PL=["appfolio.com","managebuilding","entrata","prospectportal","rentcafe","securecafe","rentmanager","propertyware","showmojo","tenantturner","buildium","yardi","sightmap","knock","resman","doorloop","rentvine","innago","wp-json","wixstatic","squarespace","duda","webflow","rentpress","leaselabs","g5","turbotenant","rentredi","zillow","jd-fp","repli360"]
def f(u):
    h=fetch_html(u,d) or ''
    r=f"{urlparse(u).scheme}://{urlparse(u).netloc}"
    sm=''.join(fetch_html(r+x,d,render='never') or '' for x in('/sitemap.xml','/sitemap_index.xml','/wp-sitemap.xml'))
    locs=re.findall(r'<loc>\s*([^<\s]+)',sm)
    subs=[x for x in locs if x.endswith('.xml')]
    for s in subs[:8]: locs+=re.findall(r'<loc>\s*([^<\s]+)',fetch_html(s,d,render='never') or '')
    c=Counter('/'.join(urlparse(x).path.split('/')[:2]) for x in locs if not x.endswith('.xml'))
    t=re.search(r'<title[^>]*>(.*?)</title>',h,re.S)
    return u,len(h),(t.group(1).strip()[:70] if t else ''),[p for p in PL if p in h],len(locs),c.most_common(6),[x for x,_ in links(h,u)][:400]
res={}
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(f,cfg['extra_pm_sites']):
        res[r[0]]=r; print(*r[:6],sep=' | ')
json.dump(res,open(cfg['dir']/'cache/pmprobe.json','w'))
