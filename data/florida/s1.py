import sys,re,json,math; sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA, unpriced as X
from webtext import to_text
def hv(a,b,c,d):
    p=math.pi/180; return 12742*math.asin(math.sqrt(math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2))
print('near Hull 3477:',sorted([(round(hv(29.6357,-82.3735,b['lat'],b['lng']),2),b['canonical_name'],b['address'][:32]) for b in X.R])[:6])
for q in ('hull','hickory hills','magnolia manor','tower oaks','seasons at','deerwood','bel air','pine ridge','oak village','porter','celebration','cedar ridge','sugarfoot','gathering','campus circle','starka','creekwood'):
    print(q,[(b['canonical_name'],b['address'][:30],bool(b.get('publish_hold')),len(X.by[X.slugify(b['canonical_name'])])) for b in X.R if q in (b['canonical_name']+b['address']+' '.join(b.get('aliases') or [])).lower()][:4])
def g(u,pat=None,n=200):
    try: h=LA.HX.fetch(u)
    except Exception as e: print('ERR',u,str(e)[:60]); return ''
    t=re.sub(r'\s+',' ',to_text(h,keep_links=False)); print(u,len(t),t[:n],sorted(set(re.findall(r'\$[\d,]{3,}',t)))[:8]); return t
g('https://www.starkaproperties.com/'); g('https://starka.appfolio.com/listings')
g('https://alligator.appfolio.com/listings')
t=g('https://www.swamprentals.com/williamsburg-village-apartments')
g('https://liveufora.com/floor-plans/'); g('https://www.legacyatthestandard.com/floorplans/')
