"""PLAYBOOK Part 2 5b ladder for buildings with <3 kept photos: live own-site pages (plain, then render), every way a page carries an image; manager unit listings for the rest."""
import sys,json,re,html as H; sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA, building_photos as BP, unpriced as X
from common import is_ils
from urllib.parse import urljoin,urlparse
from concurrent.futures import ThreadPoolExecutor
PI=BP.PI; P=json.load(open('out/photos.json')); R2=json.load(open('photos_round2.json')); RM=json.load(open('photos_removed.json')); bad={u for v in RM.values() for u in v}
LOC=re.compile(r'gatorrentals|swamprentals'); IMG=re.compile(r'(?:https?:)?(?://|/|\.\./)?[^\s"\'()<>\\,]+?\.(?:jpe?g|png|webp)(?:\?[^\s"\'()<>\\,]*)?',re.I)
SKIP=re.compile(r'logo|icon|favicon|badge|sprite|floor-?_?plan|floorplan|[-_/]fp[-_]|\dx\d|\bmap|equal|housing-?opp|avatar|placeholder|banner|_thumb|flag|award',re.I)
def fetch(u,r):
    try: return LA._rendered(u) if r else LA.HX.fetch(u)
    except Exception: return ''
def imgs(h,base):
    h=H.unescape(h).replace('\\/','/'); o=[]
    for m in IMG.finditer(h):
        u=urljoin(base,m.group(0)); f=u.split('?')[0].rsplit('/',1)[-1]
        if u.startswith('http') and not SKIP.search(f) and not BP.NOT_PLACE.search(f) and u not in bad and not is_ils(u): o.append(u)
    for m in re.finditer(r'https?://(?:[\w.-]*cloudinary|images\.squarespace|static\.wixstatic|images\.cdn\.appfolio|capi\.myleasestar)[^\s"\'()<>\\,]+',h):
        if not SKIP.search(m.group(0)): o.append(m.group(0))
    best={}
    for u in dict.fromkeys(o):
        k=re.sub(r'[-_]?\d{2,4}x\d{2,4}(?=\.\w+$)|\?.*$','',u); best.setdefault(k,u)
    return list(best.values())
def pages(b,s,r):
    w=b.get('website') or ''; c=(X.C.get(s) or {}).get('url') or ''; seed=[u for u in (w,c) if u and not is_ils(u) and not LOC.search(u) and 'appfolio' not in u]; out=[]; done=set()
    for u in seed[:2]:
        h=fetch(u,r); done.add(u); out.append((u,h)); host=urlparse(u).netloc.split('.')[-2:] 
        L=[urljoin(u,x) for x in re.findall(r'href=["\']([^"\'#]+)',h) if re.search(r'galler|photo|amenit|interior|tour|apartment-features|community',x,re.I)]
        for l in [x for x in dict.fromkeys(L) if urlparse(x).netloc.split('.')[-2:]==host and x not in done and not re.search(r'\.(jpg|png|webp|pdf|css|js)',x,re.I)][:4]: done.add(l); out.append((l,fetch(l,r)))
    return out
def gate(c,have,cap=8):
    got=[]; sizes=set()
    for src,pg in c[:45]:
        if len(got)>=cap: break
        if src in have: continue
        try: g=PI.image_gate(src)
        except Exception: continue
        if not g.get('ok') or g['verdict']!='photo_like': continue
        w,h=g['w'],g['h']; k=(w,h,g.get('border_uniformity'))
        if w<BP.MIN_W or h<BP.MIN_H or not 1/1.6<=w/h<=3.2 or k in sizes: continue
        sizes.add(k); got.append({'src':re.sub('^http://','https://',g['final_url']),'title':'','source_page':pg,'w':w,'h':h})
    return got
AF={}
def feed(u):
    if u not in AF: AF[u]=fetch(u,0)
    return AF[u]
def appfolio(s):
    c=X.C.get(s) or {}; src=(c.get('params') or {}).get('sources') or [c]; out=[]; keys={m.group(0).lower() for x in X.by.get(s,[]) for m in [re.match(r'\d+ [NSEW]{1,2}\.? \d+\w*',str(x.get('name') or ''))] if m}
    for q in src:
        u=q.get('url') or ''
        if 'appfolio' not in u or not keys: continue
        for blk in re.split(r'(?=<div class="listing-item result)',feed(u))[1:]:
            t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',blk)).lower()
            if not any(k in t for k in keys): continue
            d=re.search(r'href="(/listings/detail/[^"]+)"',blk)
            if d: g=urljoin(u,d.group(1)); out+=[(re.sub(r'/(medium|small)\.','/large.',i),g) for i in imgs(fetch(g,0),g) if 'appfolio' in i][:12]
            if len(out)>24: return out
    return out
RC=re.compile(r'https://resource\.rentcafe\.com/image/upload/[^"\'\s<>)]+?\.(?:jpe?g|png|webp)',re.I)
def rentcafe(s):
    o={}
    for f in ('gallery','gallery2','amenities','home'):
        try: h=H.unescape(open(f'raw/{s}/{f}.html',errors='replace').read())
        except OSError: continue
        for u in RC.findall(h):
            k=re.sub(r'.*?/upload/(?:[^/]*[,_][^/]*/)?','',u)
            if not SKIP.search(u.rsplit('/',1)[-1]): o.setdefault(k,('https://resource.rentcafe.com/image/upload/q_auto,f_auto,c_limit,w_1200/'+k,X_url(s)))
    return list(o.values())
def X_url(s): return (X.C.get(s) or {}).get('url','')
def one(b):
    s=X.slugify(b['canonical_name']); have={x['src'] for x in (P.get(s) or {}).get('gallery') or []}|{x['src'] for x in R2.get(s,[])}; got=[]
    try:
        for r in (0,1):
            c=[(i,u) for u,h in pages(b,s,r) for i in imgs(h,u)]; got=gate(c,have)
            if len(have)+len(got)>=3 or not (b.get('website') or ''): break
        if len(have)+len(got)<3: got+=gate(rentcafe(s),have,10)
        if len(have)+len(got)<3: got+=gate(appfolio(s),have,6)
    except Exception as e: print('ERR',s,str(e)[:80],flush=True)
    print(s[:36],len(have),'+',len(got),flush=True); return s,got
N=set(json.load(open('cache/newlive.json'))); S=[b for b in X.R if X.slugify(b['canonical_name']) in N]
with ThreadPoolExecutor(2) as ex: R=dict(ex.map(one,S))
json.dump({s:v for s,v in R.items() if v},open('photos_new.json','w'),indent=1); print('DONE',len(S),'short',sum(bool(v) for v in R.values()),'with new',sum(map(len,R.values())))
