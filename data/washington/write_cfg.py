import json
from pathlib import Path
p=Path('/Users/elijahwangchen/FML_rebuild/campuses/washington.json'); old=json.load(open(p)) if p.exists() else {}
W="Wikipedia University District (bounds: I-5, NE Ravenna Blvd, U Village, Portage Bay)"
N=lambda n,a,b,r,s:{"name":n,"center":[a,b],"radius_m":r,"source":s}
c={"name":"University of Washington","short":["UW","UDub","University of Washington"],"city":"Seattle","state":"WA","center":[47.6558,-122.3095],"core_radius_m":1900,"max_radius_m":7000,
"neighborhoods":[
 N("University District",47.6622,-122.3135,1150,W+"; campus directory offcampushousing.uw.edu cluster; 304 RRIO buildings of 5+ units"),
 N("Roosevelt",47.6765,-122.3165,750,"Link 1 Line: Roosevelt station, one stop north of U District station"),
 N("Ravenna",47.6755,-122.3010,900,"borders the U District at NE Ravenna Blvd; campus directory rows"),
 N("U Village",47.6630,-122.2985,750,W+"; next to the campus edge at Montlake Blvd / NE 45th St"),
 N("Wallingford",47.6605,-122.3340,1050,"borders the U District across I-5 (NE 45th St)"),
 N("Eastlake",47.6420,-122.3262,900,"across the University Bridge from the west campus"),
 N("Montlake",47.6405,-122.3020,750,"across the Montlake Bridge from UW station and the medical center"),
 N("Northgate",47.7060,-122.3265,1000,"Link 1 Line: Northgate station, two stops north of U District station"),
 N("Capitol Hill",47.6205,-122.3205,1000,"Link 1 Line: Capitol Hill station, one stop south of UW station")],
"rcp_urls":["https://offcampushousing.uw.edu/listing","https://www.rentcollegepads.com/off-campus-housing/washington/search"],
"ils_hosts":["offcampushousing.uw.edu"],"pm_radius_m":3000,"neighbor_cities":["Shoreline"],
"subreddits":["udub","Seattle"],"city_words":["seattle","uw","udub","washington","wa","university","district"],
"extra_pm_sites":[]}
for k in ("walk_target","extra_pm_sites","roster_top_n","walk_target_alternatives"):
    if old.get(k): c[k]=old[k]
json.dump(c,open(p,'w'),indent=2); print('ok')
