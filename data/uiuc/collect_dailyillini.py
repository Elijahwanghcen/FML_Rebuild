"""Daily Illini housing search (housing.dailyillini.com): student-paper directory. LEAD LIST ONLY: name, address, pin, manager filter."""
import re,json,sys,html
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from common import haversine_m
from pathlib import Path
D=Path(__file__).parent; c=D/'cache/di'
rows={}
def eat(h,mgr=None):
    n=0
    for m in re.finditer(r'"lat":\s*([-\d.]+),\s*"lon":\s*([-\d.]+),.*?encodeURIComponent\(\'(.*?)\'\)',h,re.S):
        la,lo,b=m.groups(); a=re.search(r'href="([^"]+)">(.*?)</a>',b,re.S)
        if not a: continue
        st=re.search(r'street-address">(.*?)</div>',b,re.S); ci=re.search(r'locality">(.*?)</span>',b)
        r=rows.setdefault(a.group(1),{"name":html.unescape(a.group(2)).strip(),"street":html.unescape(re.sub(r'<br ?/?>',' ',st.group(1))).strip() if st else None,"city":ci.group(1).strip() if ci else None,"lat":float(la),"lng":float(lo),"url":a.group(1),"manager":None}); n+=1
        if mgr: r["manager"]=mgr
    return n
B="https://housing.dailyillini.com/housing"
h=fetch_html(B,c); tot=eat(h)
opts=re.findall(r'<option[^>]*value="([^"]+)"[^>]*>\s*([^<]+?)\s*</option>',h)
for p in range(2,40):
    x=fetch_html(f"{B}?page={p}",c) or ''; k=len(rows); n=eat(x); print(p,n,len(rows)-k)
    if not n or (len(rows)==k and p>14): break
(D/'cache/di_rows.json').write_text(json.dumps(list(rows.values()),indent=1)); print(len(rows)); print(opts[:15])
