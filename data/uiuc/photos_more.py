"""Second photo source for buildings with fewer than 3 photos after the eye check: the manager's own AppFolio listing pages (unit photos),
the RentCafe gallery files that carry the building's number, the Neves portal listing pages and own ProspectPortal. Appends to cache/photos_pool.json."""
import json,re,sys,subprocess,time,html
sys.path.insert(0,'../../aggregator')
import plan_images as PI, listing_adapters as LA, listing_adapters_extra as X
from urllib.parse import urljoin
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'
def get(u): time.sleep(1.2); return subprocess.run(['curl','-sL','-m','30','-A',UA,u],capture_output=True,text=True,errors='replace').stdout
import lxml.html
pool=json.load(open('cache/photos_pool.json')); cur=json.load(open('out/photos.json')); C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}
H={}; N={}
def put(o,srcs,page,title):
    v=pool.setdefault(o,{'cover':None,'gallery':[],'candidates':0}); have={g['src'] for g in v['gallery']}; n=0
    for s in srcs:
        if n>=7 or s in have: continue
        g=PI.image_gate(s)
        if not g.get('ok') or g['verdict']!='photo_like' or g['w']<500 or g['h']<300 or not .62<=g['w']/g['h']<=3.2: continue
        v['gallery'].append({'src':g['final_url'],'title':title,'source_page':page,'w':g['w'],'h':g['h']}); n+=1
    v['cover']=v['cover'] or (v['gallery'][0]['src'] if v['gallery'] else None); N[o]=n
for o,p in C.items():
    if len(cur[o]['gallery'])>=3 or p['backend']!='appfolio_plan_ads': continue
    u=p['url']; H.setdefault(u,None); H[u]=H[u] or lxml.html.fromstring(get(u)); q=p['params']; L=[]
    for c in H[u].xpath("//div[contains(concat(' ',@class,' '),' listing-item ')]"):
        a=' '.join(''.join(c.xpath(".//*[contains(@class,'js-listing-address')]//text()")).split())
        if a and X._addr_matches(a,q.get('address_match')) and (not q.get('city') or q['city'].lower() in a.lower()): L+=c.xpath(".//a[contains(@href,'/listings/detail/')]/@href")[:1]
    for d in list(dict.fromkeys(L))[:1]:
        d=urljoin(u,d); put(o,list(dict.fromkeys(re.findall(r'https://images\.cdn\.appfolio\.com/[^"\' )]+/large\.\w+',get(d)))),d,'Apartment (manager listing photo)')
for o,n in {'skyline-tower':'519','skyline-west':'509','112-e-green-st':'112','406-e-green-st':'406','408-e-green-st':'408'}.items():
    import glob
    t=' '.join(open(f,errors='replace').read() for f in glob.glob(f'raw/{o}/*.html')); S=dict.fromkeys(m for m in re.findall(r'/s3/2/\d+/[^"\' )?&]+\.(?:jpe?g|webp|png)',t) if re.search(r'(^|\D)'+n+r'(\D|$)',m.rsplit('/',1)[-1]))
    put(o,['https://resource.rentcafe.com/image/upload/q_auto,f_auto,c_limit,w_1600'+s for s in S],C[o]['url'],'Building photo')
b='https://nevesgroup.managebuilding.com'; h=get(b+'/Resident/public/rentals')
for o,rx in {'the-courtyard-on-randolph':r'71[357] S\.? Randolph','306-w-hill-st':r'306 W\.? Hill','2006-2008-vawter-st':r'200[68] (N\.? )?Vawter','511-w-oregon-ave':r'511 W\.? Oregon'}.items():
    i=re.search(rx,h); L=re.findall(r'/Resident/public/rentals/\d+',h[max(0,(i.start() if i else 0)-2500):(i.start() if i else 0)+300]) if i else []
    for d in L[-1:]:
        t=html.unescape(get(b+d)); ok=re.search(rx,t); put(o,list(dict.fromkeys(urljoin(b,x) for x in re.findall(r'(?:src|href|data-src)="([^"]*(?:[Ii]mage|[Pp]hoto|\.jpe?g)[^"]*)"',t))) if ok else [],b+d,'Apartment (manager listing photo)')
t=get('https://yugochampaignsouth3rdlofts.prospectportal.com/champaign/yugo-champaign-south-3rd-lofts/photos/')
put('yugo-champaign-south-3rd-lofts',list(dict.fromkeys(x for x in re.findall(r'https?://[^"\' )]+\.(?:jpe?g|webp)',t))),'https://yugochampaignsouth3rdlofts.prospectportal.com/champaign/yugo-champaign-south-3rd-lofts/photos/','Building photo')
json.dump(pool,open('cache/photos_pool.json','w'),indent=1); print(len(N),'tried',sum(v>0 for v in N.values()),'gained; zero:',[k for k,v in N.items() if not v])
