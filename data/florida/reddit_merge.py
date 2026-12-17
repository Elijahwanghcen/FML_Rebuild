"""Reddit merge 2026-12-15: aliases and missed buildings. Imported by make_resolutions.py. Reddit is the lead; each alias/address rests on the evidence in the reason."""
ALI={ # roster name: ([aliases], evidence)
'Lexington Crossing':(['Lexington Cross', 'Lexington'],'one Lexington only; the notes name its campus shuttle'),
'Oxford Terrace Condominiums':(['Oxford Terrace 1'],'phase I under another spelling'),
'Haven at University Heights':(['University Heights on 8th Ave', 'University Heights on 8th'],'1100 SW 8th Ave'),
'Hub 3rd Ave.':(['Hub on 3rd', 'The Hub on 3rd'],'1258 NW 3rd Ave'),
'Monarch Gainesville':(['Monarch on 13th Street'],'505 NW 13th St'),
'The Landings':(['The Landings on Bivens'],'short for The Landings at Bivens Arm, already on the row'),
'23West':(['23 West'],'spacing'),
'The Heights - College Park at Midtown':(['College Park at Midtown The Heights'],'word order'),
'Third Place at Midtown':(['Third Place'],'Reddit: 4x4 at about $675 in Midtown; the row is at 1740 NW 3rd Pl'),
'Somerset Village Condominiums':(['Sommerset Village','Somerset Village'],'Reddit spelling; condo, 5 minutes to Shands = 1680 SW 16th St'),
'Centric on 34th':(['The Nook','The Nook Apartments','The Centric'],'The Nook and Centric share 3415 SW 39th Blvd; a Reddit resident says it was renamed'),
'The Quarters':(['BLVD Gainesville','The BLVD','The Blvd','The Niche','BLVD on 37th'],'UF off-campus listing has both names on one property id at 4000 SW 37th Blvd; The Niche was its earlier name'),
'2nd Avenue Centre':(['2nd Ave Apartments','Jefferson 2nd Ave','Jefferson 2nd Avenue','Second Avenue Center','2nd Avenue Center','2nd Ave Centre'],'same name at 505 SW 2nd Ave'),
'Forest View':(['The Pavilion on 62nd','Pavilion on 62nd'],'spelling of the former name already on the row, 1000 SW 62nd Blvd'),
'Alight Gainesville':(['University House','UHouse','Alight'],'two Reddit threads: University House on 13th, now Alight, 725 NW 13th St'),
'LUX13':(['The Lux','Lux 13'],'spelling'),
'Aero on 24th':(['Aero','Aero 24','Aero on 24'],'spelling'),'RISE 34th':(['Rise 34','Rise on 34th'],'spelling'),
'Noble on Newberry':(['Noble'],'spelling; only Noble in the roster'),'On20 Apartments':(['West 20 Apartments','West20','On20'],'Reddit "West20/On20"; West 20 already an alias'),
'Lark Gainesville':(['The Nine','The Nine Gainesville','The Nine at Gainesville'],'Reddit "The Nine Apartment (or Lark Gainesville)", 1245 SW 11th Ave'),
'Countryside at the University Condominiums':(['Countryside','Countryside at the University'],'same name, 4000 SW 23rd St'),
'Century Town Center':(['Integra 24','Integra Twenty Four'],'former name already on the row'),
'Wildflower':(['Wildflower on 11th'],'1210 SW 11th Ave'),'Hub University':(['Hub on University'],'spelling'),
'MAA Magnolia Parke':(['The Retreat at Magnolia Parke','Retreat at Magnolia Parke'],'same address 4170 NW 50th Terrace'),
'The Earl Apartments':(['The Earl'],'spelling'),'Varsity House':(['The Varsity'],'spelling'),
'Oak Gate Condominiums':(['Oak Gate Apartments','Oakgate Apartments'],'own site oakgate.apartments, 669 NW 29th Ave'),
'Linton Oaks':(['Holly Heights Apartments'],'hollyheightsapartments.com footer: 1005 SW 60 Terrace'),
'Treehouse Village Condominiums':(['Treehouse Village','Treehouse'],'spelling'),
}
WEB={'Linton Oaks':'https://www.hollyheightsapartments.com/','Oak Gate Condominiums':'https://www.oakgate.apartments/'}
H={ # new buildings
'The Crossing at Santa Fe':('3205 NW 83rd St','32606',None,None,'https://www.thecrossinggainesville.com/',['Santa Fe Crossing','The Crossing','The Crossings','The Crossing Gainesville','Crossing at Santa Fe'],'student_housing','Reddit 14 threads; own site gives the address; lost because the local address index lacks it'),
'Park Avenue':('3800 NW 79th Ter','32606',None,None,'https://www.liveparkave.com/',['Park Avenue Apartments','Park Avenue at Santa Fe','Park Ave'],'apartment','Reddit 4 threads; own site gives the address'),
'The Mayfair':('6001 SW 75th Ter','32608',29.59852,-82.423957,'https://mayfairgainesville.com/',['The Mayfair Apartments','Mayfair Gainesville','Mayfair'],'apartment','Reddit 3 threads; own site gives the address; pin = county parcel 6001 SW 75TH TER, 120 units, 2018'),
'Oak Isle Cottages':('6499 SW 44th Way','32608',29.614901,-82.390514,'https://www.liveoakisle.com/',['Oak Isle'],'apartment','Reddit 2 threads; pin from the manager page (willowbridgepc.com)'),
'Seasons at Midtown':('102 NW 15th St','32603',None,None,'https://alligator.appfolio.com/listings',[],'apartment','manager Alligator Realty lists units at 102 NW 15th Street under this name'),
'Deerwood Apartments':('2220 NW 55th Blvd','32653',29.705832,-82.354758,None,[],'apartment','county parcel 2220 NW 55TH BLVD, 40 units, 1977; next to Creekwood; was in unresolved_candidates.json'),
'Creekwood Apartments':('2056 NW 55th Blvd','32653',None,None,'https://www.creekwoodaptsgainesville.com/',['Creekwood'],'apartment','Reddit 1 thread; own site and manager SDMC give the address'),
'Chelsea Apartments':('2510 NE 9th St','32609',29.674988,-82.316234,'https://www.chelsealivingfl.com/',['Chelsea Living'],'apartment','Reddit 2 threads give this address; own site agrees. Not Chelsea Lane (SW 20th Ave)'),
'The Grande at Gainesville':('6315 SW 13th St','32608',None,None,None,['The Grande','Grande on 13th','The Grande @ Gainesville'],'apartment','Reddit 1 thread ("Grande on 13th"); manager Atrium per listing pages'),
'Asbury Park Apartments':('5333 SW 75th St','32608',None,None,None,['Asbury Park','Ashbury Lane'],'apartment','Reddit 2 threads; one asks whether "Ashbury Lane" is Asbury Park at this address'),
'Park 16th Apartments':('1111 SW 16th Ave','32601',None,None,None,['Park 16th'],'apartment','manager list lead lost by the address index; 1.4 km from campus centre'),
'Hayes House Apartments':('1212 SW 5th Ave','32601',None,None,None,['Hayes House'],'apartment','lead lost by the address index; across from Norman Hall'),
'Oak Ridge Apartments':('1120 NW 45th Ave','32609',None,None,None,['Oak Ridge'],'apartment','lead lost by the address index; built 1972'),
}
def apply(R,add,keep):
    by={}
    for r in R:
        if r['status'] in('KEEP','ADD','REVIEW'): by.setdefault(r.get('canonical_name') or r['original_name'],r)
    n=0
    for k,(a,why) in ALI.items():
        r=by.get(k)
        if not r: keep(k,None,'Reddit merge: '+why,aliases_add=[]); r=R[-1]
        have=r.setdefault('aliases_add',[]); new=[x for x in a if x not in have and x!=k]; have+=new; n+=len(new); r['reason']=(r.get('reason') or '')+('' if 'Reddit' in (r.get('reason') or '') else '; Reddit merge: '+why)
    for k,u in WEB.items(): by.get(k,next((r for r in R if r['original_name']==k),{}))['website_url']=u
    for k,(a,z,la,ln,w,al,t,why) in H.items(): add(k,a+', Gainesville, FL '+z,la,ln,why,w,al,t)
    print('reddit merge: aliases',n,'on',len(ALI),'rows; new buildings',len(H))
