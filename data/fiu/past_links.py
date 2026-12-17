"""Link of last resort for a condo community: the public page of its most recently rented unit at contactplatinum.com -> past_links.json {name: url}.
Reads cache/platinum/area.json (aggregator/showcaseidx_area.js) and the county addresses in the pins. Run from anywhere, before rebuild.sh."""
import json,re,sys,datetime as dt
from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent.parent/'aggregator'))
import listing_adapters, listing_adapters_extra as X
d=json.load(open(H/'cache/platinum/area.json')); out={}
day=lambda r: dt.datetime.strptime(r['close_date'],'%m/%d/%Y')
R=sorted((r for r in d['rows'] if r['status']=='Rented/Leased' and r.get('close_date')),key=day,reverse=True)
for p in json.load(open(H/'listing_config.json'))['properties']:
    if p['backend']!='realvista_rentals': continue
    want={X.addr_key(a) for a in p['params']['addresses'] if X.addr_key(a)}
    for r in R:
        k=X.addr_key(r['address'])
        if any(k==w or (k.startswith(w+' ') and k[len(w):].split()[0] not in X._STREET_TYPES) for w in want):
            out[p['property_name']]=d['listing_url'].format(mls=r['orig_mls_number'],city=r['city'].replace(' ','-'),slug=re.sub('[^A-Za-z0-9]+','-',r['address'])); break
json.dump(out,open(H/'past_links.json','w'),indent=1); print('links',len(out))
