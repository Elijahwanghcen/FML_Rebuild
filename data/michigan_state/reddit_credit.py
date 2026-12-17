"""reddit_threads per building from whole names only (select_roster credits partial names: '309' gave every 309-numbered house three threads).
A mention group whose spellings all fit one building gives its thread count; a mixed group gives only the threads whose text holds that spelling."""
import json,re,sys
sys.path.insert(0,'../../aggregator')
from common import campus
from reddit_aliases import match,site_key
R=json.load(open('roster_final.json')); M=json.load(open('reddit_mentions.json')); cw=set(campus('michigan_state').get('city_words',[]))
C=json.load(open('cache/reddit_corpus.json')); L=C if isinstance(C,list) else next(v for v in C.values() if isinstance(v,(list,dict))); L=L if isinstance(L,list) else list(L.values())
T=[(x['id'],' '+site_key(json.dumps([x.get('title'),x.get('body'),x.get('comments')],ensure_ascii=False))+' ') for x in L]
try: SKIP={(o,site_key(a)) for o,v in json.load(open('reddit_aliases_skip.json')).items() for a in v}
except FileNotFoundError: SKIP=set()
names=[(b['canonical_name'],n) for b in R for n in [b['canonical_name']]+(b.get('aliases') or [])]; from enrich_site import slugify
X={k:"The Lodges of East Lansing" for k in ("The Lodges","the Lodges","Lodges")}   # read 2026-12-16: the threads mean the large complex (own bus, roommates), not the 14-unit DTN building
got={}; sp={}
for m in M:
    own={}
    for v in m['variants']:
        who,how=match(v,names,cw)
        o=X.get(v) or (next(iter(who)) if len(who)==1 and how!='close' else None)
        if o and (slugify(o),site_key(v)) in SKIP: o=None
        own.setdefault(o,[]).append(v)
    for o,vs in own.items():
        if not o: continue
        sp.setdefault(o,set()).update(site_key(v) for v in vs)
        if len(own)==1: got.setdefault(o,[]).append(m['threads'])
        else: got.setdefault(o,[]).append(min(m['threads'],max(1,len({i for i,t in T if any(' '+site_key(v)+' ' in t for v in vs)}))))
ch=[]
for b in R:
    q=got.get(b['canonical_name'],[]); n=sum(q)
    if len(q)>1: n=max(max(q),min(n,len({i for i,t in T if any(' '+v+' ' in t for v in sp[b['canonical_name']])})))   # one thread can name a building twice, old and new name
    a=b.get('reddit_threads') or 0
    if a!=n: ch.append((b['canonical_name'],a,n))
    b['reddit_threads']=n
json.dump(R,open('roster_final.json','w'),indent=1,ensure_ascii=False)
print('reddit_threads corrected on',len(ch),'| buildings with threads',sum(bool(b['reddit_threads']) for b in R)); json.dump(ch,open('cache/reddit_credit_changes.json','w'),indent=0)
