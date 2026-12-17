"""Hand decisions for the UW roster, keyed by street key (base.key). Read beside the evidence in cache/base.json, 2026-12-15."""
MERGE = {"4115 roosevelt way ne": ["4060 9 ave ne"], "4616 22 ave ne": ["4618 22 ave ne"], "2257 ne 53 st": ["2251 ne 53 st"],
 "4309 7 ave ne": ["660 ne 43 st"], "4220 12 ave ne": ["4215 brooklyn ave ne"], "4751 12 ave ne": ["4744 12 ave ne"], "4801 24 ave ne": ["2400 ne 49 st"], "4215 9 ave ne": ["4217 9 ave ne", "4221 9 ave ne"],
 "4322 7 ave ne": ["4328 7 ave ne"], "4520 7 ave ne": ["4524 7 ave ne"], "4036 8 ave ne": ["4032 8 ave ne"], "5260 university way ne": ["5268 university way ne"], "4750 16 ave ne": ["4754 16 ave ne"],
 "4200 university way ne": ["1404 ne 42 st"], "5233 brooklyn ave ne": ["5227 brooklyn ave ne"], "4557 university way ne": ["1315 ne 47 st"]}
UNITS = {"4616 22 ave ne": 52, "2251 ne blakeley st": 17, "2257 ne 53 st": 18, "4309 7 ave ne": 47, "5233 brooklyn ave ne": 17}   # one complex counted twice (registration and county use different numbers)
IR = "income-restricted or subsidised housing, not open to ordinary students"
REJECT = {"4550 16 ave ne": IR, "4750 15 ave ne": IR, "4719 12 ave ne": IR, "5019 roosevelt way ne": IR, "5228 15 ave ne": IR, "4700 12 ave ne": IR, "4544 7 ave ne": IR, "2401 ne blakeley st": IR + " (senior)",
 "6620 roosevelt way ne": IR, "1215 n 45 st": IR, "10345 meridian ave n": IR, "1906 ne 45 st": "rooming / chapter house (county: 23 rooms, 94 beds), not registered as a rental",
 "4528 18 ave ne": "not registered as a rental, no name or source (Greek Row block)", "4737 18 ave ne": "not registered as a rental, no name or source (Greek Row block)",
 "1814 franklin ave e": "single private suite from the directory, not a building", "2512 ne 65 st": "single unit from the directory, not a building", "417 e union st": "page that names UW is a legal foundation, no tie",
 "1633 boylston ave": "page text is the manager's area blurb, no tie to UW", "1220 n 45 st": "UW only in the manager's menu, no tie", "4711 ravenna ave ne": "5 units, not registered, no source", "5703 18 ave ne": "house with rooms, not registered, no source"}
