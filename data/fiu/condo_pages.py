"""One permanent RealVista building page per condo community (the link to point to) -> condo_pages.json {canonical_name: url}. A page is taken only when a
listing at one of the community's county addresses links to it; a page shared by two communities goes to neither. Run from data/fiu."""
import json,re,sys,collections
sys.path.insert(0,'../../aggregator')
import listing_adapters, listing_adapters_extra as X
AD=json.load(open('cache/condo_addresses.json')); OWN={X.addr_key(a):k for k,v in AD.items() for a in v}
U=X._rv_urls(); got={}
for r in json.load(open('added_buildings.json')):
    want={X.addr_key(a) for x in r['county_addresses'] for a in AD.get(OWN.get(X.addr_key(x)),[x])}|{X.addr_key(r['address'])}
    L=[u for s,u in U if any(s.startswith(w+' ') and s[len(w):].split()[0] not in X._STREET_TYPES for w in want)]
    c=collections.Counter()
    for u in L[:3]:
        p=(X._rv_listing(u) or {}).get('building_page')
        if p: c[p]+=1; break
    if c and re.search(r'-(miami|sweetwater|doral)(-\d+)?/?$',c.most_common(1)[0][0]): got[r['canonical_name']]='https://realvista.com'+c.most_common(1)[0][0]   # street numbers repeat in Pembroke Pines
n=collections.Counter(got.values()); out={k:v for k,v in got.items() if n[v]==1}
json.dump(out,open('condo_pages.json','w'),indent=1); print('with a page',len(got),'kept',len(out),'shared',[k for k in got if k not in out])
for k,v in list(out.items())[:200:9]: print(k[:48],v)
