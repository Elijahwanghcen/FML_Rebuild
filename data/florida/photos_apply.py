import json,hashlib,pathlib,unpriced as X
from PIL import Image
P=json.load(open('out/photos.json')); V=json.load(open('photo_review2.json')); I=json.load(open('sheets/photos2/index.json')); C=json.load(open('photos_cand.json')); T=pathlib.Path('cache/thumbs')
def ph(u):
    f=T/(hashlib.sha1(u.encode()).hexdigest()[:20]+'.jpg')
    if not f.exists(): return None
    v=list(Image.open(f).convert('L').resize((9,8)).getdata()); return [v[r*9+c]>v[r*9+c+1] for r in range(8) for c in range(8)]
def near(a,b): return a and b and sum(x!=y for x,y in zip(a,b))<=8
add=dup=0
for s,K in V['keep'].items():
    if s=='pinewood-ii': K=[k for k in K if k not in V.get('unsure',{})]
    g=(P.get(s) or {}).get('gallery') or []; h=[ph(x['src']) for x in g]; info={x['src']:x for x in C.get(s,[])}
    for k in K:
        if len(g)>=5 or I[k]['slug']!=s: continue
        x=info.get(I[k]['src']); p=ph(I[k]['src'])
        if not x: continue
        if any(near(p,q) for q in h): dup+=1; continue
        x=dict(x,title=x.get('title') or f"{next(b['canonical_name'] for b in X.R if X.slugify(b['canonical_name'])==s)} photo"); g.append(x); h.append(p); add+=1
    if not g: continue
    c=V.get('cover',{}).get(s); c=I[c]['src'] if c in I else None; old=(P.get(s) or {}).get('cover')
    P[s]={**(P.get(s) or {}),'gallery':g,'cover':c if c in [x['src'] for x in g] else old if old in [x['src'] for x in g] else g[0]['src'],'check_by_eye':False}
seen={}
for s,v in P.items():
    v['check_by_eye']=False
    for x in v['gallery']: seen.setdefault(x['src'],[]).append(s)
print('added',add,'near-duplicates skipped',dup,'same url on two buildings',[(k[-40:],v) for k,v in seen.items() if len(v)>1][:8])
json.dump(P,open('out/photos.json','w'),indent=1)
H=set(json.load(open('held.json'))); L=[X.slugify(b['canonical_name']) for b in X.R if b['canonical_name'] not in H]; n={s:len((P.get(s) or {}).get('gallery') or []) for s in L}
print('live',len(L),'3+',sum(x>=3 for x in n.values()),'1-2',sum(0<x<3 for x in n.values()),'0',sum(x==0 for x in n.values())); print([(s,x) for s,x in n.items() if x<3])
