"""Pins that landed on a neighbour's footprint -> county parcel position (Centre County parcel layer)."""
import json
P={"co.space":(40.793813,-77.855344),"241 E Nittany Ave":(40.793976,-77.855719),"128 N Gill St":(40.790345,-77.868679),"124 N Gill St":(40.790251,-77.86856)}
# buildings that share one parcel: median of the Overture address points of their own number
Q={"Centre Court":(40.79757,-77.85577),"Campus Tower":(40.79710,-77.85573),"The Ambassador":(40.79735,-77.85540),"Homerella":(40.795051,-77.860344),"Foster Apartments":(40.795122,-77.860424),"Aurum":(40.79363,-77.86093),"Graham Building Apartments":(40.79381,-77.86105)}
for f in("roster_final.json","roster_enrich.json"):
    R=json.load(open(f))
    for b in R:
        if b["name"] in Q: b["lat"],b["lng"]=b["pin_lat"],b["pin_lng"]=Q[b["name"]]; b["coord_method"]="address_point"; b["coord_review"]=""
        if b["name"] in P: b["lat"],b["lng"]=b["pin_lat"],b["pin_lng"]=P[b["name"]]; b["coord_method"]="county_parcel"; b["coord_review"]=""
    json.dump(R,open(f,"w"),indent=1,ensure_ascii=False)
