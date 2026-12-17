"""Own-site pins for Penn State where detection froze the page text or misread it. name -> (backend, url, params)."""
PB="per person (rates are per person / per bed on the site)"
SC=r"(?P<name>(?:(?P<beds>\d)BR/(?P<b2>[\d.]+)B[AR]|Studio)(?: – [A-Za-z ]+?)*(?: – [ABC])?) (?:\d BD|Studio)/(?P<baths>[\d.]+) BA (?P<sqft>\d+) Sq Ft Starting at: \$(?P<price>[\d,]+) Apply Now"
def scc(p): return ("text_rows",f"https://www.statecollegecollective.com/{p}/",{"patterns":[{"pattern":"Sold Out "+SC,"note":"leased (price as still shown on the page)","price_basis":"base"},{"pattern":"(?<!Sold Out )"+SC}],"price_basis":"advertised_from","note":"per person (individual leases)"})
def cy(*s):
    n=r"(?P<name>(?:Studio|[123]x[12])(?: (?:- )?(?:Shared|Balcony|Standard|ADA|A|B|C|\+)\b| \+)*)"
    P=[{"pattern":rf"\b{n}(?= (?:(?:One|Two|Three|Four|Five|\d) ?-? ?[Pp]erson|Call for|\d Spots? Left|Fewer Than))(?: (?:One|Two|Three|Four|Five|\d) ?-? ?[Pp]erson [Uu]nit \|)?(?: (?P<sqft>\d+) SQ FT \|)?","beds":None,"note":"call for pricing; the site prints no rent"}]
    out=[]
    for b in ("Studio","1","2","3"):
        q=dict(P[0]); q["pattern"]=q["pattern"].replace("(?:Studio|[123]x[12])","Studio" if b=="Studio" else b+"x[12]"); q["beds"]=0 if b=="Studio" else int(b); out.append(q)
    return ("text_rows",f"https://www.livethecanyon.com/{s[0]}/",{"urls":[f"https://www.livethecanyon.com/{x}/" for x in s],"patterns":out})
BX=r"(?P<name>(?P<beds>\d)[^|$]{3,40}?) \d Bed \| (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. Starting at \$(?P<price>[\d,]+) Exact layout"
def tc(nm,lab,bd): return {"pattern":nm,"name":lab,"beds":bd}
def ent(u):
    b=r"(?:Details|Interactive Map|Filter Floor Plans) (?:(?:Studio|One Bedroom|Two Bedrooms?|Three Bedrooms?|Four Bedrooms?|Townhom\w+) (?=(?:\(img: [^)]*\) )*[^$(]{1,60}? Beds / Baths))?(?:\(img: [^)]*\) )*(?P<name>[^$(]{1,45}?) Beds / Baths (?P<beds>Studio|\d)(?: bd)? / (?P<baths>[\d.]+) ba (?:Rent|Total Monthly Leasing Price) (?:From )?\$(?P<price>[\d,]+)(?: ?- ?\$(?P<price_hi>[\d,]+))? per month (?:Calculate )?(?:\d+mo lease )?(?:Deposit[^.]{0,40} )?Sq\. Ft (?P<sqft>[\d,]+)"
    return ("text_rows",u,{"fetch":"render","patterns":[{"pattern":b+" Wait List","note":"wait list"},{"pattern":b+r" (?:\d+ Available|Available|Only \w+ Left)","note":"available"}]})
