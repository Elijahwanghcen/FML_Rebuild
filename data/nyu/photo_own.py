"""photo_own.py: photos the standard candidate finder misses (thumbnail.aspx, sanity, srcset, CSS backgrounds), from the rendered page saved by photo_fix.py."""
import json,re,sys,collections,glob
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../../aggregator'); import plan_images as PI, building_photos as BP
P=json.load(open('out/photos.json')); B={b['objectID']:b for b in json.load(open('out/buildings.json'))}
def ims(o):
    out={}
    for st in ('gallery_r','gallery_s'):
        try: h=open(f'raw/{o}/{st}.html',errors='replace').read()
        except OSError: continue
        base=json.load(open(f'raw/{o}/meta.json'))['pages'][st]
        if 'newportrentals' in base and st=='gallery_s': continue
        for x in re.findall(r'(?:src|srcset|data-src|data-srcset|data-lazy|href)="([^"]+?\.(?:jpe?g|png|webp|avif)[^"]*)"',h,re.I)+re.findall(r'url\((?:&quot;|["\'])?([^)"\']+?\.(?:jpe?g|png|webp))',h,re.I):
            x=x.replace('&amp;','&').replace('&quot;','')
            if re.search(r'\s\d+w',x): x=x.split(',')[-1].strip().split(' ')[0]
            m=re.search(r'(https://sxxweb7cdn.cachefly.net)/img/thumbnail.aspx\?(?:.*&)?p=([^&]+)',x)
            if m: x=m[1]+'/img/thumbnail.aspx?p='+m[2]+'&w=1440&h=1080&q=71'; k=m[2]
            elif 'cdn.sanity.io' in x: k=x.split('?')[0]; x=k+'?w=1600&auto=format'
            else: k=re.sub(r'\.\d+x\d+(?=\.\w+$)|\?.*$','',x)
            f=k.rsplit('/',1)[-1]
            if PI.STRONG.search(f) or BP.NOT_PLACE.search(f) or re.search(r'logo|icon|favicon|blank|fb-img|twitter|\d+x\d+\.png',f,re.I): continue
            out.setdefault(k,(urljoin(base,x),base))
    return out
T=[o for o,b in B.items() if not b.get('publish_hold') and len(P[o]['gallery'])<3 and glob.glob(f'raw/{o}/gallery_r.html') and 'iconrealty' not in (b['website_url'] or '')]
I={o:ims(o) for o in T}; N=collections.Counter(k for v in I.values() for k in v)
def one(o):
    got=list(P[o]['gallery']); s={g['src'] for g in got}; sz={(g['w'],g['h']) for g in got if 'newport' not in o}
    for k,(u,pg) in list(I[o].items())[:30]:
        if N[k]>1 or len(got)>=5 or u in s: continue
        g=PI.image_gate(u)
        if g.get('verdict')!='photo_like' or g['w']<BP.MIN_W or g['h']<BP.MIN_H or not .62<=g['w']/g['h']<=3.2: continue
        q=(g['w'],g['h'],g.get('border_uniformity'))
        if q in sz: continue
        sz.add(q); got.append({'src':g['final_url'],'title':BP.caption('',k,B[o]['canonical_name']),'source_page':pg,'w':g['w'],'h':g['h']})
    return o,got
with ThreadPoolExecutor(4) as ex:
    for o,g in ex.map(one,T):
        print(o,len(P[o]['gallery']),'->',len(g),'of',len(I[o])); P[o]['gallery']=g; P[o]['cover']=P[o]['cover'] or (g[0]['src'] if g else None)
json.dump(P,open('out/photos.json','w'),indent=1)
