import json,re,sys,html
sys.path.insert(0,'../../aggregator')
from webtext import fetch_html
from urllib.parse import urljoin
import plan_images as PI
R={re.sub(r'[^a-z0-9]+','-',b['canonical_name'].lower()).strip('-'):b for b in json.load(open('roster_final.json'))}
pool=json.load(open('cache/photos_pool.json')); NO=re.compile(r'logo|icon|map|floor|plan|badge|award|sprite|sitecore_stub',re.I)
for o,ps in {'illini-tower':['','/photos','/gallery'],'the-forge-on-lincoln':['','/photos','/gallery'],'the-foundry':['','/photos','/gallery'],'parkside-apartments':['','/gallery','/photos'],'stone-ridge-square-apartments':['','/gallery'],'presby-hall':['','/gallery','/photos'],'yugo-champaign-south-3rd-lofts':[''],'vinewood-apartments':['','/gallery'],'the-courtyard-on-randolph':[],'woodcrest-apartments':['']}.items():
    w=(R[o].get('website') or '').rstrip('/'); S={}
    for p in ps:
        try: t=html.unescape(fetch_html(w+p,'cache/peek',render='auto')).replace('\\/','/').replace('\\u002F','/')
        except Exception as e: print(o,p,str(e)[:60]); continue
        for m in re.findall(r'(?:https?:)?//[^"\'\s)<>\\]+?\.(?:jpe?g|webp|png)(?:\?[^"\'\s)<>\\]*)?|(?<=["\'(])/[^"\'\s)<>\\]+?\.(?:jpe?g|webp)',t):
            u=urljoin(w+'/',m)
            if not NO.search(u.split('?')[0].rsplit('/',1)[-1]): S.setdefault(re.sub(r'[-_]?\d{2,4}x\d{2,4}(?=\.\w+$)|\?.*$','',u),(u,w+p))
    v=pool.setdefault(o,{'cover':None,'gallery':[],'candidates':0}); n=0; have={g['src'] for g in v['gallery']}
    for u,pg in list(S.values())[:40]:
        if n>=7: break
        g=PI.image_gate(u)
        if u in have or not g.get('ok') or g['verdict']!='photo_like' or g['w']<500 or g['h']<300 or not .62<=g['w']/g['h']<=3.2: continue
        v['gallery'].append({'src':g['final_url'],'title':'Building photo','source_page':pg,'w':g['w'],'h':g['h']}); n+=1
    print(o,w[:50],len(S),n,flush=True)
json.dump(pool,open('cache/photos_pool.json','w'),indent=1)