H = "not_searched: no site, manager page or feed found with free sources; web search still open"
NAME = {"5515 15 ave ne": "Outrigger Apartments", "4040 7 ave ne": "Gilman Apartments (U-District Student Housing Lakeview)", "902 ne 43 st": "902 Apartments", "4233 9 ave ne": "Kelsey Apartments", "4233 7 ave ne": "Apex Apartments",
 "800 ne 42 st": "Campus Heights Apartments", "4029 7 ave ne": "Portage Bay Flats", "4315 7 ave ne": "4315 Lofts", "4115 roosevelt way ne": "Allegro Apartments", "4220 12 ave ne": "The Standard at Seattle", "4123 12 ave ne": "Identity Seattle Building D",
 "4106 12 ave ne": "NORA Apartments", "4322 7 ave ne": "Campus View Apartments", "4520 7 ave ne": "Cielo aPodments", "4036 8 ave ne": "Morino aPodments", "4309 7 ave ne": "Trovere aPodments", "4215 9 ave ne": "Radian Apartments", "4801 24 ave ne": "Trailside",
 "4106 brooklyn ave ne": "Brooklyn Plaza Apartments", "4142 12 ave ne": "Sun Property Apartments", "4513 university way ne": "St. Moritz Apartments", "4252 8 ave ne": "Willet Apartments", "5000 25 ave ne": "Nordheim Court", "1414 ne 42 st": "Russell Hall Apartments",
 "4305 roosevelt way ne": "Trinity 43rd Apartments", "4738 19 ave ne": "UPlace Apartments", "2251 ne blakeley st": "Trailwood Apartments", "5212 university way ne": "Totem Apartments", "802 ne 43 st": "DP Studio", "4740 ravenna ave ne": "Ravenna Cottages",
 "2257 ne 53 st": "Benton Court Apartments", "4200 university way ne": "La Paz Apartments", "5233 brooklyn ave ne": "LynMar Apartments", "4557 university way ne": "The Adelaide", "4750 16 ave ne": "Patricia Place", "4710 university way ne": "Yugo Seattle Wilsonian",
 "4515 brooklyn ave ne": "oLiv Seattle", "4759 15 ave ne": "Theory U District", "4730 university way ne": "Yugo Seattle Lothlorien", "4710 11 ave ne": "Savanna Apartments", "4005 15 ave ne": "Commodore Duchess Apartments", "4041 7 ave ne": "Iris Apartments",
 "4055 8 ave ne": "Lavita Apartments", "4030 7 ave ne": "Valhalla Apartments", "712 ne 43 st": "U-710 Apartments", "1407 ne 45 st": "Avenue Apartments", "5523 university way ne": "The U Building", "4519 18 ave ne": "Lavender Apartments", "4729 21 ave ne": "Husky Urban Living",
 "4741 18 ave ne": "The Row Apartments", "4746 20 ave ne": "Greta Apartments", "4751 21 ave ne": "Graceland Apartments", "5246 brooklyn ave ne": "Glendale Apartments", "4746 18 ave ne": "Sherwood Cooperative", "4720 17 ave ne": "Bradford House", "4731 18 ave ne": "The Olympic House",
 "5260 university way ne": "Ori on the Ave", "5107 24 ave ne": "Village Green Apartments", "4542 18 ave ne": "4542 18th Ave NE Apartments", "4749 16 ave ne": "4749 16th Ave NE Townhomes", "4704 22 ave ne": "4704 22nd Ave NE Apartments", "5219 university way ne": "5219 University Way NE Apartments", "4041 roosevelt way ne": "Augusta Apartments", "5260 15 ave ne": "University Court Apartments on 15th",
 "5644 university way ne": "University Park Apartments on the Ave", "5240 15 ave ne": "University Park Apartments on 15th", "5236 22 ave ne": "University View Apartments (5236 22nd Ave NE)", "2915 ne 52 st": "Hearthstone Apartments",
 "315 10 ave": "Soleil Apartments", "6301 65 ave ne": "Radford Court", "1815 bellevue ave": "Kulle Urban Living"}
TYPE = {"4746 18 ave ne": "co_op"}
for k in ("4515 brooklyn ave ne", "4759 15 ave ne", "4730 university way ne", "4710 university way ne", "4220 12 ave ne", "4126 12 ave ne", "4732 brooklyn ave ne", "5000 university way ne", "4535 12 ave ne", "4557 11 ave ne", "4801 24 ave ne", "4123 12 ave ne", "4106 12 ave ne", "4700 brooklyn ave ne", "4751 12 ave ne",
          "4616 22 ave ne", "4233 9 ave ne", "4233 7 ave ne", "4040 7 ave ne", "5000 25 ave ne", "4730 21 ave ne", "4138 brooklyn ave ne", "6301 65 ave ne"): TYPE[k] = "student_housing"
SITE = {"4115 roosevelt way ne": "https://www.allegro-apartments.com/", "4616 22 ave ne": "https://www.thepacificsunrise.com/", "4233 9 ave ne": "https://www.thekelseyapartments.com/", "4233 7 ave ne": "https://www.theapexapartments.com/", "4040 7 ave ne": "https://www.lakeviewudistrict.com/",
 "902 ne 43 st": "https://www.206pm.com/", "4513 university way ne": "https://www.seattlerentals.com/University-District/apartment/5694", "4327 8 ave ne": "https://www.uw-housing.com/property/westwood-apartments/", "4538 18 ave ne": "https://udistricthousing.com/properties/4538.php",
 "4746 18 ave ne": "http://sherwoodcooperative.org/", "4720 17 ave ne": "http://uwhousing.net/bradford.php", "4726 11 ave ne": "https://www.travigneapartments.com/", "6301 65 ave ne": "https://www.radfordcourtliving.com/", "315 10 ave": "https://soleil.prospectportal.com/", "4731 18 ave ne": "https://uwolympichouse.com/"}
