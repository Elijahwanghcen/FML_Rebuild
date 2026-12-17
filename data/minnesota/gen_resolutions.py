"""Write data/minnesota/resolutions.json from the hand review of every merged row (2026-12-15). Rows are addressed by STREET ADDRESS (or a name
fragment when Google has no address) so the review survives a re-merge. Order: hand KEEP / MERGE / REJECT, then evidence rule:
licence-only building with a manager / AppFolio page for that exact address = KEEP; without any web page = REJECT with the reason,
except buildings listed in HOLD (kept, publish_hold)."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
from run_merge import key
MM, GG, DR, EL, LC, SELA = "Millennium Management", "Go Gopher Rentals", "Dinkytown Rentals", "Elmwood Properties", "Live Close Minneapolis", "Sela Investments"
CITY = ", Minneapolis, MN 55414"

# address -> (canonical_name, website, manager, extra)   website None = keep what discovery found
KEEP = {
 # --- named student / market communities
 "311 Harvard St SE": ("Hub Minneapolis", "https://www.hubminneapolis.com/", None, {}),
 "624 Huron Blvd SE": ("624 Huron Apartments", "http://www.huronapartments.com/", "Bader Management", {}), "609 Huron Blvd SE": ("University Commons", "https://www.liveuniversitycommons.com/", None, {}),
 "805 15th Ave SE": ("Fieldhouse Dinkytown", "https://fieldhousedinkytown.com/", None, {}),
 "117 27th Ave SE": ("The Arrow Apartments", "https://www.arrowapartments.com/", None, {"aliases_add": ["Prime Place"]}),
 "815 9th Ave SE": ("Spectrum Apartments & Townhomes", None, None, {}),
 "711 4th St SE": ("The Elysian", "https://www.elysianapt.com/", None, {}),
 "150 26th Ave SE": ("Max Apartments", "https://www.maxminneapolis.com/", None, {}),
 "313 Oak St SE": ("Yugo Minneapolis Edge", None, "Yugo", {"aliases_add": ["The Edge on Oak", "309 Oak St SE"]}),
 "310 15th Ave SE": ("Yugo Minneapolis Sydney Hall", None, "Yugo", {"aliases_add": ["Sydney Hall", "Dinkydome Lofts"]}),
 "406 12th Ave SE": ("Yugo Minneapolis 412 Lofts", None, "Yugo", {"aliases_add": ["412 Lofts"]}),
 "814 13th Ave SE": ("The Rail Apartments", "https://www.therailapts.com/", None, {}),
 "1015 Essex St SE": ("Stadium Village Apartments", "https://umnstadiumvillage.com/", None, {}),
 "1000 University Ave SE": ("FloCo Fusion", "https://www.flocofusion.com/", "DM Companies", {}),
 "1022 University Ave SE": ("Florence Court", None, "DM Companies", {"aliases_add": ["Historic Florence Court"]}),
 "1101 University Ave SE": ("The Knoll Dinkytown", None, None, {}), "1212 4th St SE": ("UNCOMMON Dinkytown", None, None, {}),
 "1301 University Ave SE": ("1301 University", "https://www.1301university.com/", None, {}),
 "1307 4th St SE": ("Doyle Apartments", "https://doyleapts.com/", GG, {}), "1119 4th St SE": ("Trademark Apartments", "https://trademarkdinkytown.com/", GG, {}),
 "821 6th Ave SE": ("Moerty Apartments", "https://moertyapts.com/", GG, {}), "408 4th St SE": ("Lume Apartments", "https://lumempls.com/", GG, {"aliases_add": ["Lume"]}),
 "1011 4th St SE": ("The Cluster Dinkytown", "https://theclusterdinkytown.com/", GG, {"aliases_add": ["1011 & 1015 4th St SE"]}),
 "1423 5th St SE": ("Gould Apartments", "https://gogopherdinkytown.com/listings/gould-brownstones/", GG, {"aliases_add": ["Gould Brownstones"]}),
 "934 15th Ave SE": ("OTTO Apartments Dinkytown", None, GG, {}),
 "1401 6th St SE": ("Bierman Place", "https://www.biermanplace.com/", "Steven Scott Management", {}),
 "1405 5th St SE": ("1405 5th St SE", "https://gogopherdinkytown.com/listings/1405-5th-st-se-2/", GG, {"aliases_add": ["Marshall Student Housing Co-op"], "reason": "former Riverton Marshall co-op: no longer on riverton.org, licence and listing are Go Gopher"}),
 "1611 8th St SE": ("NorthStar Apartments Dinkytown", "https://northstardinkytown.com/", None, {"aliases_add": ["1599 8th St SE"]}),
 "1701 Elm St SE": ("Gopher Commons", "https://grandrea.com/", "Grand Real Estate", {"aliases_add": ["1725 Elm St SE"]}),
 "405 15th Ave SE": ("Identity Dinkytown", None, None, {}), "414 7th Ave SE": ("Remington Campus Apartments", "https://millenniummn.com/property/414-se-7th-ave-2br/", MM, {}),
 "425 13th Ave SE": ("Chateau Student Housing Co-op", "https://riverton.org/chateau", "Riverton Community Housing", {"building_type": "co_op"}),
 "428 13th Ave SE": ("Venue at Dinkytown", "https://www.venueatdinkytown.com/", None, {}),
 "515 14th Ave SE": ("The Marshall", "https://livethemarshall.com/", None, {}), "521 15th Ave SE": ("The Standard at Dinkytown", None, None, {}),
 "701 15th Ave SE": ("Radius at 15th", "https://liveradiusat15th.com/", None, {"aliases_add": ["Radius"]}),
 "721 15th Ave SE": ("Varsity Apartments", None, "Legion Properties", {"aliases_add": ["Varsity Apartments - 727", "727 15th Ave SE"]}),
 "811 4th St SE": ("limeLight Apartments", "https://www.limelightapts.com/", None, {}), "815 13th Ave SE": ("The Denn Apartments", "https://thedennapts.com/", MM, {}),
 "930 University Ave SE": ("The Bridges Dinkytown", None, None, {}), "860 10th Ave SE": ("The Hideaway Apartments", "https://millenniummn.com/", MM, {}),
 "621 15th Ave SE": ("Golden Lodge", "https://dinkytownrentals.com/properties/golden-lodge/", DR, {"aliases_add": ["629 15th Ave SE"]}),
 "725 8th St SE": ("The Endurance", "https://dinkytownrentals.com/properties/the-endurance/", DR, {}),
 "1015 8th St SE": ("Marcy Park Apartments", "https://www.marcy-park.com/", "BMS Management / HBG", {"aliases_add": ["MPA/ Marcy Park Apartments"]}),
 "1005 15th Ave SE": ("Como Court", "https://www.comocourt.com/", "HBG", {"aliases_add": ["1405 Como Ave SE", "1409 Como Ave SE"]}),
 "711 8th St SE": ("Marko Apartments", "https://www.markodinkytown.com/", None, {}), "725 7th St SE": ("Breton Apartments", None, None, {}),
 "1501 Como Ave SE": ("Local15 Apartments", "https://local15apts.com/", None, {}), "1100 18th Ave SE": ("The Telemark Apartments", "https://livetelemark.com/", None, {}),
 "1005 12th Ave SE": ("Green Corner Apartments", "https://greencornermpls.com/", "Golden Gate", {"aliases_add": ["1015 12th Ave SE"]}),
 "1015 University Ave SE": ("The Freund Haus", "https://www.freundhaus.com/", None, {}),
 "301 University Ave SE": ("301 University Ave SE", "https://livecloseminneapolis.com/property-details/?pid=3", "Live Close Minneapolis", {"reason": "manager's property page calls it an apartment community (1-2 bedroom homes); no 5+ unit licence row at this number"}), "800 4th St SE": ("800 4th St SE", "https://millenniummn.com/", MM, {"aliases_add": ["Brownstone Apartments"], "aliases_remove": ["U of M Housing"]}), "837 15th Ave SE": ("Elmwood Apartments - 837 15th Ave", "https://www.elmwood-properties.com/buildings/837-15th-ave-se", EL, {"reason": "one of the six buildings on the Elmwood site"}),
 "600 10th Ave SE": ("600 10th Ave Apartments", "http://60010thaveapts.com/", None, {}),
 "525 10th Ave SE": ("525 Tenth Apartments", None, None, {}),
 "628 University Ave SE": ("Cozē Flats", "https://www.cozeflats.com/", None, {}), "600 University Ave SE": ("Oliver & Wendell Apartments", "https://oliverandwendell.com/", "Riverton Community Housing", {}),
 "217 8th Ave SE": ("Redmond Apartments", "https://www.redmondaptsmpls.com/our-properties/", None, {"aliases_add": ["217-229 8th Ave SE"]}),
 "320 7th St SE": ("St. Anthony Village Apartments", "https://www.athomeapartments.com/community/st-anthony-village-apartments/", "At Home Apartments", {"reason": "one At Home community of 7 licensed buildings in Marcy-Holmes"}),
 "410 6th St SE": ("UofM Flats", "https://mosaicpartllc.com/", None, {}), "401 University Ave SE": ("Archer Apartments", None, None, {}),
 "330 9th St SE": ("9th Street Flats", "https://luminamgt.com/", "Lumina Management", {}), "116 Hennepin Ave E": ("The M on Hennepin", "https://www.themonhennepin.com/", None, {}),
 "200 University Ave SE": ("Expo", "https://www.expompls.com/", None, {}), "501 Main St SE": ("Mill & Main", "https://millandmain.com/", None, {"aliases_add": ["401 Main St SE"]}),
 "700 University Ave SE": ("Campus Apartments", "https://www.selainvestments.com/properties/south-east-minneapolis/", SELA, {"aliases_add": ["Campus Apartments 700-727 University SE"], "reason": "one Sela community: 700, 701, 708, 717, 718, 727 University Ave SE"}),
 "624 University Ave SE": ("Thomas Place", None, "DM Companies", {}), "807 4th St SE": ("Bookend on Campus", None, "DM Companies", {}),
 "325 8th Ave SE": ("8th on Campus", None, "DM Companies", {}), "526 11th Ave SE": ("11th on Campus", None, "DM Companies", {}), "3107 4th St SE": ("4th on Campus", None, "DM Companies", {}),
 "986 15th Ave SE": ("College Park Apartments", None, "DM Companies", {"aliases_add": ["982 15th Ave SE"]}),
 "707 University Ave SE": ("707 University Ave SE", None, None, {}), "813 University Ave SE": ("813 University Ave SE", "https://millenniummn.com/", MM, {}),
 "1724 Rollins Ave SE": ("Van Cleve Townhomes", "https://happyrentalsmn.com/", "Happy Rentals", {"aliases_add": ["1732 Rollins Ave SE"]}),
 "924 17th Ave SE": ("924 17th Ave SE", "https://happyrentalsmn.com/", "Happy Rentals", {}),
 "1040 Como Ave SE": ("Elmwood Apartments - 1040 Como", "https://www.elmwood-properties.com/buildings/1040-como-ave-se", EL, {}),
 "1100 Como Ave SE": ("Elmwood Apartments - 1100 Como", "https://www.elmwood-properties.com/buildings/1100-como-ave-se", EL, {}),
 "817 12th Ave SE": ("Elmwood Apartments - 817 12th Ave", "https://www.elmwood-properties.com/buildings/817-12th-ave-se", EL, {}),
 "823 15th Ave SE": ("Elmwood Apartments - 823 15th Ave", "https://www.elmwood-properties.com/buildings/823-15th-ave-se", EL, {}),
 "1420 Rollins Ave SE": ("Elmwood Apartments - Rollins", "https://www.elmwood-properties.com/", EL, {"aliases_add": ["1402 Rollins Ave SE", "1410 Rollins Ave SE"]}),
 "601 Main St SE": ("Stone Arch Apartments", "https://www.stonearchapts1.com/", "HBG", {"aliases_add": ["701 Main St SE"], "reason": "own FAQ: market-rate units are open to full-time students (the tax-credit units are not)"}),
 # --- co-ops
 "1721 University Ave SE": ("Students' Cooperative", "https://studentscoop.org/", None, {"building_type": "co_op"}),
 "1220 Brook Ave SE": ("Brook Avenue Housing Co-op", "https://riverton.org/brook", "Riverton Community Housing", {"building_type": "co_op"}),
 "1227 4th St SE": ("Fourth Street Housing Co-op", "https://riverton.org/fourth-street", "Riverton Community Housing", {"building_type": "co_op"}),
 "700 10th Ave SE": ("Marcy Park Student Housing Co-op", "https://riverton.org/marcy-park", "Riverton Community Housing", {"building_type": "co_op"}),
 "2300 Franklin Ave E": ("Franklin Housing Cooperative", "https://riverton.org/franklin", "Riverton Community Housing", {"building_type": "co_op", "aliases_add": ["2329 9th St S"]}),
 "2425-2647 Cole Ave SE": ("Cole Townhomes Co-op", "https://riverton.org/cole", "Riverton Community Housing", {"building_type": "co_op"}),
 "1024 27th Ave SE": ("Como Student Community Cooperative", "https://cscc.umn.edu/", None, {"building_type": "co_op"}),
 "700 4th St SE": ("700 4th St SE", None, None, {"aliases_remove": ["4th and Park"], "publish_hold": "licensed 8-unit building, individual owner; no public page, rent or layout found", "reason": "12-15: the name 4th and Park belongs to 700 4th St S (Weidner, 350 units); listing sites mixed the two"}),
 "1400 2nd St S": ("Seven Corners Apartments", "https://sevencorners.trellismn.org/", "Trellis Management", {"reason": "r/uofmn (2 threads: many graduate students live there) + own site: offered 'to students and the working community', income limits only on select discounted units"}),
 "2015 Riverside Ave": ("Karinsplass Apartments", "https://karinsplass.trellismn.org/", "Trellis Management", {"reason": "own rental criteria page: market-rate units open to anyone at 2x rent, income limits only on its affordable units; next to the West Bank campus"}),
 "1469 Cleveland Ave N": ("Minnesota Students' Cooperative", "https://sites.google.com/site/mnstudentscoop/", None, {"building_type": "co_op", "aliases_remove": ["Main House"], "aliases_add": ["MnStudentsCoop", "Minnesota Students Co-Op", "Ekklesia House", "Keda House", "1475 Cleveland Ave N", "1403 Cleveland Ave N", "1399 Cleveland Ave N", "1393 Cleveland Ave N"], "reason": "r/uofmn (2 threads) + own site: student co-op, five houses (41 private rooms) facing the St. Paul campus"}),
 "1250 Fifield St": ("Commonwealth Terrace Cooperative", "https://umnctc.org/", None, {"building_type": "co_op"}),
 # --- Stadium Village / Prospect Park
 "1016 Washington Ave SE": ("WaHu Apartments", "https://liveatwahu.com/", None, {}), "2428 Delaware St SE": ("Solhaus Apartments & Tower", "https://livesolhaus.com/", None, {"aliases_add": ["Solhaus Tower"]}),
 "2508 Delaware St SE": ("The Quad on Delaware", "https://www.quadondelaware.com/", None, {"aliases_add": ["Stadium View"]}), "2515 University Ave SE": ("University Village", "https://www.umnvillage.com/", None, {}),
 "2600 University Ave SE": ("Accolade Minneapolis", "https://accolademinneapolis.com/", None, {"aliases_remove": ["University Flats", "2600 University Ave SE"]}), "2655 Essex St SE": ("Factory Lofts", "https://factoryloftsmpls.com/", None, {}),
 "2701 4th St SE": ("44 North Apartments", "https://44northapartments.com/", None, {"aliases_add": ["2717 4th St SE", "2635 4th St SE"]}), "2813 4th St SE": ("HERE Minneapolis", "https://hereminneapolis.com/", None, {}),
 "2929 University Ave SE": ("The Link Minneapolis", None, None, {}), "616 Washington Ave SE": ("The Station on Washington", "https://www.liveatthestation.com/", None, {}),
 "716 Washington Ave SE": ("The 700 on Washington", None, None, {}), "850 Washington Ave SE": ("Stadium Village Flats", "https://stadiumvillageflats.com/", None, {}),
 "920 Delaware St SE": ("Argyle House", "https://www.dinnaken.com/", "Dinnaken Properties", {}), "900 Washington Ave SE": ("Dinnaken House", "https://www.dinnaken.com/", "Dinnaken Properties", {"aliases_add": ["910 Washington Ave SE"], "aliases_remove": ["Argyle House - 920 Delaware Street SE", "Dinnaken Housing / UMFREA"]}),
 "609 Oak St SE": ("Tairrie House", "https://www.dinnaken.com/", "Dinnaken Properties", {}), "605 Ontario St SE": ("Fulton Townhomes", "https://www.dinnaken.com/", "Dinnaken Properties", {}),
 "633 Ontario St SE": ("Eagle Crossing", "https://millenniummn.com/", MM, {}), "2949 4th St SE": ("Green on 4th", "https://www.greenon4th.com/", None, {}),
 "3020 University Ave SE": ("3020 on the Rail", "https://www.inthecityapartments.com/3020-on-the-rail", "In the City Apartments", {}), "48 27th Ave SE": ("Yale Place", "https://www.hornigcompanies.com/property/yale-place", "Hornig Companies", {}),
 "1217 Yale Ave SE": ("Yale Townhomes", "https://www.hornigcompanies.com/property/yale-houses", "Hornig Companies", {"aliases_add": ["Yale Houses"]}),
 "485 Malcolm Ave SE": ("The Station at Malcolm Yards", "https://www.malcolmstationapartments.com/", "HBG", {}), "810 Thornton St SE": ("Thornton Place Apartments", "https://www.hornigcompanies.com/thornton-place-apartments", "Hornig Companies", {}),
 "11 River Terrace Ct": ("River Terrace Apartments", "https://www.hornigcompanies.com/", "Hornig Companies", {"aliases_add": ["2101-2125 E River Terrace", "1-35 River Terrace Ct"], "reason": "one Hornig community: 1, 2, 11, 12, 22, 35 River Terrace Ct + 2101, 2115, 2125 East River Terrace"}),
 "301 Saint Anthony Ave": ("East River Plaza Apartments", None, "Arcadia Management", {}), "22 27th Ave SE": ("22 on the River", "https://www.22ontheriver.com/", None, {}),
 "19 27th Ave SE": ("19 27th Ave SE", "https://uofmapts.com/19-27th-ave-se", "uofmapts.com", {}), "11 27th Ave SE": ("11 27th Ave SE", "https://uofmapts.com/11-27th-ave-se", "uofmapts.com", {}), "237 Cecil St SE": ("237 Cecil St SE", "https://uofmapts.com/237-cecil-st-se", "uofmapts.com", {}),
 "950 Jefferson Commons Cir": ("The Pavilion on Berry", "https://pavilion-berry.com/", None, {}), "808 Berry St": ("808 Berry Place Apartments", "https://www.808berry.com/", None, {}),
 "2700 University Ave W": ("2700 University", "https://www.2700university.com/", None, {}), "2424 W. Territorial Road, St. Paul, MN": ("The Mason", "https://www.themasonmsp.com/", None, {}),
 "115 Bedford St SE": ("115 Bedford St SE", "https://matcominc.com/available-properties/", "MATCOM", {}), "947 17th Ave SE": ("947 17th Ave SE", None, "Minnesota Apartments", {}),
 # --- Cedar-Riverside / Seward
 "1414 3rd St S": ("Studios at 7 Corners", "https://hartleyproperties.com/", "Hartley Properties", {}), "1849 Washington Ave S": ("GrandMarc Seven Corners", None, "American Campus Communities", {}),
 "1800 Washington Ave S": ("7West Apartments", "https://www.7westapts.com/", "Weidner", {}), "515 15th Ave S": ("Five15 on the Park", "https://www.515onthepark.com/", None, {}),
 "904 21st Ave S": ("904 21st Ave S", "https://millenniummn.com/property/904-21st-ave-s-2br/", MM, {}), "413 Cedar Ave S": ("Bina Apartments", None, None, {}),
 "2520 8th St S": ("Luna Apartments", "https://www.lunaminneapolis.com/", None, {"reason": "own site: U of M West Bank / Medical Center / Augsburg"}), "2220 Snelling Ave": ("The Bessemer at Seward Commons", "https://www.thebessemermpls.com/", "Bader", {}),
 "2220 Franklin Ave E": ("Cedars 94 Apartments", "https://www.mycedars94home.com/", None, {}), "2107 21st Ave S": ("Bridgewater Crossing Apartments", "https://www.qt-propertymanagement.com/", "QT Property Management", {"aliases_add": ["2101 21st Ave S"]}),
 "1111 7th Street S": ("The Villa Apartments", "https://hartleyproperties.com/", "Hartley Properties", {}),
 "1319 Hennepin Ave E": ("Hennepin Apartments", "https://chrisprop.com/property-details/?pid=7", "Chris Properties", {}), "319 Garfield St NE": ("Garfield Apartments", "https://chrisprop.com/property-details/?pid=6", "Chris Properties", {}),
 "2618 Essex St SE": ("2618 Essex St SE", "https://gbgroupproperties.com/2618-essex-west.html", "GB Group Properties", {}), "2630 Essex St SE": ("2630 Essex St SE", "https://gbgroupproperties.com/2630-essex-east.html", "GB Group Properties", {}),
 "1122 Como Ave SE": ("1122 Como Ave SE", None, "Pergola Management", {}), "940 Franklin Terrace": ("Riverside Flats", "https://krcapartments.com/property-detail/riverside-flats/", "KRCA", {"aliases_add": ["940 Franklin Terr"], "reason": "river edge of Seward, 1.4 km; own site FAQ addresses student applicants"}),
 # --- St. Paul campus (walking distance, own manager page)
 "2333 Priscilla St": ("Priscilla Street Apartments", "https://www.inthecityapartments.com/priscilla-street", "In the City Apartments", {"reason": "own site markets to St. Paul campus (vet) students"}),
 "2280 Priscilla St": ("Priscilla Standish Apartments", "https://www.priscillastandish.com/", None, {"reason": "own site names the University of Minnesota; St. Paul campus"}),
 "2044 Brewster St": ("Alden Park Apartments", "https://krcapartments.com/property-detail/alden-park/", "KRCA", {"reason": "1.3 km from the St. Paul campus; own site FAQ addresses student applicants"}),
 "2124 Como Ave": ("Como Apartments", "https://krcapartments.com/property-detail/?propID=543", "KRCA", {"reason": "1.1 km from the St. Paul campus; own site FAQ addresses student applicants"}),
 "1988 Brewster St": ("Brewster Place", "https://www.brewsterplaceapartments.com/", None, {"reason": "1.3 km from the St. Paul campus on the Como Ave corridor"}),
 "2301 Como Ave": ("Park24 Apartments", "https://www.park-24.com/", None, {"reason": "1.0 km from the St. Paul campus"}), "2186 Scudder St": ("St. Anthony Park Apartments", "https://bbhmanagementco.com/st-anthony-park.html", "BBH Management", {"reason": "1.2 km from the St. Paul campus"}),
 # --- student evidence outside the core (own site markets to U of M, or U directory)
 "1111 Washington Ave S": ("Ox-Op", "https://www.oxopmpls.com/", None, {"publish_hold": "in Downtown East by the city's neighborhood map, no student evidence; 11 min walk: waits on QUESTIONS Q13"}), 
 "315 1st Ave NE": ("NordHaus Apartments", "https://www.livenordhaus.com/", None, {}), "22 University Ave NE": ("Neon Flats Apartments", "https://www.neonflats.com/", None, {}), "309 Ulysses St NE": ("Rym Apartments", "https://www.rymapts.com/", None, {}),
 "1180 Tyler St NE": ("Tyler Street Stacks", "https://www.tylerstreetstacks.com/", None, {}), "760 Raymond Ave": ("MODA on Raymond", "https://www.getyourmodaon.com/", None, {}),
 "2262 Como Ave": ("Milton Square", "https://www.miltonsquare.com/", None, {}), "1611 Pleasant St": ("City Gables", "https://zpg.com/city-gables/", None, {}), "1570 Eustis St": ("Greenway Village Apartments", None, None, {}),
 "1622 Carl St": ("Lauderdale Hollows Apartments", "https://mgmmgmt.net/", "MGM Management", {}), "1080 Raymond Ave": ("Nordic Court", "https://mgmmgmt.net/", "MGM Management", {}),
}
MERGE = {  # duplicate / second building of the same community -> target address
 "805 15th Ave SE": ["801 15th Ave SE"], "609 Huron Blvd SE": ["621 Huron Blvd SE", "631 Huron Blvd SE", "641 Huron Blvd SE", "611 Huron Blvd SE"],
 "313 Oak St SE": ["309 Oak St SE"], "310 15th Ave SE": ["306 15th Ave SE", "1501 University Ave SE", "1400 University Ave NE", "1400 University Ave SE"], "406 12th Ave SE": ["412 12th Ave SE"], "814 13th Ave SE": ["815 14th Ave SE"],
 "1611 8th St SE": ["1599 8th St SE"], "1701 Elm St SE": ["1725 Elm St SE"], "721 15th Ave SE": ["727 15th Ave SE"], "621 15th Ave SE": ["629 15th Ave SE"],
 "1005 15th Ave SE": ["1405 Como Ave SE", "1409 Como Ave SE"], "1005 12th Ave SE": ["1015 12th Ave SE"], "1011 4th St SE": ["1015 4th St SE"],
 "320 7th St SE": ["407 7th St SE", "519 3rd Ave SE", "309 6th St SE", "209 5th St SE", "520 2nd Ave SE", "323 7th St SE"], "410 6th St SE": [],
 "116 Hennepin Ave E": ["10 2nd St SE"], "501 Main St SE": ["401 Main St SE"], "700 University Ave SE": ["701 University Ave SE", "708 University Ave SE", "717 University Ave SE", "718 University Ave SE", "727 University Ave SE"],
 "986 15th Ave SE": ["982 15th Ave SE"], "1724 Rollins Ave SE": ["1732 Rollins Ave SE"], "1420 Rollins Ave SE": ["1402 Rollins Ave SE", "1410 Rollins Ave SE"], "823 15th Ave SE": ["829 15th Ave SE"],
 "2300 Franklin Ave E": ["2329 9th St S"], "1414 3rd St S": ["1412 3rd St S"], "2600 University Ave SE": ["2630 University Ave SE", "2650 University Ave SE"], "1250 Fifield St": ["1250 Fifield Ave"], "940 Franklin Terrace": ["940 Franklin Terr"], "301 Saint Anthony Ave": ["301 St Anthony Ave SE"], "2425-2647 Cole Ave SE": ["2425 Cole Ave SE", "2437 Cole Ave SE", "2525 Cole Ave SE", "2537 Cole Ave SE", "2625 Cole Ave SE", "2637 Cole Ave SE"],
 "2428 Delaware St SE": ["515 Huron Blvd SE"], "2701 4th St SE": ["2717 4th St SE", "2635 4th St SE"], "900 Washington Ave SE": ["910 Washington Ave SE"],
 "11 River Terrace Ct": ["1 River Terrace Ct", "2 River Terrace Ct", "12 River Terrace Ct", "22 River Terrace Ct", "35 River Terrace Ct", "2101 East River Terr", "2115 East River Terr", "2125 East River Terr"],
 "2107 21st Ave S": ["2101 21st Ave S"], "217 8th Ave SE": ["219 8th Ave SE", "623 University Ave SE", "627 University Ave SE", "613 University Ave SE"], "309 Ulysses St NE": [], "601 Main St SE": ["701 Main St SE"], "150 26th Ave SE": ["101199 26th Ave SE"], "1119 4th St SE": [],
}
SUB = "subsidised / income-restricted / senior housing (dropped by the non-rental rule): "
REJECT = [  # (regex on "name | address", reason)
 (r"Coffman Memorial|Stadium Village Station|Security Building|Ironclad|Northcountry|OpenTabs|Expo Resident Garage|^Augsburg \||Iret|Apartment Shop|Dale Terrace Apartments LP|U of M Housing", "not a rental building (union, transit, office, garage)"),
 (r"housing\.umn|Yudof|Keeler|Wilkins Hall|Frontier Hall|West Bank Townhouses|Centennial|Middlebrook|Pioneer Hall|Comstock|Territorial|Bailey Hall|Sanford Hall|17th Avenue|Radius Hall", "University residence hall / University apartment (contract housing)"),
 (r"Anderson Residence Hall|Urness Hall|Luther Hall|Bockman Hall|Main House \||Augustana", "college / seminary residence hall"),
 (r"Riverside Plaza|River side plaza|The Cedars|Cedar \||Cedar High|615 4th St S|1515 4th St S|1601 4th St S|1530 6th St S|1600 6th St S|1602 6th St S|1610 6th St S|1630 6th St S|1632 6th St S|619 Cedar|Abeamos", SUB + "Riverside Plaza / Cedars public housing"),
 (r"520 2nd St SE", SUB + "Stone Arch II, own FAQ: full-time students are in general not eligible (tax credit)"), (r"Rivkin", SUB + "own site: Housing Tax Credit, 30/50/60% AMI"),
 (r"Flats at Malcolm Yards|505 Malcolm", SUB + "own FAQ: full-time students are in general not eligible"), (r"The Louis Apartments", SUB + "own site: funding-program student-status rules"),
 (r"A-Mill|400 2nd St SE", SUB + "household income, student status and artist restrictions on own site"), (r"Millberry|Legends at Berry", SUB + "household income and student status limits on own site (Legends: 62+)"),
 (r"Glendale|Heltzer|Hiawatha Towers|Elliot Twins|Spring Manor|mphaonline|Success Family|Seward Tower|Labor Retreat|Holmes Greenway|418 Central Ave SE|Wadaag|Red Lake Ap|Mino-Bim|Karinsplass|Kosciolek|Commonbond|Elliot Court|Barnabas|Aeon|Pinecliff|Pine Cliff|Buri|Barrington|Heritage Apartments|Balmoral|Adams Apart|Elms Apart|Wellstone|The Rose Apart|Jourdain|Lamoreaux|Phillips|Little Earth|Village at Franklin|Many Rivers|Bloomington Court|Sage Green|Seven Spruce|RS EDEN|Catholic Charities|Maples Co-op|Whittier Comm|City Flats|Oakland Square|28th Street House|Minneapolis Manor|Andrew Residence|Hiawatha Commons|St\. Paul's Home|Brook Commons|Rising Cedar|Minnehaha 94|Colonial Flats|Seward Square|Seward Commons \||Solhavn|Holmes Park Village|320 2nd Ave SE|308 2nd Ave SE|309 3rd Ave SE|321 3rd Ave SE|2515 9th St S|924 3rd Ave NE", SUB + "operator or name identifies it as public / Section 8 / supportive / tax-credit housing"),
 (r"Condo|La Rive|Bridgewater Lofts|Stonebridge|Eleven on the River|Zenith|Humboldt|Washburn|Whitney|Village Lofts|Emerald Gardens|Metro Lofts \||Stone Arch Lofts|Riverview Tower|Calumet|Cobalt|Phoenix on the River|Winslow|Falls and Pinnacle|20 2nd St NE|Flour Sack|521 2nd St SE|Riverwest|Linnea|Legacy Cond|Lourdes|East River Mews|Durkee|301 Oak Grove|918 Lofts|1200 On The Mall|Pillsbury A Mill", "owner-occupied condominium / townhome association (no leasing office)"),
 (r"700 (?:S )?4th St S\b|700 S 4th St\b|4th & Park|240 Park Ave", "downtown, no student evidence"),   # Elijah 2026-12-15 (Q7)
 (r"1400 2nd St S\b", SUB + "Trellis (Rooted in affordable housing)"), (r"1120 5th St SE", "ministry house (cru.org), not a rental building"), (r"432 4th St SE", "supportive-services operator (not open rental)"),
 (r"^Go Gopher Rentals|Berkeley Rentals|C&E Living", "manager / brand office, buildings have their own rows"),
 (r"^424 apt|Little Tudor", "duplex / single house (own site says so)"), (r"Freund Haus.*521|^Duplex Rental|Gopher Manor|^Apartment \||Mercury's Place|Elmwood Apartments 918|Nexton|1387 Cleveland|Beautiful, Quiet|Little Tudor.*duplex", "single house / duplex / personal pin"),
]
AREA = r"Hencen|700 Central|125 7th St SE|Red 20|13 5th St NE|208 Hennepin Ave E|Rafter|Pompadour|Odin Ap|24 University Ave NE|Bracketts|3525 27th St E|Home CW|730 Stinson|925 30th Ave S|912 22nd Ave S|915 20th Ave S|2020 22nd Ave S|2104 22nd Ave S|401 1st Ave NE|115 5th St NE"
HOLD = {key(a): r for a, r in (json.loads((D / "hold_list.json").read_text()) if (D / "hold_list.json").exists() else {}).items()}   # written by passes.py; address -> reason (kept, publish_hold); filled after the identity pass
PENDING_AREA = "outside the student neighbourhoods and no student evidence (not in the U directory, own site does not address U of M students, no r/uofmn thread)"
# names r/uofmn uses (reddit_review.json holds the proof per name): old names and short names, confirmed by address or the building's own site
REDDIT_ALIASES = {
 "The Quad on Delaware": ["The Quad"], "Dinnaken House": ["Dinnaken", "Dinnakin"], "The Bridges Dinkytown": ["The Bridges"], "Chateau Student Housing Co-op": ["The Chateau"],
 "Venue at Dinkytown": ["The Venue"], "Argyle House": ["Argyle"], "NorthStar Apartments Dinkytown": ["Northstar", "North Star"], "UNCOMMON Dinkytown": ["Uncommon"], "Bierman Place": ["Bierman"],
 "GrandMarc Seven Corners": ["GrandMarc", "GrandMarc 7 Corners"], "Identity Dinkytown": ["Identity"], "1301 University": ["1301 Apartments"],
 "FloCo Fusion": ["FloCo"], "Florence Court": ["Old FloCo"], "University Commons": ["U Commons"], "The Pavilion on Berry": ["Jefferson at Berry", "Pavilion at Berry", "Berry on Pavilion"],
 "44 North Apartments": ["Metro Park East", "44North"], "Gould Apartments": ["The Brownstones"], "Brook Avenue Housing Co-op": ["Brook Ave Co-op", "Brook Ave Housing Co-op"], "Fieldhouse Dinkytown": ["Fieldhouse Dinky"], "The Standard at Dinkytown": ["The Standard"], "Commonwealth Terrace Cooperative": ["Commonwealth Terrace Co-op", "CTC"],
 "Como Student Community Cooperative": ["CSCC", "Como Co-op"], "The Denn Apartments": ["The Denn Dinkytown"], "Green on 4th": ["Green on Fourth"], "The 700 on Washington": ["The 700"],
 "University Village": ["UMN Village"], "Fourth Street Housing Co-op": ["4th Street Co-op"], "525 Tenth Apartments": ["Dinkytown Flats"],
}
RESCUE = {}   # 12-15 after the Reddit pass: none of the 48 rejected names or addresses appears in the corpus (reddit_review.json); named building outside the core -> r/uofmn evidence (filled after the Reddit pass)
PORTAL = {"millenniummn.com": ("millenniummn", MM, "https://millenniummn.com/"), "milleniummn.com": ("millenniummn", MM, "https://millenniummn.com/"), "mydmco.com": ("dmcompanies", "DM Companies", "https://www.mydmco.com/"),
 "matcominc.com": ("matcominc", "MATCOM", "https://matcominc.com/available-properties/"), "mnapts.com": ("minnesotaapts", "Minnesota Apartments", "https://minnesotaapts.appfolio.com/listings")}
KM = {key(a): (a, v) for a, v in KEEP.items()}; MG = {key(a): t for t, L in MERGE.items() for a in L}
CORE = {"Dinkytown", "Stadium Village", "Marcy-Holmes", "Southeast Como", "Prospect Park", "Cedar-Riverside"}

def load(p, d): return json.loads((D / p).read_text()) if (D / p).exists() else d
def main(src="roster_ranked.json", write=True):
    ranked = load(src, []); ev = load("cache/address_evidence.json", {}); lic = {key(x["address"]): x for x in load("cand_manual.json", [])}
    ident = {key(x["address"]): x for x in load("identify_results.json", [])}; extra = load("review_extra.json", {})
    out, seen, log = [], {}, []
    def add(b, status, **k):
        if status == "KEEP" and not k.get("publish_hold"): k["publish_hold"] = HOLD.get(key(b.get("address") or ""))
        if status == "KEEP" and k.get("canonical_name", b["canonical_name"]) in REDDIT_ALIASES: k["aliases_add"] = list(dict.fromkeys([*(k.get("aliases_add") or []), *REDDIT_ALIASES[k.get("canonical_name", b["canonical_name"])]]))
        out.append({"original_name": b["canonical_name"], "status": status, **{a: c for a, c in k.items() if c not in (None, [], "")}}); log.append((status, b["canonical_name"], b.get("address"), k.get("reason")))
    for b in ranked:
        k = key(b.get("address") or "") or key(b["canonical_name"]); tag = f"{b['canonical_name']} | {b.get('address') or ''}"; al = " ".join(b.get("aliases") or [])
        if k in KM:
            a, (nm, url, mgr, x) = KM[k]
            if k in seen: add(b, "ALIAS_TO", canonical_name=nm, reason=f"same building as {nm} ({a})"); continue
            seen[k] = nm
            add(b, "KEEP", canonical_name=nm, website_url=url, manager=mgr, **{"reason": "named building, address checked against licence / own site", **x}); continue
        if k in MG:
            t = KEEP[MG[k]]; add(b, "ALIAS_TO", canonical_name=t[0], reason=f"part of {t[0]} ({MG[k]})"); continue
        if b["canonical_name"].startswith("Green Corner"): add(b, "ALIAS_TO", canonical_name="Green Corner Apartments", reason="same complex (1005 + 1015 12th Ave SE)"); continue
        r = next((why for rx, why in REJECT if re.search(rx, tag, re.I)), None)
        if r: add(b, "REJECT_PROPERTY_ROW", reason=r); continue
        if re.search(AREA, tag) and b["canonical_name"] not in RESCUE: add(b, "REJECT_PROPERTY_ROW", reason=PENDING_AREA); continue
        if k in seen: add(b, "ALIAS_TO", canonical_name=seen[k], reason="same street address"); continue
        e = ev.get(k, {}); i = dict(ident.get(k, {})); l = lic.get(k); i["building_name"] = re.sub(r"\s*\(.*", "", i.get("building_name") or "").strip() or None
        mgr = next((w for w in e if not w.startswith(("appfolio", "directory"))), None); url = e.get(mgr) if mgr else None
        ap = next((w.split(":")[1] for w in e if w.startswith("appfolio")), None)
        if l and (mgr or ap or i.get("page_url")):
            nm = i.get("building_name") or (None if re.match(r"\d", b["canonical_name"]) else b["canonical_name"]) or b["address"].split(",")[0]
            add(b, "KEEP", canonical_name=nm, website_url=i.get("page_url") or url or (f"https://{ap}.appfolio.com/listings" if ap else None), manager=i.get("manager_company") or mgr,
                reason=f"licensed {l['units']}-unit building; manager page / listings print this address"); seen[k] = nm; continue
        if l and e.get("directory"): 
            d = e["directory"][0]; add(b, "KEEP", canonical_name=b["canonical_name"], manager=d[2], reason=f"licensed {l['units']}-unit building in the U's off-campus directory"); seen[k] = b["canonical_name"]; continue
        if l and l.get("manager_domain") in PORTAL and l["units"] >= 8:
            p = PORTAL[l["manager_domain"]]; add(b, "KEEP", canonical_name=i.get("building_name") or b["canonical_name"], website_url=p[2], manager=p[1],
                reason=f"licensed {l['units']}-unit building; licence contact is {p[1]}, which lists its vacancies on {p[0]}.appfolio.com"); seen[k] = b["canonical_name"]; continue
        if b["canonical_name"] in extra: add(b, **extra[b["canonical_name"]]); continue
        if l:
            if re.search("condo", (ident.get(k, {}).get("building_name") or "") + (i.get("manager_company") or ""), re.I): add(b, "REJECT_PROPERTY_ROW", reason="condominium: units rented one by one by private owners, no building page"); continue
            if i.get("building_name") and l["units"] >= 8: add(b, "KEEP", canonical_name=i["building_name"], manager=i.get("manager_company"), publish_hold="identity known, no public page of its own", reason=f"licensed {l['units']}-unit building, name found, no own page"); continue
            if l["units"] >= 15: add(b, "KEEP", canonical_name=b["canonical_name"], publish_hold="licence only: no public name, manager page or rent found", reason=f"licensed {l['units']}-unit building; no web source after the searches"); continue
            add(b, "REJECT_PROPERTY_ROW", reason=f"licensed {l['units']}-unit building with no name, manager page, listing or directory entry (nothing to publish)"); continue
        t = (b.get("building_type") or ""); fam = set(b.get("source_families") or [])
        if fam == {"rcp"}: add(b, "REJECT_PROPERTY_ROW", reason="directory entry only: not a licensed building of 5+ units (house / plex / single unit)"); continue
        if b["canonical_name"] in RESCUE: add(b, "KEEP", reason=RESCUE[b["canonical_name"]]); continue
        hood = b.get("neighborhood") in CORE and b["dist_campus_m"] < 2100
        if hood and "places" in fam and not b.get("website"): add(b, "REJECT_PROPERTY_ROW", reason="Google pin only: no licence of 5+ units at this address, no website, not in the U directory"); continue
        if hood and fam <= {"pm", "rcp"}: add(b, "REJECT_PROPERTY_ROW", reason="manager-site listing of a house / duplex / plex: no rental licence of 5+ units at this address"); continue
        if not hood: add(b, "REJECT_PROPERTY_ROW", reason=PENDING_AREA); continue
        add(b, "REVIEW", reason="UNDECIDED"); 
    orig = {x["canonical_name"]: x["original_name"] for x in out if x["status"] == "KEEP"}   # apply_resolutions wants the target's roster name
    for x in out:
        if x["status"] == "ALIAS_TO":
            x["alias_to"] = orig.get(x.pop("canonical_name"))
            if not x["alias_to"]: print("ALIAS WITHOUT TARGET", x); x["status"] = "KEEP"; x.pop("alias_to")
    if write: (D / "resolutions.json").write_text(json.dumps({"resolutions": out}, indent=1, ensure_ascii=False))
    from collections import Counter; print(Counter(x["status"] for x in out), "KEEP keys not in roster:", [v[0] for k, v in KM.items() if k not in seen])
    print("holds", sum(1 for x in out if x.get("publish_hold")))
    for s, n, a, r in log:
        if s == "REVIEW": print("REVIEW", n, "|", a)
    return out
if __name__ == "__main__": main(*(sys.argv[1:2] or ["roster_ranked.json"]))
