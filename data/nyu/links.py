"""links.py URL [regex] : unique (text -> href) on the cached page"""
import sys,re,html;sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from urllib.parse import urljoin
u=sys.argv[1];rx=re.compile(sys.argv[2] if len(sys.argv)>2 else '.',re.I)
h=fetch_html(u,'/Users/elijahwangchen/FML_rebuild/data/nyu/cache/pages') or '';seen={}
for m in re.finditer(r'(?is)<a\b([^>]*)>(.*?)</a>',h):
    q=re.search(r'href=["\']([^"\']+)',m[1])
    if not q: continue
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',m[2]))).strip()[:90]
    try: x=urljoin(u,q[1])
    except Exception: continue
    if rx.search(x+' '+t) and (x not in seen or len(t)>len(seen[x])): seen[x]=t
for x,t in seen.items(): print(t,'->',x.replace('https://',''))
