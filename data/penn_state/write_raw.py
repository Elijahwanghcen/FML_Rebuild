"""raw/<slug>/*.html + meta.json for buildings whose page sits on a manager's site, from the pages already cached by polite.py (no new requests)."""
import json,os,shutil,sys,collections
sys.path.insert(0,'../../aggregator')
from enrich_site import slugify
from polite import dest
from own_pins import OWN
EXTRA={"Centre Court":["https://www.arpm.com/property/centre-court/"],"Campus Tower":["https://www.arpm.com/property/campus-tower/"],"The Edge":["https://www.arpm.com/property/the-edge/"],"Pugh Centre":["https://www.arpm.com/property/pugh-centre/"],
 "Jeramar Plaza":["https://www.arpm.com/property/jeramar-plaza/"],"321-333 S Atherton":["https://www.arpm.com/property/327-s-atherton-st/","https://www.arpm.com/property/333-s-atherton-st/"],
 "Hetzel Plaza":["https://www.continentalrealestate.net/property---hetzel-plaza"],"University Towers":["https://www.continentalrealestate.net/property---university-towers"],"Penn Tower":["https://www.continentalrealestate.net/property---penn-tower"],"Beaver Terrace":["https://www.continentalrealestate.net/property---beaver-terrace"],
 "University Gateway":["https://www.continentalrealestate.net/property---university-gateway"],"Beaver Plaza":["https://www.continentalrealestate.net/property---beaver-plaza"],"Regency Square":["https://www.continentalrealestate.net/property---regency-square"],"Atherton House":["https://www.continentalrealestate.net/atherton-house"],
 "Blue Course Commons":["https://www.rentpmistatecollege.com/property/blue-course-commons-student-housing-in-state-college/"],"127 S Barnard St":["https://psuhouses.com/127-s-barnard-st-2/"],"220 E Nittany Ave":["https://psuhouses.com/220-e-nittany-ave/"],"632 W College Ave":["https://psuhouses.com/632-w-college-ave/"],
 "427-435 W Beaver Ave":["https://psuhouses.com/427-w-beaver-ave-2/","https://psuhouses.com/433-w-beaver-ave/","https://psuhouses.com/435-w-beaver-ave/"],"Concourse Plaza":["https://www.westcollegerealty.com/305-333-west-hamilton-avenue.html"],"PepperMill":["https://www.peppermill.rent/amenities.php","https://www.arpm.com/property/peppermill-apartments/"],
 "State College Collective Aaron I":["https://www.statecollegecollective.com/aaron/"],"State College Collective Aaron II":["https://www.statecollegecollective.com/aaron-2/"],"Turtle Creek Apartments":["https://www.toftreesapartments.com/turtle-creek-apartments/"],"Cooper's Pond Townhomes":["https://www.toftreesapartments.com/coopers-pond/"]}
H="http://www.noahsarkinvestments.com/"
EXTRA.update({"123 W Nittany Ave":[H+f"123Nittany{i}.html" for i in(1,5,9)],"126 E Fairmount Ave":[H+f"126Fairmount{i}.html" for i in(1,5,9)],"309 W Beaver Ave":[H+f"309WBeaver{i}.html" for i in(1,2,3,4,5)],"1210 N Atherton St":[H+f"1210-{i}.html" for i in("01","02","101","102","103")]})
GEN=("noahsark","rentpmi.com","/apartments","/availability","/housing","brickwork","collegewest","westcollegerealty.com/","gnrealty.com/all-properties","/graduate-professional-living","nittanypm","trouthousing")
c=collections.Counter(); miss=[]
for b in json.load(open('roster_final.json')):
    n=b['canonical_name']; s=slugify(n); d='raw/'+s; mp=d+'/meta.json'; m=json.load(open(mp)) if os.path.exists(mp) else dict(slug=s,seed=b['website'],pages={},platforms=[],status='none')
    us=([] if m['status']=='ok' and m['pages'].get('home') and not m.get('seed_rule') else ([b['website']] if b['website'] and not any(b['website'].rstrip('/').endswith(g.rstrip('/')) or (g in b['website'] and not g.startswith('/')) for g in GEN) else []))+EXTRA.get(n,[])
    k=0
    for u in us:
        f=dest(u)
        if not (f.exists() and f.stat().st_size>500): miss.append((n,u)); continue
        k+=1; key='home' if not (m['status']=='ok' and m['pages'].get('home')) else next(f'alt{i}' for i in range(1,9) if m['pages'].get(f'alt{i}') in (None,u))
        os.makedirs(d,exist_ok=True); shutil.copy(f,f'{d}/{key}.html'); m['pages'][key]=u; m['status']='ok'; m['seed_rule']=m.get('seed_rule') or 'manager_building_page'
    if k: json.dump(m,open(mp,'w'),indent=1)
    c[m['status']]+=1
print(c); print('not cached',[u for _,u in miss])
