import json,sys
"""python3 fix_types.py roster_enrich.json : set building_type from building_types.json; other 'condo' rows -> apartment (merge_candidates kind_of guessed condo for leasing communities)."""
J=json.load(open("building_types.json")); t=J["types"]; A=J.get("address",{}); m={n:k for k,v in t.items() for n in v}
# parcel match took 3631 S 250 W for 3631 N, and averaged two "122 North" parcels 3 km apart (2026-12-15)
PIN={"Edelweiss":(40.470068,-86.9525332,"osm_address_point"),"Stratford I":(40.42599852,-86.90647479,"county_parcel"),
 "MARQ":(40.4189495,-86.8956373,"osm_address_point"),           # NAD matched 101 Main St of another town, 5.6 km off
 "Fowler Pointe":(40.42725,-86.90612,"county_parcel_between")}   # directory pin 300 m west; 111 lies between the 107 and 121 W Fowler parcels
EXTRA={"Edelweiss":dict(dist_campus_m=5849,neighborhood=None),"Stratford I":dict(dist_campus_m=722,neighborhood="Chauncey Village"),"MARQ":dict(dist_campus_m=1812),"Fowler Pointe":dict(dist_campus_m=768)}
import re
JUNK=re.compile(r"\$|available|included?\b|Last moment|apartment \d|^All Utilities| in (West )?Lafayette, Indiana$",re.I)   # ad titles and page titles taken as aliases
for f in sys.argv[1:]:
    R=json.load(open(f)); ch=0
    for b in R:
        b["aliases"]=[a for a in b.get("aliases",[]) if not JUNK.search(a)]
        new=m.get(b["canonical_name"]) or ("apartment" if b["building_type"] in ("condo","student_housing") else b["building_type"])
        if new!=b["building_type"]: b["building_type"]=new; ch+=1
        if b["canonical_name"] in PIN and (b["lat"],b["lng"])!=PIN[b["canonical_name"]][:2]: b["lat"],b["lng"],b["coord_method"]=PIN[b["canonical_name"]]; b.update(pin_lat=b["lat"],pin_lng=b["lng"],**EXTRA[b["canonical_name"]]); ch+=1
        if b["canonical_name"] in A and b.get("address")!=A[b["canonical_name"]]: b["address"]=A[b["canonical_name"]]; ch+=1
    json.dump(R,open(f,"w"),indent=1); print(f,"changed",ch)