Q = "question for Elijah: UW-owned apartments leased through their own site (university housing is normally left out)"
HOLD = {"5000 25 ave ne": Q, "6301 65 ave ne": Q, "4609 union bay pl ne": "extended-stay hotel apartments by the night, not a lease"}
HOLD.update({k: H for k in ("4305 roosevelt way ne", "4738 19 ave ne", "5212 university way ne", "802 ne 43 st", "4740 ravenna ave ne")})
RING_EXTRA = {"315 10 ave": "UW off-campus housing directory", "6301 65 ave ne": "UW off-campus housing directory", "1810 n 103 st": "own site names UW: within 15 minutes of the University of Washington by bus"}
ADDR = {"4309 7 ave ne": "4309 7th Ave NE", "5260 university way ne": "5260 University Way NE"}
ALIAS_DROP = {"LA TERRAZZA #309", "La Terrazza unit 602", "206 Property Management", "Waggin tales K-9 services", "University Housing", "Celine", "Edison", "BAL-DEN APTS", "雨孜公寓", "WPIMicroApartments", "Off Campus Residences", "Koss Property Management", "Tenant Den", "Living Apartment"}
# web search 2026-12-15 (name + address), 14 searches
MERGE["902 ne 43 st"] = ["4305 roosevelt way ne"]; UNITS["902 ne 43 st"] = 99; NAME["902 ne 43 st"] = "Trinity 43rd Apartments"; NAME.pop("4305 roosevelt way ne"); HOLD.pop("4305 roosevelt way ne")
MERGE["337 ne thornton pl"] = ["400 ne thornton pl"]; NAME["337 ne thornton pl"] = "Thornton Place"
SITE.update({"902 ne 43 st": "https://www.206pm.com/trinity-43rd-apartments", "800 ne 67 st": "https://eleanorapartments.com/", "900 ne 65 st": "https://www.roosterapartments.com/", "419 ne 71 st": "https://liveattheeddy.com/", "420 ne 72 st": "https://greenlakevillage.com/",
 "337 ne thornton pl": "https://thornton-place.com/", "1020 ne 63 st": "https://www.equityapartments.com/seattle/roosevelt/square-one-apartments", "10720 5 ave ne": "https://www.equityapartments.com/seattle/north-seattle/lane-apartments", "845 ne 66 st": "https://kavelaapartments.com/",
 "6300 9 ave ne": "https://www.corner63apartments.com/", "828 ne 66 st": "https://ironflats.com/", "4253 8 ave ne": "https://ivyhouseapartments.com/", "5625 15 ave ne": "https://www.jetcityrent.com/properties", "5003 15 ave ne": "https://davisonseattle.com/", "4123 12 ave ne": "https://www.identityseattle.com/"})
S = "searched by name and address 2026-12-15: only listing sites and a manager with no readable site; no current source we may use"
HOLD.update({"4105 brooklyn ave ne": S, "4115 brooklyn ave ne": S, "4116 12 ave ne": S, "4751 21 ave ne": S + " (manager Vellum Living)", "4746 20 ave ne": S + " (manager Vellum Living)", "4741 18 ave ne": S + " (manager Vellum Living)", "5000 12 ave ne": S + " (manager Vellum Living)", "4528 20 ave ne": S})
# building's own page on its manager's site, address printed on the page (slug_pages.py), and pages read by hand
import json as _j, pathlib as _p
SITE.update({k: u for k, u in _j.loads((_p.Path(__file__).parent / "site_pages.json").read_text()).items() if u})
_C = "https://www.cornellandassociates.com/university/"; _P = "https://pacificcrestre.com/properties/"
SITE.update({"5003 15 ave ne": _C + "davidson-apartments", "4513 university way ne": _C + "stmoritz-apartments", "1115 ne 52 st": _P + "52nd-street-52nd-street-apartments/", "2727 ne 55 st": _P + "laurel-apartments-laur/", "2300 ne 54 st": _P + "rpv-ravenna-park-vista/",
 "5204 15 ave ne": _P + "stonebridge-apartments/", "5502 29 ave ne": _P + "lee-lee-ann-apartments/", "5020 22 ave ne": _P + "ja-joann/", "2233 ne 46 st": "https://www.incityinc.com/u-district/bayview-apartments", "1205 ne 42 st": "https://www.fathompm.com/apartments-for-rent/villa-camini",
 "4510": "", "4710 university way ne": "https://www.infinitypm.com/seattle"}); SITE.pop("4510")
