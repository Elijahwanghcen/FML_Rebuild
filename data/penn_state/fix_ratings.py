"""Run after places_enrich.py. Every rated building was compared by eye with its name, aliases and address, 2026-12-15. Ratings of a shop, a manager,
a company-wide listing or a neighbour are blanked and kept as rejected_match. Re-runnable."""
import json
from pathlib import Path
F=Path(__file__).parent/"private/places_enrich.json"; W=json.load(open(F))
BAD={"200-west":"shop in the building","rapid-transit-apartments":"shop in the building","college-centre-i":"shop in the building","orlando-apartments":"realty office","hiland-court":"another name, not confirmed",
 "hampshire-apartments":"manager's office","foster-apartments":"another building (Foster Arms)","alexander-court-at-the-canyon":"company-wide listing of five Canyon buildings","state-college-collective-aaron-i":"company listing","park-forest-villas":"another building (Park Forest Apartments)"}
for o,why in BAD.items():
    x=W[o]
    if x.get("google_rating") is not None: x["rejected_match"]=dict(google_name=x["google_name"],google_rating=x["google_rating"],google_rating_count=x["google_rating_count"],why=why); x.update(google_rating=None,google_rating_count=None,place_id=None,google_name=None,rating_match="rejected by eye: "+why)
f=W["foster-apartments"]
if f.get("walk_min") is None: f.update(walk_min=1,walk_mi=0.01,walk_source="pin is across College Ave from the campus edge; Google returns a 10 second route with no distance")
json.dump(W,open(F,"w"),indent=1); print("rated",sum(x.get("google_rating") is not None for x in W.values()),"rejected",sum("rejected_match" in x for x in W.values()),"no walk",sum(x.get("walk_min") is None for x in W.values()),"of",len(W))
