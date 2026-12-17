"""Hand list of small/mid buildings that Google, Overture and the directory miss or name badly -> cand_manual.json.
Every row comes from a page the building's own manager publishes (site page or public AppFolio portal). Coordinates: county parcel
(state layer), else directory pin, else NAD address point."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parents[1] / "aggregator"))
from group_addr import key, loose
from common import campus
import geo
cfg = campus("purdue")
MZ = "https://www.muinzerclosetocampus.com/properties/"; GR = "https://granitestudentliving.com/listings/"
EV = "https://www.evergreencampusrentals.com/"; WE = "https://www.weidaapartments.com/"; BK = "https://www.bk-management.com/vacancies"
AC = "https://accuratepm.appfolio.com/listings"; SO = "https://sorola.appfolio.com/listings"; CV = "https://www.cv-apt.com/"
WL, LF = "West Lafayette", "Lafayette"
ROWS = [l.split("|") for l in f"""
The Pointe|336 N Salisbury St|WL|{MZ}the-pointe/|Muinzer
The Pointe 2|340 N Salisbury St|WL|{MZ}the-pointe-2/|Muinzer
The U (Chauncey Pointe)|249 S Chauncey Ave|WL|{MZ}the-u/|Muinzer
The Wilbury|281 S Salisbury St|WL|{MZ}the-wilbury/|Muinzer
Windridge|345 S Chauncey Ave|WL|{MZ}windridge/|Muinzer
Woodbury|204 S Salisbury St|WL|{MZ}woodbury/|Muinzer
350 S Grant|350 S Grant St|WL|{MZ}350-s-grant/|Muinzer
Chaunbury I|332 S Chauncey Ave|WL|{MZ}chaunbury-i/|Muinzer
Chaunbury II|336 S Chauncey Ave|WL|{MZ}chaunbury-ii/|Muinzer
Chauncey Flats|240 S Chauncey Ave|WL|{MZ}chauncey-flats-1/|Muinzer
Conner Crossing|220 S Salisbury St|WL|{MZ}conner-crossing/|Muinzer
Fowler Pointe|111 W Fowler Ave|WL|{MZ}fowler-pointe/|Muinzer
Harrison Crossing|209 Harrison St|WL|{MZ}harrison-crossing/|Muinzer
Harrison Ridge|217 Harrison St|WL|{MZ}harrison-ridge/|Muinzer
Kylee Kove|326 S Chauncey Ave|WL|{MZ}kylee-kove/|Muinzer
Pierce Pines|223 Pierce St|WL|{MZ}pierce-pines/|Muinzer
Riverwalk|225 S River Rd|WL|{MZ}riverwalk/|Muinzer
Sunrise I|221 S Salisbury St|WL|{MZ}sunrise-1/|Muinzer
Sunrise II|227 S Salisbury St|WL|{MZ}sunrise-2/|Muinzer
Sunrise III|231 S Salisbury St|WL|{MZ}sunrise-3/|Muinzer
Sunrise IV|235 S Salisbury St|WL|{MZ}sunrise-4/|Muinzer
Sunrise V|239 S Salisbury St|WL|{MZ}sunrise-5/|Muinzer
Sunrise VI|249 S Salisbury St|WL|{MZ}sunrise-6/|Muinzer
The Collins|515 N Grant St|WL|{MZ}the-collins/|Muinzer
The Gayle|354 S Grant St|WL|{MZ}the-gayle/|Muinzer
The Glenn|340 S Grant St|WL|{MZ}the-glenn/|Muinzer
The Granger|401 S Chauncey Ave|WL|{MZ}the-granger/|Muinzer
The Icon|402 Northwestern Ave|WL|{MZ}the-icon/|Muinzer
The James|253 W Wood St|WL|{MZ}the-james/|Muinzer
The Landon|419 Harrison St|WL|{MZ}the-landon/|Muinzer
The Mason|443 Harrison St|WL|{MZ}the-mason/|Muinzer
The Muinzer Building|300 W State St|WL|{MZ}the-muinzer-building/|Muinzer
248 S Chauncey|248 S Chauncey Ave|WL|{MZ}the-office/|Muinzer
Aberdeen|250 S Salisbury St|WL|{GR}aberdeen-unit-2/|Granite Student Living
Apple Apartments|1160 Anthrop Dr|WL|{GR}apple-1160/|Granite Student Living
The Pines|1117 Anthrop Dr|WL|https://thepineswestlafayette.com/|Granite Student Living
Ardent Woods|112 E Wood St|WL|{GR}ardent-woods-layout-4b/|Granite Student Living
Barcelona|315 N 5th St|LF|{GR}barcelona-unit-7/|Granite Student Living
Centennial Vista|516 N 6th St|LF|{GR}centennial-vista-unit-1/|Granite Student Living
Chauncey Ridge|260 S Chauncey Ave|WL|{GR}chauncey-ridge-layout-3a-standard/|Granite Student Living
Cincinnati Place|514 N 7th St|LF|{GR}cincinnati-place-unit-10/|Granite Student Living
Crossing at Chauncey Hill|202 S Chauncey Ave|WL|{GR}crossing-at-chauncey-hill-1-bed/|Granite Student Living
Edelweiss|3631 N 250 W|WL|{GR}edelweiss/|Granite Student Living
Embassy Square|905 N 7th St|LF|{GR}embassy-square-layout-1a/|Granite Student Living
Falley|620 South St|LF|{GR}falley-620-2/|Granite Student Living
Grant Flats|435 N Grant St|WL|{GR}grant-flats-unit-1/|Granite Student Living
Harrison Commons|433 Harrison St|WL|{GR}harrison-commons-2-bed/|Granite Student Living
Harrison Corner|401 Harrison St|WL|{GR}harrison-corner-unit-1-4-7-2/|Granite Student Living
Haywood Lofts|300 N 5th St|LF|{GR}haywood-lofts-a1/|Granite Student Living
Lauffer|711 South St|LF|{GR}lauffer-unit-10/|Granite Student Living
Lhotse|120 Wiggins St|WL|{GR}lhotse-unit-1-5/|Granite Student Living
Luna Flats|615 Main St|LF|https://thelunaflats.com/|Granite Student Living
Melrose Place|455 N Grant St|WL|{GR}melrose-place-unit-1/|Granite Student Living
North by Northwest|225 Northwestern Ave|WL|{GR}north-by-northwest-1-bed/|Granite Student Living
Odyssey Apartments|2561 Neil Armstrong Dr|WL|https://odysseyapts.com/|Granite Student Living
Pearl Circle|321 Pearl St|WL|{GR}pearl-circle-1-bed-1-bath/|Granite Student Living
Pickwick Place|231 Pierce St|WL|{GR}pickwick-place-239-9/|Granite Student Living
Reifer|18 S 4th St|LF|{GR}reifer-unit-4/|Granite Student Living
Salisbury Place|120 S Salisbury St|WL|{GR}salisbury-place-1-bed/|Granite Student Living
Scholar Place|2251 Sagamore Pkwy W|WL|https://scholarplaceapartments.com/|Granite Student Living
Schultz Lofts|216 N 4th St|LF|{GR}schultz-lofts-unit-310/|Granite Student Living
Slate|905 Princess Dr|WL|{GR}slate-deluxe/|Granite Student Living
State Street Towers|111 S River Rd|WL|{GR}state-street-towers-layout-2a-individual-lease/|Granite Student Living
Stratford I|122 North St|WL|{GR}stratford-i-unit-1-2/|Granite Student Living
Sycamore Place|2475 Sycamore Ln|WL|{GR}sycamore-place-unit-3/|Granite Student Living
The Josie|427 N Salisbury St|WL|{GR}the-josie-unit-1/|Granite Student Living
The Row|425 N 5th St|LF|{GR}the-row-419-1/|Granite Student Living
The Varsity|101 Andrew Pl|WL|{GR}the-varsity-100/|Granite Student Living
Towne Centre|208 South St|WL|{GR}towne-centre-101-2/|Granite Student Living
Twin View|317 Vine St|WL|{GR}twin-view-unit-11/|Granite Student Living
University View|230 S Chauncey Ave|WL|{GR}university-view-unit-1-6/|Granite Student Living
Uptown West|705 N 5th St|LF|{GR}uptown-west-1-bed/|Granite Student Living
Wall Street|704 N 6th St|LF|{GR}wall-street-unit-2/|Granite Student Living
Zia's Place|108 N Salisbury St|WL|{GR}zias-place-unit-3/|Granite Student Living
Revive 318|318 N Russell St|WL|{EV}revive|Evergreen Campus Rentals
Escher|418 Harrison St|WL|{EV}escher|Evergreen Campus Rentals
Monterey|214 Pierce St|WL|{EV}monterey|Evergreen Campus Rentals
Cypress Apartments|117 E Columbia St|WL|{EV}cypress|Evergreen Campus Rentals
University Terrace|105 E State St|WL|{EV}universityterrace|Evergreen Campus Rentals
NOVA|200 S 4th St|LF|{EV}nova|Evergreen Campus Rentals
Linwood|135 S River Rd|WL|{EV}linwood|Evergreen Campus Rentals
Village Center|201 Northwestern Ave|WL|{EV}villagecenter|Evergreen Campus Rentals
Columbia Pointe|105 E Columbia St|WL|{EV}other-properties|Evergreen Campus Rentals
Ashley Manor|218 S Grant St|WL|{EV}other-properties|Evergreen Campus Rentals
Waterford Place|400 S Grant St|WL|{EV}other-properties|Evergreen Campus Rentals
Verde View|266 S Salisbury St|WL|{EV}other-properties|Evergreen Campus Rentals
Evergreen Apartments|422 S Grant St|WL|{EV}other-properties|Evergreen Campus Rentals
Morningside Apartments|428 S Chauncey Ave|WL|{EV}other-properties|Evergreen Campus Rentals
209 North Street|209 North St|WL|{EV}other-properties|Evergreen Campus Rentals
122 Pierce|122 Pierce St|WL|{EV}other-properties|Evergreen Campus Rentals
128 Pierce|128 Pierce St|WL|{EV}other-properties|Evergreen Campus Rentals
217 Sheetz|217 Sheetz St|WL|{EV}other-properties|Evergreen Campus Rentals
224 Sheetz|224 Sheetz St|WL|{EV}other-properties|Evergreen Campus Rentals
231 Sheetz|231 Sheetz St|WL|{EV}other-properties|Evergreen Campus Rentals
241-253 Sheetz|241 Sheetz St|WL|{EV}other-properties|Evergreen Campus Rentals
427 N Chauncey|427 N Chauncey Ave|WL|{EV}other-properties|Evergreen Campus Rentals
2400 Yeager|2400 Yeager Rd|WL|{EV}other-properties|Evergreen Campus Rentals
Ivory Peak|912 N 7th St|LF|{EV}other-properties|Evergreen Campus Rentals
Tippecanoe Apartments|715 Tippecanoe St|LF|{EV}other-properties|Evergreen Campus Rentals
715 N 4th|715 N 4th St|LF|{EV}other-properties|Evergreen Campus Rentals
1302 Columbia|1302 Columbia St|LF|{EV}other-properties|Evergreen Campus Rentals
1001 Fannon|1001 Fannon Dr|WL|{EV}other-properties|Evergreen Campus Rentals
Weida on Waldron|221 Waldron St|WL|{WE}221-waldron|Weida Apartments
Hi Vine Apartments|302 Vine St|WL|{WE}hi-vine-apartments|Weida Apartments
111 Wiggins|111 Wiggins St|WL|{WE}111-wiggins-street-photos|Weida Apartments
211 Wiggins|211 Wiggins St|WL|{WE}211-wiggins-street-photos|Weida Apartments
232 Pierce|232 Pierce St|WL|{WE}232-pierce-street-photos|Weida Apartments
271 S River Road|271 S River Rd|WL|{WE}271-s-river-road-photos|Weida Apartments
318 W Lutz|318 W Lutz Ave|WL|{WE}318-w-lutz-street-photos|Weida Apartments
329 W Lutz|329 W Lutz Ave|WL|{WE}329-w-lutz-street-photos|Weida Apartments
331 Northwestern|331 Northwestern Ave|WL|{WE}331-northwestern-ave-photos|Weida Apartments
350 S Chauncey|350 S Chauncey Ave|WL|{WE}350-s-chauncey-ave-photos|Weida Apartments
351 S Chauncey|351 S Chauncey Ave|WL|{WE}351-s-chauncey-st-photos|Weida Apartments
411 Harrison|411 Harrison St|WL|{WE}411-harrison-street-photos|Weida Apartments
442-454 N Grant|442 N Grant St|WL|{WE}442-444-454-n-grant-street-photos|Weida Apartments
500 N River Road|500 N River Rd|WL|{WE}500-n-river-rd-photos|Weida Apartments
518 N River Road|518 N River Rd|WL|{WE}518-n-river-rd-photos|Weida Apartments
West View Apartments|1533 W 350 N|WL|{WE}west-view-by-weida-apartments-photos|Weida Apartments
Winfield Farms|402 Brunswick Dr|LF|https://winfieldfarmsapts.com/|Weida Apartments
4UP|353 Vine St|WL|https://4up.bkmgmt.com/|BK Management
Southfork Apartments|314 S Chauncey Ave|WL|{BK}|BK Management
Nichols Apartments|420 S Chauncey Ave|WL|{BK}|BK Management
Park Place on Chauncey|440 S Chauncey Ave|WL|https://parkplacepurdue.com/|BK Management
221 W Wood|221 W Wood St|WL|{BK}|BK Management
227 W Wood|227 W Wood St|WL|{BK}|BK Management
224 S Salisbury|224 S Salisbury St|WL|{BK}|BK Management
The Vintage|230 S Grant St|WL|{BK}|BK Management
226 S Grant|226 S Grant St|WL|{BK}|BK Management
220 South Street|220 South St|WL|{BK}|BK Management
411 N Salisbury|411 N Salisbury St|WL|{BK}|BK Management
418 S Grant|418 S Grant St|WL|{BK}|BK Management
165 Littleton|165 Littleton St|WL|{BK}|BK Management
230 Harrison|230 Harrison St|WL|{BK}|BK Management
Stratford II|305 N Salisbury St|WL|{BK}|BK Management
River Cross Apartments|915 N 6th St|LF|https://rivercrosslafayette.com/|BK Management
128 Andrew Place|128 Andrew Pl|WL|{AC}|Accurate Property Management
110 E Columbia|110 E Columbia St|WL|{AC}|Accurate Property Management
99 E Wood|99 E Wood St|WL|{AC}|Accurate Property Management
152 E Stadium|152 E Stadium Ave|WL|{AC}|Accurate Property Management
1190 Windsor|1190 Windsor Dr|WL|{AC}|Accurate Property Management
2330 Northwestern|2330 Northwestern Ave|WL|{AC}|Accurate Property Management
Yeager Road Apartments|2339 Yeager Rd|WL|{AC}|Accurate Property Management
425 Romig|425 Romig St|LF|{AC}|Accurate Property Management
Brown Street Apartments|805 Brown St|LF|{AC}|Accurate Property Management
234 Marsteller|234 Marsteller St|WL|{SO}|Sorola Properties
248 Marsteller|248 Marsteller St|WL|{SO}|Sorola Properties
140 S Salisbury|140 S Salisbury St|WL|{SO}|Sorola Properties
238 S Grant|238 S Grant St|WL|{SO}|Sorola Properties
302-310 N Chauncey|302 N Chauncey Ave|WL|{SO}|Sorola Properties
Monon Place|510 Salem St|LF|{SO}|Sorola Properties
High Point|809 N 6th St|LF|{SO}|Sorola Properties
3951-3959 Amelia|3951 Amelia Ave|LF|{SO}|Sorola Properties
2911-2915 Horizon|2911 Horizon Dr|WL|{SO}|Sorola Properties
Crestview North|270 Littleton St|WL|{CV}crestview-north|Crestview Apartments
Crestview I|439 S River Rd|WL|{CV}crestview-i|Crestview Apartments
Crestview II|242 S Salisbury St|WL|{CV}crestview-ii|Crestview Apartments
Crestview II+|261 S River Rd|WL|{CV}crestview-ii-plus|Crestview Apartments
Crestview III|427 S River Rd|WL|{CV}crestview-iii|Crestview Apartments
State Street Commons|120 Andrew Pl|WL|https://fratelloproperties.org/floor-plans|Fratello Properties
Andrew Place Commons|132 Andrew Pl|WL|https://fratelloproperties.org/floor-plans|Fratello Properties
Leslie Manor|422 Vine St|WL|{BK}|BK Management
Blackbird Farms|2411 Kestral Blvd|WL|https://www.whlong-blackbirdfarms.com/|W.H. Long Rentals
McCormick Manor|2545 Kestral Blvd|WL|https://www.whlong-mccormickmanor.com/|W.H. Long Rentals
Southridge Commons|2319 Old Romney Rd|LF|https://www.liveatsouthridgecommons.com/|
Shai Lynn|112 Lorene Pl|WL|https://titanpropertymanagement.co/properties/shai-lynn/|Titan Management Group
Boniface|817 Ferry St|LF|{GR}boniface-817-3/|Granite Student Living
1106 Brown|1106 Brown St|LF|https://mgmtadvantage.appfolio.com/listings|Management Advantage
835 Main|835 Main St|LF|https://bwparks.com/property/|B.W. Parks Property Management
609 Dodge|609 Dodge St|WL|https://mgmtadvantage.appfolio.com/listings|Management Advantage
Lahr Apartments|117 N 5th St|LF|https://www.coreredevelopment.com/lahr-apartments|CORE Redevelopment
2-18 N 9th|2 N 9th St|LF|https://smartdigs.com/availability/|SmartDigs
104 S 3rd|104 S 3rd St|LF|https://smartdigs.com/availability/|SmartDigs
110-126 S 3rd|110 S 3rd St|LF|https://smartdigs.com/availability/|SmartDigs
103 N 6th|103 N 6th St|LF|https://smartdigs.com/availability/|SmartDigs
400 Saw Mill Road|400 Saw Mill Rd|LF|https://smartdigs.com/availability/|SmartDigs
308 North Street|308 North St|WL|https://www.308northstreet.com/|
Trinity Flatts|404 N 6th St|LF||
Hemingway|422 Harrison St|WL|{GR}hemingway/|Granite Student Living
Park Place (230 Marstellar)|230 Marstellar St|WL|{GR}park-place/|Granite Student Living
Portledge Commons|505 Portledge Commons Dr|LF|https://portledgeapartmentliving.com/|J+G Companies
Shenandoah Properties|3601 Driftwood Dr N|LF|https://www.shenandoahprop.com/|Crest Management
The Ravine|100 Timber Trail Dr|LF|https://theravine.igcre.com/|IGC Residential
Peninsula Pointe|3210 Peninsula Pointe Cir W|LF|{GR}the-cove/|Granite Student Living
Wyndham Trace|3431 Wyndham Way|WL|{GR}wyndham-trace-2/|Granite Student Living
Bethel Townhomes|3552 Bethel Dr|WL|{GR}bethel-townhomes/|Granite Student Living
Boiler Junction Townhomes|2929 Horizon Dr|WL|{GR}boiler-junction-townhomes/|Granite Student Living
""".replace("|WL|", f"|{WL}|").replace("|LF|", f"|{LF}|").strip().split("\n")]
# the parcel / NAD join has no row or the wrong one for these (checked 2026-12-15)
COORD = {"104 S 3rd": (40.41618, -86.89441, "nad_address", []),                     # NAD point of 106 S 3rd, same building block
         "308 North Street": (40.42606729, -86.90948275, "county_parcel", ["699"]),   # a second "308 North" is in another town
         "Shenandoah Properties": (40.42206, -86.84574, "county_parcel", ["403"]),    # parcel DRIFTWOOD DR
         "Peninsula Pointe": (40.3709709, -86.9173464, "google_pin", []), "Trinity Flatts": (40.42113, -86.89137, "county_parcel", ["685"])}
if __name__ == "__main__":
    T = json.load(open(D / "cache/addr_table.json")); P = {}
    for p in json.load(open(D / "cache/parcels.json")):
        k = key(p["dlgf_prop_address"])
        if k and p["latitude"]: P.setdefault(loose(k), []).append(p)
    out, miss = [], []
    for n, a, c, u, m in ROWS:
        k = loose(key(a)); how = None; lat = lng = None; cls = []
        ps = [p for p in P.get(k, []) if (p["dlgf_prop_address_city"] or "").upper().startswith("WEST") == (c == WL)] or P.get(k, [])
        s = re.search(r" ([NSEW]) ", " " + a + " ")
        if s and ps: ps = [p for p in ps if re.search(rf"^\S+ {s.group(1)} ", p["dlgf_prop_address"] or "")] or ps
        o = [x for x in (T.get(k) or {}).get("ocp", []) if x[2]]
        if ps: lat, lng, how = sum(p["latitude"] for p in ps) / len(ps), sum(p["longitude"] for p in ps) / len(ps), "county_parcel"; cls = sorted({p["dlgf_prop_class_code"] or "" for p in ps})
        elif o: lat, lng, how = o[0][2], o[0][3], "directory_pin"
        else:
            g = geo.geocode(cfg, a)
            if g: lat, lng, how = g[0], g[1], "nad_address"
        if n in COORD: lat, lng, how, cls = COORD[n]
        if lat is None: miss.append((n, a))
        out.append({"name": n, "address": f"{a}, {c}, IN 47906" if c == WL else f"{a}, {c}, IN", "lat": lat, "lng": lng, "type": "apartment", "url": u,
                    "manager": m, "sources": ["manual:" + m], "coord_from": how, "dlgf": cls})
    (D / "cand_manual.json").write_text(json.dumps(out, indent=1)); print(len(out), "missing coords:", miss)
    for r in out:
        if not set(r["dlgf"]) & {"401", "402", "403"}: print("class?", r["name"], r["address"], r["dlgf"], r["coord_from"])