NAME.update({"5003 15 ave ne": "Davidson Apartments", "1115 ne 52 st": "52nd Street Apartments", "1205 ne 42 st": "Villa Camini", "5020 22 ave ne": "JoAnn Apartments"})
SITE.update({"4719 15 ave ne": "https://www.ainsleyseattle.com/", "4710 university way ne": "https://yugo.com/en-us/global/united-states-of-america/seattle-wa/yugo-seattle-wilsonian", "4730 university way ne": "https://yugo.com/en-us/global/united-states-of-america/seattle-wa/yugo-seattle-lothlorien",
 "700 ne 42 st": "https://uw-housing.com/property/husky-townhomes", "4549 20 ave ne": "https://uw-housing.com/property/university-townhomes-apartments"})
NAME.update({"700 ne 42 st": "Husky Townhomes", "4549 20 ave ne": "University Townhomes"})
SITE.update({"4324 8 ave ne": "https://apodment.com/properties/venetia", "4516 7 ave ne": "https://apodment.com/properties/strada", "5528 15 ave ne": "https://apodment.com/properties/palermo", "4309 7 ave ne": "https://apodment.com/properties/trovere", "4047 8 ave ne": "https://apodment.com/properties/avenida",
 "227 boylston ave e": "https://apodment.com/properties/cortena", "1304 e john st": "https://apodment.com/properties/centro", "10610 meridian ave n": "https://apodment.com/properties/lago", "6824 oswego pl ne": "https://www.redsidepartners.com/property/canopy/", "512 ne 103 st": "https://www.206pm.com/thornton-creek-apartments",
 "4106 brooklyn ave ne": "https://uwapartment.wordpress.com/bp/", "4504 16 ave ne": "https://uwapartment.wordpress.com/washington-square-amenities/", "4746 11 ave ne": "https://leeandassociatespm.com/apartment/5793", "4135 brooklyn ave ne": "https://www.leeandassociatespm.com/property?id=17837"})
ADDR.update({"6824 oswego pl ne": "6820 Oswego Pl NE"})
NAME.update({"4338 8 ave ne": "Dry Creek Apartments", "448 ne ravenna blvd": "Greenlake Park Place Apartments", "4724 22 ave ne": "Varsity Treehouse Apartments", "4220 8 ave ne": "Alder Apartments", "5255 15 ave ne": "Twin Maple Apartments", "5263 15 ave ne": "Twin Oaks Apartments", "4733 21 ave ne": "Sun Light Apartments"})
# a manager's home page says nothing about one building: no own page found, so no site (the feed or portal still prices it)
for k in ("710 ne 42 st", "2211 ne 50 st", "4134 11 ave ne", "4555 15 ave ne", "1018 ne 112 st", "4254 7 ave ne", "4427 5 ave ne", "5200 roosevelt way ne", "5226 22 ave ne", "5107 24 ave ne", "844 ne 69 st", "838 ne 69 st", "7311 roosevelt way ne", "1100 ne 47 st", "5625 15 ave ne", "4542 18 ave ne"): SITE[k] = None
SITE.update({"5521 15 ave ne": "https://www.northwestapartments.com/university-flats", "4742 20 ave ne": "https://www.apexpnw.com/property-page-template/juno-studios-", "4220 8 ave ne": "https://cohorealestate.com/property/alder/", "2237 n 106 st": None, "5200 university way ne": None, "1115 ne 43 st": None, "4629 21 ave ne": None})

