"""After building_photos.py --max 9: drop repeats (same shot, other size) inside a building and photos that belong to another building
(JSM and Bailey pages append neighbours; managers reuse staged shots), then cap at 5. DROP = removed by eye, KEEP_FIRST = only the page's own photo."""
import re as _re
_s=open('photos_run.py').read(); exec(_s[:_s.index("if '--count'")])   # cached copies and per-host spacing
import json,io,os,hashlib,urllib.request,collections
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
DROP=json.load(open('cache/photo_drop.json')) if os.path.exists('cache/photo_drop.json') else {}   # {objectID: [url,...] or "all"}
src='cache/photos_pool.json'; P=json.load(open(src)); UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'
R={__import__('re').sub(r'[^a-z0-9]+','-',b['canonical_name'].lower()).strip('-'):b for b in json.load(open('roster_final.json'))}
P={k:v for k,v in P.items() if k in R}
def h(u):
    p='photo_check/t_'+hashlib.sha1(u.encode()).hexdigest()[:16]+'.jpg'
    if not os.path.exists(p):
        try: im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=30).read())).convert('RGB'); im.thumbnail((300,200)); im.save(p,quality=80)
        except Exception: return None
    g=Image.open(p).convert('L').resize((9,8)); d=list(g.getdata()); return sum((d[r*9+c]>d[r*9+c+1])<<(r*8+c) for r in range(8) for c in range(8))
L=list({g['src'] for v in P.values() for g in v['gallery']})
with ThreadPoolExecutor(4) as ex: H=dict(zip(L,ex.map(h,L)))
near=lambda a,b,n:a is not None and b is not None and bin(a^b).count('1')<=n
pos=[(H[g['src']],i,k) for k,v in P.items() for i,g in enumerate(v['gallery'])]
c=collections.Counter(); out={}
for k,v in P.items():
    G=[]; dr=DROP.get(k,[])
    own=lambda g:R[k].get('website') 
    for i,g in enumerate(v['gallery']):
        if dr=='all' or g['src'] in dr: c['eye']+=1; continue
        x=H[g['src']]
        if x is None: c['unreadable']+=1; continue
        if any(near(x,H[q['src']],6) for q in G): c['repeat']+=1; continue
        o=[(j,k2) for y,j,k2 in pos if k2!=k and near(x,y,3)]
        if o:
            if min(o)[0]<i or (i>0 and min(o)[0]==i): c['other building']+=1; continue
            if i==0 and min(o)[0]==0: g=dict(g,shared_with=sorted({k2 for j,k2 in o if j==0})[:4]); c['cover shared']+=1
        G.append(g)
    sh=[g for g in G if g.get('shared_with')]
    if len(G)>len(sh): G=[g for g in G if not g.get('shared_with')]
    G=G[:5]; cov=v['cover'] if v['cover'] in [g['src'] for g in G] else (G[0]['src'] if G else None)
    if G and cov!=G[0]['src']: G.sort(key=lambda g:g['src']!=cov)
    out[k]={**v,'cover':cov,'gallery':G}
for k in R: out.setdefault(k,{'cover':None,'gallery':[],'candidates':0})
json.dump(out,open('out/photos.json','w'),indent=1); n=collections.Counter(min(len(v['gallery']),5) for v in out.values()); print(dict(c),'photos per building',sorted(n.items()))
