"""Wrong amenity matches found by reading the evidence. Run after enrich_amenities, before build_json."""
import json
from pathlib import Path
X={'fontainebleau-milton-apartments':['Pickleball/Tennis Court'],   # "Indoor Racquetball Court"
   'advenir-at-university-park':['Internet/Cable Included'],        # "Cable Ready"
   'alameda-west':['Game Room']}                                    # "Cyber Cafe"
for k,names in X.items():
    p=Path(__file__).parent/'raw'/k/'amenities.json'; d=json.loads(p.read_text())
    for n in names: d['amenities'].pop(n,None)
    for layer,v in (d.get('features') or {}).items():
        if isinstance(v,list): d['features'][layer]=[x for x in v if (x if isinstance(x,str) else x.get('name')) not in names]
        elif isinstance(v,dict): [v.pop(n,None) for n in names]
    d['n']=len(d['amenities']); p.write_text(json.dumps(d,indent=1))
