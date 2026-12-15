import json,sys
"""python3 fix_types.py roster_enrich.json : set building_type from building_types.json; other 'condo' rows -> apartment (merge_candidates kind_of guessed condo for leasing communities)."""
J=json.load(open("building_types.json")); t=J["types"]; A=J.get("address",{}); m={n:k for k,v in t.items() for n in v}
for f in sys.argv[1:]:
    R=json.load(open(f)); ch=0
    for b in R:
        new=m.get(b["canonical_name"]) or ("apartment" if b["building_type"] in ("condo","student_housing") else b["building_type"])
        if new!=b["building_type"]: b["building_type"]=new; ch+=1
        if b["canonical_name"] in A and b.get("address")!=A[b["canonical_name"]]: b["address"]=A[b["canonical_name"]]; ch+=1
    json.dump(R,open(f,"w"),indent=1); print(f,"changed",ch)
