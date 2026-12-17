"""dc_results.py: double_check_results.json, only with the steps really done.
Rule of 2026-12-16: a building with its own website needs ONE answered search naming it with its address or manager and the city (`1b`); that covers steps 1 to 3.
Without a website: steps 1 to 4 and at least 3 answered searches. Step 4 is only listed when the pages that would hold the rent were really opened."""
import json
from urllib.parse import urlparse
OLD=json.load(open('double_check_results.json')); W=json.load(open('cache/double_check_first.json')); B=json.load(open('blocked_hosts.json'))
H={b['canonical_name']:b.get('publish_hold') for b in json.load(open('roster_enrich.json'))}
GS="https://www.greystar.com/homes-to-rent/us/ny/new-york-city"
FOUND={"90 Washington":("appfolio_smart","https://trihill.appfolio.com/listings","6 studios listed today, $3,595 to $4,950; apartment 5K $3,595"),"Tribeca Tower":("text_rows","https://www.relatedrentals.com/apartment-rentals/new-york-city/tribeca-battery-park-city/tribeca-tower","Alcove Studio, 1 Bath $5,845 available now"),"24 Fifth Avenue":("text_rows","https://www.brodsky.com/rentals/greenwich-village/24-fifth-avenue","Studio 1219 $4,450 from 01/01/27"),"220 Water":("realpage_cms_site","https://www.220water.com/Floor-Plans.aspx","18 layouts, starting prices $4,525 to $8,995; no unit free today"),"800 Sixth":("greystar_page","https://www.greystar.com/800-sixth-new-york-ny/p_16067","from $5,205 base"),"The Chelsea":("greystar_page","https://www.greystar.com/the-chelsea-new-york-ny/p_13684","from $5,764 base"),
"Observer Park":("greystar_page","https://www.greystar.com/observer-park-apartments-hoboken-nj/p_15062","from $3,790 base"),"Anagram NoMad":("greystar_page","https://www.greystar.com/anagram-nomad-new-york-ny/p_14730","from $4,794 base"),
"Hub":("text_rows","https://hubbk.com/availability/","48R 1 bedroom from $3,478")}
S={"The Grayson":(['"The Grayson" "247 East 28th Street" apartments rent leasing Starpointe Management'],"thegraysonnyc.com is an informational website, not the leasing office. Corcoran leases it; corcoran.com answered 403. Listing sites name the owner MB Grayson, LLC."),
"London Terrace Gardens":(['"London Terrace Gardens" apartments 435 West 23rd Street rent leasing office Rose Associates'],"Rose Associates manages it; its old page rosenyc.com/rentals/london-terrace-gardens now opens the general page, no rent. Own site blocked."),
"The Alabama":(['"15 East 11th Street" New York "The Alabama" student residence apartments rates'],"Only listing sites. Own site drops our connection."),
"The Adele":(['"The Adele" 310 East 2nd Street apartments New York rent availability'],"Manager lead: Kahen Properties; kahenproperties.com shows no rentals. Own site blocked."),
"Webster Apartments":(['"229 Duffield" Brooklyn Webster Apartments residence women rates per month'],"News article (not a source we use for rent) says from $2,000 shared; own site blocked."),
"THE FLAG New York":(['"103 MacDougal Street" New York THE FLAG student apartments price per month'],"Only listing sites; own page has no rates."),
"The Ashland":(['"The Ashland" 250 Ashland Place Brooklyn apartments Gotham rent studio one bedroom availability'],"Manager Gotham: gothamproperties.com loaded, no rents. Own site has only an inquiry form."),
"2 Cooper Square":(['"2 Cooper Square" apartments rent leasing Atlantic Development "2 Cooper"'],"Own page: 'Contact us to view availability'."),
"The Amberly":(['"The Amberly" 120 Nassau Street Brooklyn apartments floor plans rent Amtrust'],"Own apartments page has only a form; no source but listing sites."),
"225 West 28th":(['"225 West 28th Street" new rental building Chelsea leasing studio rent Greystar'],"Leasing broker Living New York: its page for The Maverick shows no rents; its terms prohibit automated collection, so it is not read again. Own site shows no units."),
"The Knox":(['"The Knox" 49 East 34th Street apartments Canvas Property Group rent'],"Leads REAL New York (no page for it found on realnewyork.com/buildings) and the owner LLC."),
"Aqua House":(['"Aqua House" 180 Water Street apartments 60G rent studio'],"Only listing sites; own portal shows a bot check."),
"Pearl House":(['"Pearl House" 160 Water Street apartments Vanbarton leasing studio rent'],"Owner Vanbarton Group: no rentals on its site; own site sends visitors to StreetEasy. Leasing broker Living New York (livingny.com): its terms prohibit automated collection, not read."),
"298 Mulberry":(['"298 Mulberry" apartments NoHo ESRT leasing rent availability'],"Owner ESRT's page links to listings on StreetEasy; the old Greystar page now opens the general search."),
"Eleventh and Third":(['"Eleventh and Third" 200 East 11th Street apartments rent leasing East Village'],"Only listing sites."),
"Untitled on Avenue A":(['"Untitled" "66 Avenue A" apartments rent leasing East Village no fee'],"Manager lead Monday Morning Management, its site did not answer."),
"One West":(['"One West" "1 West Street" New York apartments rent leasing "liveatonewest" OR "One West Street" Moinian OR "Bldg Management"'],"Moinian's residential search loaded empty; own site blocked."),
"19 St. Marks":(['"19 St. Marks Place" apartments rent leasing official "19 St. Marks" East Village rentals'],"Old Greystar page for it answers 404; else only listing sites."),
"205 North 9th":(['"205 North 9th" Williamsburg apartments 620 MGMT Stockbridge rent availability'],"Manager 620 MGMT's page has no rents; a brokerage page (hlres.com) and listing sites not used."),
"The Paxton":(['"The Paxton" 540 Fulton Street Brooklyn apartments Dalan rent'],"Manager Dalan; its portal shows a bot check. Only listing sites else."),
"485 Marin":(['"485 Marin" Jersey City apartments rent leasing availability KRE Bozzuto'],"Manager lead Kushner Real Estate Group; only listing sites."),
"351 Marin":(['"351 Marin" Jersey City apartments rent leasing availability manager'],"Manager lead Kushner Real Estate Group; only listing sites."),
"Grove Pointe":(['"Grove Pointe" Jersey City apartments 100 Christopher Columbus Drive rent leasing'],"Only listing sites and a furnished-stay operator."),
"Hilary Gardens":(['"Hilary Gardens" "300 Mercer Street" apartments rent Algin Management availability'],"Algin Management's site refused us; only listing sites else."),
"The Murray":(['"The Murray" 509 Third Avenue apartments rent leasing Murray Hill'],"Manager lead Kahen Properties; Corcoran lists it (403). Own site blocked.")}
MGR={"Independence Plaza":"Stellar Management's availabilities page names the complex, 0 available","Chelsea Tower":"Manager Steinberg & Pokoik's page has no rents; layouts pinned from the own site","Broad Exchange Building":"Owner LCOR's site has no rentals page","The Eagle":"Red Apple Group's site only links to the blocked sites","The Giovanni":"Red Apple Group's site only links to the blocked sites","The Margo":"Red Apple Group's site only links to the blocked sites","21 West Street":"Rose Associates' communities page links only to the blocked site","2 Washington":"Moinian's residential search loaded empty","90 Washington":"Moinian's residential search loaded empty","70 Charlton":"70-charlton.com is a brokerage page (Highline Residential), not the building's site; condos, some rented by their owners","Broad Exchange Building":"Its own site now sells condominiums (from $895,000); owner LCOR has no rentals page","Anagram Gramercy":"Greystar's page loaded, no plan and no unit today"}
HPD={"Algin Management":["Hilary Gardens","Laurence Towers","Murray Park","The Townsway","530 Second Avenue","148 East 30th Street","The Liane"],
"Pan Am Equities":["New York Plaza","True North Union Square","True North Flatiron 27","True North Flatiron 43","True North Meatpacking","True North Gramercy","True North Astor Place","True North University Place","True North Nomad","True North Soho","Gramercy Park Lofts","The Caroline","37-39 West 16th Street"],
"Columbus Property Management (Moinian)":["2 Washington","One West","ARIA","Aria 7 Platt"],"Tri-Hill Management":["90 Washington","The Alabama"],"Red Apple Group":["The Eagle","The Giovanni","The Margo"],
"Rose Associates":["Chelsea Landmark","21 West Street","7 West 21st","The Pierrepont","Echelon Chelsea","Caesura","London Terrace Gardens"],"Related":["Tribeca Tower","261 Hudson","456 Washington"],"Glenwood Management":["Barclay Tower","Tribeca Bridge Tower"],
"Stonehenge NYC":["60 East 12th","10 Downing","Stonehenge Gardens"],"Two Trees Management":["60 Water","25 Washington Street","65 Washington Street","81 Washington Street"],
"Urban Associates (Brodsky)":["433 West 21st Street","62 Leroy Street","19-21 Grove Street","148 West 10th Street","213-215 West 13th Street","231-235 West 13th Street","48-50 Greenwich Avenue","26-30 Greenwich Avenue"],"ORSID; rentals by Brodsky":["24 Fifth Avenue"],
"Bettina Equities":["94 East 4th Street","320 East 9th Street","66 Second Avenue"],"Ogden CAP Properties":["Biltmore Plaza","Windsor Court"],"Canvas Property Group":["The Knox"],"AKME Property Management":["19 St. Marks"],"60G Management":["Aqua House"],"620 MGMT":["205 North 9th"],
"Werber Management":["40 Gold"],"Gotham Properties":["The Ashland"],"Dalan":["The Paxton"],"Edison Properties":["The Ludlow"],"GDC Properties":["220 Water"],"Extell":["70 Charlton"],"Amtrust":["The Amberly"],"Arya Management":["THE FLAG New York"],"Livingston Management Services":["Eleventh and Third"],
"Monday Morning Management":["Untitled on Avenue A"],"Stellar Management":["Independence Plaza"],"Steinberg & Pokoik":["Chelsea Tower"],"Greystar":["225 West 28th","Anagram Gramercy"],"Willow Bridge":["Leonard Pointe"],"Starpointe Management":["The Grayson"],"Douglas Elliman Property Management":["Broad Exchange Building"],
"Empire State Realty Trust":["298 Mulberry"],"Vanbarton Group":["Pearl House"],"Kahen Properties":["The Murray","The Adele"],"LyvWell (Brookfield)":["111 Worth"],"The KRE Group":["485 Marin","351 Marin"],"Heatherwood":["Heritage 544 Union","Heritage 568 Union"]}
MG={n:m for m,l in HPD.items() for n in l}
# step 4 really done: the manager's own site, its portfolio and its availability page or portal all loaded, nothing with a rent for this building
ST4=set("""90 Washington|The Alabama|The Amberly|2 Cooper Square|Leonard Pointe|225 West 28th|Broad Exchange Building|THE FLAG New York|Chelsea Landmark|7 West 21st|The Pierrepont|Echelon Chelsea|Caesura|Tribeca Tower|261 Hudson|456 Washington|Barclay Tower|Tribeca Bridge Tower|60 East 12th|10 Downing|Stonehenge Gardens|60 Water|25 Washington Street|65 Washington Street|81 Washington Street|433 West 21st Street|62 Leroy Street|19-21 Grove Street|148 West 10th Street|213-215 West 13th Street|231-235 West 13th Street|48-50 Greenwich Avenue|26-30 Greenwich Avenue|24 Fifth Avenue|94 East 4th Street|320 East 9th Street|66 Second Avenue|Biltmore Plaza|Windsor Court|2 Washington|90 Washington|Independence Plaza|Chelsea Tower|Anagram Gramercy|111 Worth|40 Gold|Pearl House|298 Mulberry|The Knox|205 North 9th|220 Water|70 Charlton|FOUND Study Midtown East|EHS 301 First|EHS East Village Residence|St. Mary's Residence""".split("|"))
# the site (own or manager's) that would hold the rent refuses us: step 4 cannot be finished
SHUT=set("""Hilary Gardens|Laurence Towers|Murray Park|The Townsway|530 Second Avenue|148 East 30th Street|The Liane|New York Plaza|True North Union Square|True North Flatiron 27|True North Flatiron 43|True North Meatpacking|True North Gramercy|True North Astor Place|True North University Place|True North Nomad|True North Soho|Gramercy Park Lofts|37-39 West 16th Street|One West|ARIA|Aria 7 Platt|The Eagle|The Giovanni|The Margo|21 West Street|London Terrace Gardens|The Paxton|Aqua House|The Murray|The Adele|485 Marin|351 Marin|Grove Pointe|Webster Apartments|247N7|The Grayson|The Caroline|7 DEY|The Howell|Heritage 544 Union|Heritage 568 Union|The Ludlow|Untitled on Avenue A|The Ashland|Eleventh and Third|19 St. Marks""".split("|"))
 # read on 2026-12-16