# --- Reddit names (12-15 evening; verdicts in reddit_verdicts.json) and manager pages read since
MERGE["5011 ravenna ave ne"] = ["5021 ravenna ave ne", "5031 ravenna ave ne"]; NAME["5011 ravenna ave ne"] = "Varsity Village"; TYPE["5011 ravenna ave ne"] = "townhome"
NAME["4137 university way ne"] = "Bucklin Apartments"; NAME["431 14 ave e"] = "Capitola Apartments"; NAME["4135 brooklyn ave ne"] = "The Maverick (Building B)"
SITE.update({"4016 8 ave ne": "https://www.leeandassociatespm.com/", "5215 15 ave ne": "https://www.leeandassociatespm.com/", "2508 n 50 st": None, "431 14 ave e": None, "5011 ravenna ave ne": None})
# double check 2026-12-15: manager's own pages found (address printed on each page)
_SU = "https://sunsproperties.com/"; _TL = "https://tripalink.com/apartments/seattle/uw-university-district-off-campus-student-housing/"
SITE.update({"1100 ne 47 st": _SU + "sunrisecascade.html", "4733 21 ave ne": _SU + "sun-light.html", "4542 19 ave ne": _SU + "tas-investments.html", "4225 7 ave ne": _SU + "at-investments.html",
 "802 ne 43 st": _TL + "10000074", "5246 brooklyn ave ne": _TL + "10000086", "4229 7 ave ne": _TL + "10000013"})
NAME.update({"4542 19 ave ne": "TAS Investments", "4225 7 ave ne": "A&T Investments", "802 ne 43 st": "DP Studios"})
for _k in ("802 ne 43 st",): HOLD.pop(_k, None)
SITE.update({"10701 meridian ave n": "https://meridianplaceapartments.prospectportal.com/"}); NAME.update({"5263 university way ne": "Cohanim Renaissance", "5233 university way ne": "Cohanim Plaza"})
SITE.update({"5233 university way ne": "https://www.shirazman.com/plaza", "5263 university way ne": "https://www.shirazman.com/renaissance", "6700 roosevelt way ne": "https://www.rowanroosevelt.com/", "2237 n 106 st": "https://bestapartments.com/NorthCourt.html", "4536 16 ave ne": "http://4536apartment.com/",
 "4760 22 ave ne": "https://www.leeandassociatespm.com/property?id=4648", "4754 22 ave ne": "https://www.leeandassociatespm.com/property?id=3282", "1305 ne ravenna blvd": "https://www.leeandassociatespm.com/property?id=4423", "5515 15 ave ne": "https://www.jetcityrent.com/properties"})
NAME.update({"6700 roosevelt way ne": "Rowan Apartments", "4754 22 ave ne": "Tanya Lynn Apartments"})
SITE.update({"844 ne 69 st": "https://www.robgasca.com/handle-apartments", "838 ne 69 st": "https://www.robgasca.com/pladhus-apartments", "4737 brooklyn ave ne": "https://www.robgasca.com/fredericks-apartments"})
for _k in ("5011 ravenna ave ne", "5000 12 ave ne", "4751 21 ave ne", "4746 20 ave ne", "4741 18 ave ne"): HOLD.pop(_k, None)   # 12-16: manager's public vacancy list found (vellumlivingllc)
SITE.update({k: "https://www.udistrict.apartments/" for k in ("4262 8 ave ne", "4144 11 ave ne", "4235 12 ave ne", "4231 12 ave ne", "4220 8 ave ne", "4240 8 ave ne", "4244 8 ave ne", "4338 8 ave ne")})   # the group's own site per its manager Fulcrum; answers scripts with a check, so held
# spellings students use that fit one building only (reddit_aliases_review.json read 12-16)
ALIAS_ADD = {"4710 university way ne": ["Wilsonian", "The Wilsonian"], "4730 university way ne": ["Lothlorien", "Lothlorian"], "5000 25 ave ne": ["Nordheim"], "4322 7 ave ne": ["CampusView", "Campusview Apartments"], "5000 university way ne": ["U Hub"], "800 ne 42 st": ["Campus Heights"]}
# Reddit credit by whole name only: UW's own Cedar Apartments, the aPodments brand, and names two buildings share give nobody credit
THREADS = {'Cedar Apartments': None, 'University Heights Apartments (2211 NE 50th ST)': None, 'University Heights Apartments (5200 University Way NE)': None, 'University District Heights': 1, 'Campus Heights Apartments': 2, 'U Place Urban Apartments By Sweetome': None, 'UPlace Apartments': None}
SITE.update({"4721 19 ave ne": "https://www.the4721.com/", "4127 12 ave ne": "https://sites.google.com/view/lockeapartments/home", "5255 15 ave ne": "https://sites.google.com/view/twinmapleapartments/home", "4230 8 ave ne": "https://www.casalproperties.com/pine-tree.php", "5600 university way ne": "https://www.casalproperties.com/white-house.php"})
SITE.update({"5808 15 ave ne": "http://www.roofield.com/heatherfield"})
SITE.update({"2257 ne 53 st": "https://www.maingatemgmt.com/properties/benton-court"})
TYPE["2901 ne blakeley st"] = "condo"
ALIAS_ADD.setdefault("5011 ravenna ave ne", []).append("Ravenna Gardens")

