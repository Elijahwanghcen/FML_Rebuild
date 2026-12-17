import json
from pathlib import Path
R=Path(__file__).resolve().parents[2]; P=R/'campuses/penn_state.json'
old=json.loads(P.read_text()) if P.exists() else {}
GIS="Centre County address points (gissites4.centrecountypa.gov OpenData): "
N=[("Downtown",[40.7955,-77.8585],900,"livingoffcampus.psu.edu neighbourhood 'Downtown'; "+GIS+"Beaver Hill, Penn Tower, Cedarbrook, The Rise, Yugo Echelon"),
("Highlands",[40.7905,-77.8560],800,"State College Borough neighbourhood 'Highlands'; "+GIS+"University Court, Hampshire, Nicholas Tower, Crestmont"),
("Holmes-Foster",[40.7885,-77.8700],900,"State College Borough neighbourhood 'Holmes-Foster'; "+GIS+"Palmerton, Beaver Plaza, Haus, Westside Village"),
("East College Ave Garner",[40.8005,-77.8485],800,GIS+"Meridian 1/2/3, University Gateway, Beaver Twin, East Side, Lexington House"),
("South Allen Pugh Nittany",[40.7860,-77.8535],900,GIS+"Allen Park, Marvin Gardens, Sutton Court, University Terrace, Nittany View"),
("Waupelani Southgate",[40.7785,-77.8585],1300,GIS+"Lions Gate, Briarwood, Executive, South View, Southgate, The Phoenix/445 Waupelani"),
("Blue Course Dr North",[40.8005,-77.8865],900,GIS+"Alight, College Court, The Willows, Haus; Ferguson Township"),
("Vairo Blvd",[40.8145,-77.8875],1000,GIS+"Vairo Village, The Pointe, Tremont, The Bryn; Patton/Ferguson Township"),
("Toftrees",[40.8235,-77.8900],1300,GIS+"The View, The Valley, Turtle Creek, Parkgate; Patton Township"),
("Waddle Rd Martin St Aaron Dr",[40.8180,-77.8990],1200,"task brief (Waddle Rd); "+GIS+"Park Crest Terrace, Oakwood Ave"),
("Squirrel Dr E College Ave",[40.8075,-77.8340],1200,GIS+"Aspen Apartments (250-350 Squirrel Dr), Parkway Plaza, Paramont; College Township"),
("W College Ave Farmstead",[40.7885,-77.9000],1300,GIS+"Farmstead Ln Apartments and Townhomes, The Willows; Ferguson Township")]
cfg=dict(old,name="Pennsylvania State University, University Park",short=["PSU","Penn State"],city="State College",state="PA",center=[40.7965,-77.8628],core_radius_m=1800,max_radius_m=12000,
 neighborhoods=[dict(name=a,center=b,radius_m=r,source=s) for a,b,r,s in N],
 subreddits=["PennStateUniversity"],city_words=["state","college","pennsylvania","penn","psu","university","park","nittany"],
 neighbor_cities=["Ferguson Township","Patton Township","College Township","Harris Township","Lemont","Boalsburg","Houserville","Pine Grove Mills","Bellefonte","University Park","Port Matilda"],
 ocp_base="https://livingoffcampus.psu.edu",pm_radius_m=7000,ils_hosts=["livingoffcampus.psu.edu"],address_named_stock=True,
 extra_pm_sites=["https://www.arpm.com/","https://www.apartmentstore.com/","https://www.gnrealty.com/","https://calibreresidential.com/"])
cfg["city_words"]=["state","college","pennsylvania","penn","psu"]
cfg['roster_top_n']=400
P.write_text(json.dumps(cfg,indent=1)+'\n')