PORTAL={"7 DEY":"Its portal 7deynyc.securecafe.com shows a bot check; its own list prints no valid rent","The Howell":"Its portal thehowellnyc.securecafe.com shows a bot check; its own plan page prints no rent","Heritage 544 Union":"Its portal 544union.securecafe.com shows a bot check; its own page says not available","Heritage 568 Union":"Its portal 568union.securecafe.com shows a bot check; its own page says not available",
"The Ludlow":"Bozzuto's robots.txt shuts out AI crawlers, so its page is not used","Untitled on Avenue A":"Its portal is on www.rentcafe.com, which refused us","The Caroline":"Its address leads to panamequities.com, which refused us",
"The Ashland":"Its portal is on-site.com, whose terms forbid automatic reading and copying; not read for rent","Eleventh and Third":"Its portal is on-site.com, whose terms forbid automatic reading and copying; the rent printed there is a lead only","19 St. Marks":"Its portal is on-site.com, whose terms forbid automatic reading and copying",
"The Alabama":"Its site answers again: 0 open apartments, 5 layouts pinned; its 'starting at' rents have no date on a site last edited 2021 to 2023, so they are not used. Manager's AppFolio list read, not on it","The Amberly":"AmTrust's portfolio page opened: it only links to the building's site",
"225 West 28th":"Own availability table is empty; Greystar's page says information coming soon; the portal address opens RentCafe's home page","2 Cooper Square":"Own site has no list, only a contact form","26-30 Greenwich Avenue":"Brodsky's pages for 26, 28 and 30 Greenwich Avenue all say no available apartments"}
SKY={"Saranac","Murray Hill Manor","55 Thompson","SoHo Court","The Murray Hill","Chelsea Place","The Habitat","CD 280","The Left Bank","Sullivan Mews","Dansar"}
NOSITE={"70 Charlton","The Grayson"}
DS=json.load(open('cache/dc_searches.json'))
out=[]
for x in W:
    n=x['name']; d=DS.get(n,{'steps':[],'searches':[],'notes':[]}); q,note=S.get(n,([],MGR.get(n,'')))
    r=dict(objectID=x['objectID'],name=n,address_on_source=None,manager=MG.get(n) or x.get('manager'),searches=list(dict.fromkeys(q+d['searches'])),steps_done=[],notes='')
    if n in FOUND: p,u,s=FOUND[n]; r.update(verdict='priced_source',url=u,platform=p,source_type='own_site' if n in('Hub','220 Water') else 'manager',price_samples=[s],address_on_source=x['address'],notes='pinned and read')
    else:
        st=set(d['steps']); n3=len(r['searches'])
        if n in NOSITE: done=([1] if {'1a','1b'}<=st else [])+[k for k in (2,3) if str(k) in st]; done=done if n3>=3 else [k for k in done if k!=1]
        else: done=[1,2,3] if '1b' in st else []
        done+=([4] if n in ST4 else [])+([5] if '5' in st else [])
        half=[]
        full={1,2,3}<=set(done)
        v='manager_known_no_rent' if full and 4 in done else 'blocked' if full and n in SHUT else 'not_searched'
        why={'manager_known_no_rent':'All steps done.','blocked':'Steps 1 to 3 done; the site that would show rent refuses automatic readers.'}.get(v,'Searched, but step 4 waits: manhattanskyline.com stopped answering on 2026-12-15 and is left alone until the second refresh.' if n in SKY else 'Not all steps done.')
        r.update(verdict=v,searches=r['searches'],steps_done=done,notes=' '.join(t.strip().rstrip('.')+'.' for t in dict.fromkeys([PORTAL.get(n) or note]+d['notes']) if t)+' Held or layouts only: '+(H.get(n) or 'layouts pinned, no rent')+'. '+why)
    out.append(r)
    if len(out)%5==0: json.dump(out+[y for y in OLD if y['name'] not in {o['name'] for o in out}],open('double_check_results.json','w'),indent=1,ensure_ascii=False)
json.dump(out,open('double_check_results.json','w'),indent=1,ensure_ascii=False)
from collections import Counter
print(len(out),Counter(o['verdict'] for o in out),'with a search',sum(1 for o in out if o['searches']),'searches',len({q for o in out for q in o['searches']}),'step4',sum(4 in o['steps_done'] for o in out))
for o in out:
    if o['verdict']=='not_searched' and set(o['steps_done'])>={2} : print(o['name'],o['steps_done'],DS.get(o['name'],{}).get('steps'),'SHUT' if o['name'] in SHUT else '')