# 12-16 missed-rent scan: 4542 18th = Upstairs Downstairs, 4704 22nd = Penrith, 5219 University Way = UW Pacific (see build_roster.py)
ALIAS_ADD.setdefault("4714 22 ave ne", []).append("Mark Twain Apartments")   # county parcel name
SITE["4123 12 ave ne"] = None   # identityseattle.com prints 2017-18 prices and the address 4106 12th Ave NE (now NORA)
HOLD["4123 12 ave ne"] = "question for Elijah: the old Identity site (2017-18 prices) is for 4106 12th Ave NE, now NORA; this is probably NORA's second building, not confirmed on NORA's own site"
HOLD["4609 union bay pl ne"] = "own site prints monthly rents only as of 11/01/2025 (over a year old) and the building also rents by the night; confirm before use"
HOLD["4536 16 ave ne"] = "own pricing page prints a $1,000 studio with no date (footer 2025); question for Elijah (QUESTIONS.md Q7)"
HOLD["4729 21 ave ne"] = "Tripalink's page says this property is no longer available for rent; the prices on it are other buildings"

# 12-16 search turn: one building under two numbers, names and own pages found by search and read on the named page
MERGE["5523 university way ne"] = ["5525 university way ne"]   # theubuilding.com gives 5525 University Way NE as its address
MERGE["1115 ne 43 st"] = ["1119 ne 43 st"]   # manager's page: "Roberta Carol, 1119 & 1115 NE 43rd", one property
for _k, _a in (("1115 ne 43 st", ["Roberta Apartments", "Roberta and Carol Apartments"]), ("1113 ne 42 st", ["42nd Street Apartment"]), ("5241 15 ave ne", ["5241 Apartments"]), ("4046 8 ave ne", ["U Studios"])): ALIAS_ADD.setdefault(_k, []).extend(_a)
SITE.update({"1115 ne 43 st": "https://www.peaklivingps.com/roberta-carol", "1113 ne 42 st": "https://www.42streetapartment.com/", "5241 15 ave ne": "https://www.northwestapartments.com/5241"})
for _k in ("4115 brooklyn ave ne", "4315 7 ave ne", "4105 brooklyn ave ne", "7101 roosevelt way ne", "5241 15 ave ne"): HOLD.pop(_k, None)   # manager's public vacancy list found
HOLD["5107 24 ave ne"] = "may no longer exist: sold for redevelopment in 2021 and a 2025 trade paper headline says demolition cleared the site (QUESTIONS.md)"
ALIAS_ADD.setdefault("4558 7 ave ne", []).append("LOHAS Apartments")   # manager Guide's ads call it this; its two open units are MFTE (income-restricted), left out
SITE["4134 11 ave ne"] = "https://silver-apartments.com/"   # building's own site (Arboreal); its listings page shows no open unit 12-16
# 12-16: Husky Townhomes is registered at 700 NE 42nd; the manager's ads say 702 NE 42nd. It had dropped out because 702 has no address point
# 12-16, Elijah: condos that students rent are wanted when a manager's own page prices them
NAME["4343 roosevelt way ne"] = "La Terrazza"; TYPE["4343 roosevelt way ne"] = "condo"
TYPE.update({"700 ne 42 st": "townhome", "4549 20 ave ne": "townhome"})
SITE.update({"4029 7 ave ne": "https://www.arboreal.management/properties/portage-bay-flats", "4040 7 ave ne": "https://www.udistrictstudenthousing.com/floor-plan-pages/lakeview---floor-plans"})   # moved pages found through the sites' menus 12-16
# 12-16: every ad of these three says the building is income-restricted (50-60% of area median income). Default rule: not open to ordinary students
for _k in ("838 ne 66 st", "1222 ne 65 st", "6921 roosevelt way ne"): HOLD[_k] = "income-restricted building: the manager's ads require a household income at or below 50 to 60% of the area median (QUESTIONS.md Q2)"
