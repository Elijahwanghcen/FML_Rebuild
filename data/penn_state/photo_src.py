"""Extra photo sources: detail pages of the managers' AppFolio portals (one or two open units per building). -> raw/<slug>/gallery_af.html + meta pages"""
import json,re,html,subprocess,time,sys
sys.path.insert(0,'../../aggregator')
C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}; P=json.load(open('out/photos.json')); B={b['objectID']:b for b in json.load(open('out/buildings.json'))}
N=lambda s:re.sub(r'\s+',' ',re.sub(r'[.,#]',' ',s.lower().replace('west ','w ').replace('east ','e ').replace('south ','s ').replace('north ','n ').replace('avenue','ave').replace('street','st').replace('lane','ln'))).strip()
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'
for o,b in B.items():
    if b['publish_hold'] or len(P.get(o,{}).get('gallery',[]))>=3: continue
    t=json.dumps(C.get(o,{})); m=re.search(r'https://([a-z]+)\.appfolio\.com/listings',t)
    if not m: continue
    a=[x for x in re.findall(r'"address_match": (\[[^\]]*\])',t)]; a=[N(y) for x in a for y in json.loads(x)]
    h=open(f'cache/af_{m[1]}.html').read(); got=[]
    for c in re.split(r'(?=<div class="listing-item result)',h)[1:]:
        ad=re.search(r'js-listing-address[^>]*>\s*([^<]+)',c); d=re.search(r'href="(/listings/detail/[^"]+)"',c)
        if ad and d and any(N(html.unescape(ad[1])).startswith(x) or x in N(html.unescape(ad[1])) for x in a): got.append(f'https://{m[1]}.appfolio.com'+d[1])
    im=[]
    for u in got[:2]:
        x=subprocess.run(['curl','-sL','-m','40','-A',UA,u],capture_output=True,text=True).stdout; time.sleep(2)
        for i in re.findall(r'https://images\.cdn\.appfolio\.com/[^"\' )]+?/(?:original|large|medium)\.(?:jpe?g|png)',x):
            i=re.sub(r'/(medium|original)\.',r'/large.',i)
            if i not in im: im.append(i)
    print(o,len(got),len(im))
    if im:
        import os; os.makedirs('raw/'+o,exist_ok=True); open(f'raw/{o}/gallery_af.html','w').write('<html><body>'+''.join(f'<img src="{i}" alt="">' for i in im[:14])+'</body></html>')
        mp=f'raw/{o}/meta.json'; M=json.load(open(mp)) if os.path.exists(mp) else {'slug':o,'pages':{}}; M['pages']['gallery_af']=got[0]; json.dump(M,open(mp,'w'),indent=1)