OWN={
 "The Villas at Happy Valley":("text_rows","https://entratasnipit.villashappyvalley.com/state-college/the-villas-at-happy-valley/?is_responsive_snippet=1&snippet_type=website&occupancy_type=10&is_show_map=0&host_domain=www.villashappyvalley.com",{"fetch":"render","patterns":[
   {"pattern":r"(?P<name>(?P<beds>\d)x[\d.]+ Townhome) \d Bed / (?P<baths>[\d.]+) Bath — (?P<sqft>[\d,]+) sq\. ft.{0,700}?Individual Bedroom \$(?P<price>[\d,]+)","note":"per person, individual bedroom, first lease term shown; a whole-townhome lease is also offered","price_basis":"base"}]}),
 "South View Apartments and Townhomes":ent("https://www.southviewstatecollege.com/state-college/south-view-apartments-and-townhomes/conventional/"),
 "Southgate Apartments":ent("https://www.southgatestatecollege.com/state-college/southgate-apartments-and-townhomes/conventional/"),
 "Vairo Village":ent("https://www.vairovillage.com/state-college/vairo-village/conventional/"),
 "Parkway Plaza":("text_rows","https://liveparkwayplaza.com/floor-plans/",{"fetch":"render","patterns":[{"pattern":r"(?P<name>(?:(?P<beds>\d)BR/\dBA|Studio)(?: – (?:Small|Large|Furnished|Unfurnished))+) (?:Studio|\d bd) \| (?P<baths>[\d.]+) bth \| (?P<sqft>[\d,]+) sqft Starting at \$(?P<price>[\d,]+)","beds":0}],"price_basis":"advertised_from","note":"individual leases: a 2-3 bedroom figure is per person"}),
 "The Pointe State College":("text_rows","https://www.pointestatecollege.com/floor-plans/",{"patterns":[{"pattern":r"(?P<name>(?P<beds>\d) Bedroom/\d Bath) \d Bed \| (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. Starting at \$(?P<price>[\d,]+) Exact layout"}],"price_basis":"advertised_from","note":PB}),
 "Brexx at State College":("text_rows","https://www.brexxpsu.com/floor-plans/",{"patterns":[{"pattern":r"(?:\)|floor plan) "+BX},{"pattern":r"(?:\)|floor plan) "+BX.replace(r"Starting at \$(?P<price>[\d,]+)","Sold Out"),"note":"sold out","price_basis":"base"}],"price_basis":"advertised_from","note":PB}),
 "The View":("text_rows","https://theviewstatecollege.com/floor-plans/",{"patterns":[{"pattern":r"(?:NOW LEASING FOR FALL 2027|Flash Sale!) (?P<name>(?P<beds>\d)x\d [A-Z][a-z]+) \d BED / (?P<baths>\d) BATH (?:(?P<sqft>[\d,]+) SQ\.FT )?Total Pricing Starting at \$[\d,]+\*(?: \$[\d,]+\*)? Base Rent: : (?:\$[\d,]+ (?=\$))?\$(?P<price>[\d,]+)"}],"price_basis":"advertised_from","note":PB+"; base rent before the fixed monthly fee"}),
 "Yugo Echelon State College":("yugo_rsc","https://yugo.com/en-us/global/united-states-of-america/state-college-pa/echelon/rooms",{"gtm_name":"Echelon"}),
 "Yugo Pinnacle State College":("yugo_rsc","https://yugo.com/en-us/global/united-states-of-america/state-college-pa/pinnacle/rooms",{"gtm_name":"Pinnacle"}),
 "State College Collective on Northbrook":scc("northbrook"),"State College Collective on Oakwood":scc("oakwood"),"State College Collective on Farmstead":scc("farmstead"),"State College Collective Aaron I":scc("aaron"),"State College Collective Aaron II":scc("aaron-2"),
 "Park Hill Apartments":("text_rows","https://www.liveparkhill.com/floor-plans/",{"patterns":[{"pattern":r"(?:\(img: [^)]*\) )?(?P<name>Studio) 0 bed / (?P<baths>\d) bath (?P<sqft>\d+) SQ FT Call for Pricing","beds":0},{"pattern":r"(?P<name>\d×\d[^$(]{0,30}?) (?P<beds>\d) bed / (?P<baths>\d) bath (?:Double Occupancy )?(?:Per Bedroom )?(?P<sqft>\d+) SQ FT Call for Pricing"}],"note":"call for pricing; the site prints no rent"}),
 "Alexander Court at The Canyon":cy("alexander-one-bedroom","alexander-two-bedroom"),"Cedarbrook at The Canyon":cy("cedarbrook-studio","cedarbrook-one-bedroom","cedarbrook-standard-two-bedroom"),"Beaver Hill at The Canyon":cy("beaver-hill-studio","1x1-a","2x1","beaver-hill-2x2"),
 "Diplomat at The Canyon":cy("diplomat-two-bedroom-supreme"),"Garner Court at The Canyon":cy("garner-court-studio","garner-court-standard-two-bedroom","garner-court-premier-two-bedroom","garner-court-three-bedroom"),
 "Cooper's Pond Townhomes":("text_rows","https://www.toftreesapartments.com/coopers-pond/",{"patterns":[tc(r"Two Bedroom Get in touch today!.{0,90}?Square Footage (?P<sqft>[\d,]+) sq\. ?ft\. Cost Per Month \$(?P<price>[\d,]+)","Two Bedroom",2),tc(r"Three Bedroom Get in touch today!.{0,90}?Square Footage (?P<sqft>[\d,]+) sq\. ?ft\. Cost Per Month \$(?P<price>[\d,]+)","Three Bedroom",3),
     tc(r"Three BR Deluxe Get in touch today!.{0,90}?Square Footage (?P<sqft>[\d,]+) sq\. ?ft\. Cost Per Month \$(?P<price>[\d,]+)","Three BR Deluxe",3),tc(r"Three BR Cathedral Get in touch today!.{0,90}?Square Footage (?P<sqft>[\d,]+) sq\. ?ft\. Cost Per Month \$(?P<price>[\d,]+)","Three BR Cathedral",3)],"note":"includes parking, water, sewer, refuse"}),
 "Turtle Creek Apartments":("text_rows","https://www.toftreesapartments.com/turtle-creek-apartments/",{"patterns":[tc(r"included\.? Square Footage (?P<sqft>[\d,]+) sq\. ft\. Cost Per Month \$(?P<price>[\d,]+)(?:\.00)? Two Bedroom","One Bedroom",1),tc(r"included\.? Square Footage (?P<sqft>[\d,]+) sq\. ft\. Cost Per Month \$(?P<price>[\d,]+)(?:\.00)? Three Bed","Two Bedroom",2),
     tc(r"(?:cable|included)\.? Square Footage (?P<sqft>[\d,]+) sq\. ft\. Cost Per Month \$(?P<price>[\d,]+)(?:\.00)? Studio","Three Bedroom",3),tc(r"included\.? Square Footage (?P<sqft>[\d,]+) sq\. ft\. Cost Per Month \$(?P<price>[\d,]+)(?:\.00)? Get in touch","Studio",0)],"note":"includes electric, heat, parking, water, sewer, refuse"}),
 "co.space":("text_rows","https://www.thecospace.com/",{"patterns":[{"pattern":r"Rent starts at \$(?P<price>[\d,]+)/month","name":"Room in shared house"}],"price_basis":"advertised_from","note":"per room (shared house, application)"}),
}

if __name__=="__main__":
    import json,sys; sys.path.insert(0,'../../aggregator'); from enrich_site import slugify
    json.dump({slugify(n):dict(backend=a,url=u,params=p) for n,(a,u,p) in OWN.items()},open('cache/pins_own.json','w'),indent=1); print(len(OWN))
