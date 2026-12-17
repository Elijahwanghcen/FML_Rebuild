"""Run after refresh_listings: drops text-fallback rows that a building's own page does not print as a rent for a plan (checked 2026-12-16)."""
import json
f='out/units_2026-12-16.json'; u=json.load(open(f)); L=u if isinstance(u,list) else u['units']; out=[]
for r in L:
    p=r['property_objectID']; a=r.get('availability') or ''
    if p=='sunset-way-apartments':
        if r.get('beds') is None: continue                      # "Pricing from $1195" restates the studio
        if 'Hampton' in a: r['beds']=1                         # page: The Hampton, 1 Bed 1 Bath
        if 'Bristol' in a: r['beds']=0                         # page: The Bristol, Studio
    if p=='alture-westland' and not r.get('price_min') and 'advertised' not in a: continue   # dated vacancy lines with no rent, past dates
    if p in('amli-joya','amli-dadeland') and r.get('beds') is None: continue   # generic range restating a lower rent than its plans
    out.append(r)
if isinstance(u,list): u=out
else: u['units']=out
json.dump(u,open(f,'w'),indent=1); print(len(L),'->',len(out))
# condo list pins: an old "(extraction failed)" stub from before empty_ok existed is not a row
