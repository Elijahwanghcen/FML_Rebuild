"""Every street address of each condo community (cache/condos.json keeps only the 4 most common) -> cache/condo_addresses.json {parent: [addresses]}.
County parcel layer, addresses only: no owner is read or stored.  Run from data/fiu."""
import json,re,collections
import parcels as p
rows=p.pull("CONDO_FLAG = 'Y' AND DOR_CODE_CUR LIKE '04%'",5200)
g=collections.defaultdict(collections.Counter)
for r in rows:
    a=r['attributes']; s=re.sub(r'\s+\S*\d\S*$','',(a['TRUE_SITE_ADDR'] or '')).strip()
    if re.match(r'\d+ ',s): g[a['PARENT_FOLIO'] or a['FOLIO'][:9]][s]+=1
out={k:[a for a,_ in v.most_common()] for k,v in g.items()}
json.dump(out,open('cache/condo_addresses.json','w'),indent=1); print(len(rows),len(out),'addresses',sum(map(len,out.values())),'over 4:',sum(len(v)>4 for v in out.values()),'max',max(map(len,out.values())))
