"""Master list by hand, 2026-12-15: every rental building a State College manager publishes on its own site, plus the purpose-built complexes
with their own site, joined to the county parcels (cache/gis_parcels.json) for units, owner type and position -> cand_manual.json, master.json.
Row: name|address|manager|url|aliases ;|other street addresses of the same building ;   Units = county address points of the listed addresses
(whole parcel when the row says *). A row that matches no parcel address is printed and must be fixed, never guessed."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent
AR="https://www.arpm.com/property/"; AS="https://www.apartmentstore.com/locations/state-college/"; NV="https://www.apartmentsstatecollege.com/"; GN="https://www.gnrealty.com/"
PM="https://www.rentpmistatecollege.com/property/"; CO="https://www.continentalrealestate.net/"; CY="https://www.livethecanyon.com/"; ET="https://www.ethosresidential.com/"; CW="https://collegewestllc.com/"
WV="https://www.rentwestsidevillage.com/apartments"; PS="https://www.psuhouses.com/housing"; FP="https://www.fairmountpm.com/availability"; BW="https://www.brickworkproperties.com/"; PR="https://primemanagementllcstatecollege.com/"; SC="https://statecollegecollective.com/"
ROWS=[l for l in f"""
Campus View|106 E College Ave|ARPM|{AR}campus-view/||*
Fromm Building|118 E College Ave|ARPM|{AR}fromm-building/|112-118 E College Ave|112 E COLLEGE AVE;114 E COLLEGE AVE;116 E COLLEGE AVE
Garden Apartments|112 S Allen St|ARPM|{AR}garden-apartments/||
Rapid Transit Apartments|111 S Allen St|ARPM|{AR}rapid-transit-apts/|Rapid Transit|
124 W College Ave|124 W College Ave|ARPM|{AR}124-w-college-ave/||
200 West|200 W College Ave|ARPM|{AR}200-west/||206 W COLLEGE AVE
222 E College Ave|222 E College Ave|ARPM|{AR}222-e-college-ave/||
230 E College Ave|230 E College Ave|ARPM|{AR}230-e-college-ave/||
Dale Apartments|113 S Fraser St|ARPM|{AR}dale-apartments/|The Dale|111 S FRASER ST
College Centre I|232 W College Ave|ARPM|{AR}college-centre-i/||*226 W COLLEGE AVE
Pugh Centre|150 E Beaver Ave|ARPM|https://www.pughcentrestatecollege.com/|Pugh Centre Apartments|
The Edge|254 E Beaver Ave|ARPM|https://www.edgestatecollege.com/|The Edge Apartments|
Penn Tower|255 E Beaver Ave|ARPM|{AR}penn-tower/||
Beaver Plaza|222 W Beaver Ave|ARPM|{AR}beaver-plaza/||
Nor-Lea Apartments|315 W Beaver Ave|ARPM|{AR}norlea-apartments/|Norlea Apartments;Nor-Lea|
Ivy Place|236 S Fraser St|ARPM|{AR}ivy-place/||
Hiland Court|250 S Fraser St|ARPM|{AR}hiland-court/|Highland Court|*
Jeramar Plaza|226 S Allen St|ARPM|https://www.jeramarplaza.com/|Jeramar|
Regency Square|200 Highland Ave|ARPM|{AR}regency-square/||
The Legend|246 Highland Ave|ARPM|{AR}legend/|Legend;246 Locust Ln|
Midtown Square|300 S Allen St|ARPM|{AR}midtown-square/||*
O'Brien Place|300 S Pugh St|ARPM|{AR}obrien-place/|Obrien Place|
Campus Tower|419 E Beaver Ave|ARPM|https://www.campustowersc.com/|Campus Towers|*422 E CALDER WAY
The Ambassador|421 E Beaver Ave|ARPM|{AR}ambassador/|Ambassador Building;Ambassador|
Centre Court|141 S Garner St|ARPM|https://www.centrecourtsc.com/|Centre Court Apartments|
Armenara Plaza|131 Sowers St|ARPM|{AR}armenara-plaza/|Armenara|
University Towers|458 E College Ave|ARPM|{AR}university-towers/||
Hetzel Plaza|500 E College Ave|ARPM|{AR}hetzel-plaza/||
512 E College Ave|512 E College Ave|ARPM|{AR}512-e-college-ave/||
Barcroft|522 E College Ave|ARPM|{AR}barcroft/|Barcroft Building;Barcroft Condominiums|
University Gateway|616 E College Ave|ARPM|{AR}university-gateway/||
Beaver Terrace|456 E Beaver Ave|ARPM|{AR}beaver-terrace/||
Bryce Jordan Tower|463 E Beaver Ave|ARPM|{AR}bryce-jordan-tower/||
The Phoenix|501 E Beaver Ave|ARPM|{AR}phoenix/|Phoenix|
Beaver Twin Apartments|611 E Beaver Ave|ARPM|{AR}beaver-twin-apartments/||135 HIGH ST
The Collegian|217 S Atherton St|ARPM|{AR}collegian/|Collegian|
Cooper's Hawk|140 N Barnard St|ARPM|{AR}coopers-hawk/||
Orlando Apartments|221 S Barnard St|ARPM|{AR}orlando/|Orlando|
Atherton House|415 S Atherton St|ARPM|{AR}atherton-house/||
321-333 S Atherton|321 S Atherton St|ARPM|{AR}321-s-atherton-st/|327 S Atherton St;333 S Atherton St;321 W Nittany Ave|*
Locust Lane Apartments|301 Locust Ln|ARPM|{AR}locust-lane-apartments/||*
507 Locust Lane|507 Locust Ln|ARPM|{AR}507-locust-lane/||
Fairmount Hills|215 W Fairmount Ave|ARPM|{AR}fairmount-hills/|Fairmont Hills|
REVIVE on Prospect|219 E Prospect Ave|ARPM|{AR}219-e-prospect-ave/|REVIVE on Prospect Apartments;Revive|
Nittany View Apartments|804 S Allen St|ARPM|{AR}nittany-view/|Nittany View|810 S ALLEN ST
Holly House|825 S Allen St|ARPM|{AR}holly-house/|Holly House Apartments;Holly House 2|818 OLD BOALSBURG RD
Crestmont Apartments|901 S Allen St|ARPM|{AR}crestmont-apartments/|Crestmont|904 OLD BOALSBURG RD
Cliffside Apartments|723 S Atherton St|ARPM|{AR}cliffside-apartments/|Cliffside|
PepperMill|710 S Atherton St|PepperMill Condominiums Association|https://www.peppermill.rent/|Peppermill Apartments;PepperMill Condominiums|
1126-1134 S Pugh St|1134 S Pugh St|ARPM|{AR}1134-s-pugh-street/|1134 South Pugh Street|
216-220 Easterly Pkwy|216 Easterly Pkwy|ARPM|{AR}216-220-easterly-pkwy/||*
931-953 W Aaron Dr|941 W Aaron Dr|ARPM|{AR}931-953-w-aaron-dr/|W Aaron Drive Townhomes|*
Amitie One|801 Stratford Dr|ARPM|{AR}amitie-one-condominiums/|Amitie One Condominiums;Amity One|803 STRATFORD DR;805 STRATFORD DR;810 STRATFORD DR;812 STRATFORD DR
Amitie 2|800 Stratford Dr|ARPM|{AR}amitie-2-condominiums/|Amitie 2 Condominiums;Amity Two|802 STRATFORD DR;804 STRATFORD DR;806 STRATFORD DR;808 STRATFORD DR
Homerella|112 S Pugh St|The Apartment Store|{AS}homerella/|Homerella Apartments|
Foster Apartments|140 E College Ave|The Apartment Store|{AS}foster/|Foster Building|
Graham Building Apartments|126 S Allen St|The Apartment Store|{AS}graham-building/|Graham Building|
Greenwich Court|418 E College Ave|The Apartment Store|{AS}greenwich-court/|Greenwich Court Apartments|*420 E COLLEGE AVE
The Palmerton|316 W Beaver Ave|The Apartment Store|{AS}the-palmerton/|Palmerton Apartments|
Carlton Apartments|325 S Garner St|The Apartment Store|{AS}carlton-apartments/|The Carlton|
Nicholas Tower|301 S Pugh St|The Apartment Store|{AS}nicholas-tower/|Nicholas Tower Apartments;Nicolas Tower Apartments|
College Avenue Apartments|536 W College Ave|The Apartment Store|{AS}college-avenue-apartments/||
Penn State Apartments|525 W Foster Ave|The Apartment Store|{AS}penn-state-apartments/||529 W FOSTER AVE;245 S GILL ST
Collegiate Arms|218 S Sparks St|The Apartment Store|{AS}collegiate-arms/||
811 W College Ave|811 W College Ave|The Apartment Store|{AS}811-west-college-ave/|811 West College;813 W College Ave|813 W COLLEGE AVE
Lexington House|518 University Dr|The Apartment Store|{AS}lexington-house/|Lexington House Apartments|
Sutton Court|650 E Prospect Ave|The Apartment Store|{AS}sutton-court/|Sutton Court Apartments;668 University Dr|*664 E PROSPECT AVE
University Terrace|825 Bellaire Ave|The Apartment Store|{AS}university-terrace/|University Terrace Apartments|*924 BELLAIRE AVE
The Bellaire|711 Bellaire Ave|The Apartment Store|{AS}the-bellaire/|Bellaire Apartments|
Old Boalsburg Road Apartments|901 Old Boalsburg Rd|The Apartment Store|{AS}old-boalsburg-road/||*947 OLD BOALSBURG RD
Hamilton House|128 E Hamilton Ave|The Apartment Store|{AS}hamilton-house/||124 E HAMILTON AVE;126 E HAMILTON AVE
Nittany Garden Apartments|445 Waupelani Dr|The Apartment Store|{AS}nittany-garden/|Nittany Gardens;Nittany Garden|
Sundown Apartments|720 Stratford Dr|The Apartment Store|{AS}sundown-apartments/|Sundown|
Aurum|132 S Allen St|Nevins Real Estate Management|{NV}aurum-building-apartments|Aurum Apartments|
Highland Tower|226 Highland Ave|Nevins Real Estate Management|{NV}highland-towers-apartments|Highland Tower Apartments|
Executive House|411 Waupelani Dr|Nevins Real Estate Management|{NV}executive-house|Executive House Apartments;Executive Apartments|
Waupelani Lofts|219 Waupelani Dr|Nevins Real Estate Management|{NV}waupelani-lofts||221 WAUPELANI DR;223 WAUPELANI DR;225 WAUPELANI DR
Cedar Lofts|121 W Fairmount Ave|Nevins Real Estate Management|{NV}cedar-lofts|Cedar Lofts Apartments|
Cedar Lofts East|127 Keller St|Nevins Real Estate Management|{NV}cedar-lofts-east|Cedar Lofts East Apartments|711 E BEAVER AVE
East Foster Townhomes|228 E Foster Ave|Nevins Real Estate Management|{NV}east-foster-townhomes|East Foster Apartments;220 E Foster Ave|220 E FOSTER AVE;230 E FOSTER AVE;232 E FOSTER AVE
Fairview Apartments|225 S Buckhout St|Nevins Real Estate Management|{NV}fairview||235 S BUCKHOUT ST
Park Lane Apartments|219 S Sparks St|Nevins Real Estate Management|{NV}park-lane|Park Lane|229 S SPARKS ST
West Beaver Complex|512 W Beaver Ave|Nevins Real Estate Management|{NV}west-beaver-townhomes|West Beaver Townhouses|514 W BEAVER AVE;516 W BEAVER AVE
The Lofts|728 Bellaire Ave|Nevins Real Estate Management|{NV}the-lofts-apartments|The Lofts Apartments;The Loft Apartments|*728 A BELLAIRE AVE
Farmstead Townhomes|303 Farmstead Ln|Nevins Real Estate Management|{NV}farmstead-lane-townhomes|Farmstead Town Houses;Farmstead Lane Townhomes|
Park Forest Apartments|901 W Aaron Dr|Nevins Real Estate Management|{NV}park-forest-apartments|| 903 W AARON DR;801 W AARON DR;805 W AARON DR;905 W AARON DR;907 W AARON DR;909 W AARON DR;911 W AARON DR;913 W AARON DR;915 W AARON DR;917 W AARON DR
Burrowes Corner|119 S Burrowes St|GN Associates|{GN}burrowes-corner||
GN Centre|142 S Allen St|GN Associates|{GN}gn-centre||
Park Place|224 S Burrowes St|GN Associates|{GN}park-place|Park Place Apartments|
The G|245 S Burrowes St|GN Associates|https://www.gnrealty.com/all-properties||
The Graduate|138 S Atherton St|GN Associates|{GN}the-graduate|The Graduate Apartments|
The Lion|245 S Atherton St|GN Associates|{GN}the-lion|The Lion Apartments|
Town Square|255 S Atherton St|GN Associates|{GN}town-square||
East Side Apartments|736 E Foster Ave|GN Associates|{GN}east-side-apartments|East Side|
Alexander Court at The Canyon|309 E Beaver Ave|The Canyon|{CY}alexander-court/|Alexander Court;The Canyon|
Cedarbrook at The Canyon|320 E Beaver Ave|The Canyon|{CY}cedarbrook/|Cedarbrook|
Diplomat at The Canyon|329 E Beaver Ave|The Canyon|{CY}the-diplomat/|Diplomat;The Diplomat|
Beaver Hill at The Canyon|340 E Beaver Ave|The Canyon|{CY}beaver-hill/|Beaver Hill;Beaver Hill Apartments|
Garner Court at The Canyon|228 S Garner St|The Canyon|{CY}garner-court/|Garner Court|
College Park|415 W College Ave|Allen & Pugh (Ethos Residential)|{ET}college-park|College Park by Allen & Pugh;Lenwood Apartments|
Mount Nittany|1006 S Pugh St|Allen & Pugh (Ethos Residential)|{ET}mount-nittany|Mount Nittany Apartments;Mount Nittany by Allen & Pugh|
Allegory|917 S Allen St|Allen & Pugh (Ethos Residential)|{ET}allegory|Allegory by Allen & Pugh;Lenwood Place|
Penny|1013 S Allen St|Allen & Pugh (Ethos Residential)|{ET}penny|Penny by Allen & Pugh;Allen Park Apartments;Allen Park|
Americana House|119 Locust Ln|Property Management Inc|{PM}americana-house/|Americana House Apartments|
Laurel Terrace|317 E Beaver Ave|Property Management Inc|{PM}laurel-terrace/||*
Foster Arms|134 E Foster Ave|Property Management Inc|{PM}foster-arms/|Foster Arms Apartments|
Dorchester House|600 W College Ave|Property Management Inc|{PM}dorchester-house/|Dorchester House Apartments|
Hamilton Court|204 E Hamilton Ave|Property Management Inc|{PM}hamilton-court/||*
220 E Hamilton Ave|220 E Hamilton Ave|Property Management Inc|{PM}220-east-hamilton/||
301 South Atherton|301 S Atherton St|Property Management Inc|{PM}301-south-atherton/|301 S Atherton St|
Fraser House|242 S Fraser St|Property Management Inc|{PM}fraser-house-downtown-state-college/||246 S FRASER ST
128 N Gill St|128 N Gill St|Property Management Inc|{PM}128-north-gill-street/|Orange Alley|129 ORANGE ALY
124 N Gill St|124 N Gill St|Westside Village|{WV}|125 Orange Alley|125 ORANGE ALY
Farmstead Lane Apartments|300 Farmstead Ln|Property Management Inc|{PM}farmstead-lane/|Farmstead Lane|
Ashwicken Court|1506 N Ashwicken Ct|Property Management Inc|{PM}ashwicken-court/|Ashwicken Court Townhomes|*
Highlandon Court|1631 Highlandon Ct|Property Management Inc|{PM}highlandon-court/|Highlandon Court Townhomes|*
Bayfield Court|1823 Bayfield Ct|Property Management Inc|{PM}bayfield-court/|Mase Townhomes|*
Park Forest Villas|922 W Aaron Dr|Property Management Inc|{PM}park-forest-villas/||
Blue Course Commons|446 Blue Course Dr|Property Management Inc|https://www.livebluecourse.com/||
126 E Nittany Ave|126 E Nittany Ave|Continental Real Estate Management|{CO}property---126-e-nittany-avenue|Heatherbloom Apartments|
Biscayne/Sarasota|703 W College Ave|Continental Real Estate Management|{CO}property---703-721-w-college-ave--biscayne-apartments|Biscayne Apartments;Sarasota;701 W College Ave|*
164 E McCormick Ave|164 E McCormick Ave|Continental Real Estate Management|{CO}property---164-mccormick-avenue||
234-240 S Barnard St|236 S Barnard St|Continental Real Estate Management|{CO}236-238-s-barnard-street|236-238 S Barnard St|*
528 W College Ave|528 W College Ave|Continental Real Estate Management|{CO}apartments||
718 W College Ave|718 W College Ave|Continental Real Estate Management|{CO}apartments||
521 W College Ave|521 W College Ave|Continental Real Estate Management|{CO}apartments||
712 W College Ave|712 W College Ave|Continental Real Estate Management|{CO}apartments||
215 E Calder Way|215 E Calder Way|Continental Real Estate Management|{CO}apartments|212-214 E College Ave|*213 E CALDER WAY
241 E Nittany Ave|241 E Nittany Ave|Continental Real Estate Management|{CO}apartments||
Lions Gate|424 Waupelani Dr|Continental Real Estate Management|{CO}property---lions-gate|Lions Gate Apartments;Lion's Gate Apartments|
Teaberry Ridge|1120 Teaberry Ln|Continental Real Estate Management|{CO}property---teaberry-ridge||
Towneview|200 Bradley Ave|Continental Real Estate Management|{CO}property---towneview|Towneview Apartments|*
Stone Glenn|1730 Bristol Ave|Continental Real Estate Management|{CO}stone-glenn|Stone Glenn Apartments|
Longmeadow Townhomes|116 1 Edith St|Continental Real Estate Management|{CO}property---longmeadow|Long Meadow Townhomes|*
203 E Fairmount|203 E Fairmount Ave|Fairmount Property Management|{FP}|203 East Fairmount|
235 E Fairmount|235 E Fairmount Ave|Fairmount Property Management|{FP}|235 East Fairmount|
112 W Hamilton Ave|112 W Hamilton Ave|Fairmount Property Management|{FP}||
Pugh Waring McCormick Apartments|913 S Pugh St|Fairmount Property Management|https://www.fairmountpm.com/graduate-professional-living|Pugh & Waring Townhomes;Pugh Waring McCormick|*
220 E Nittany Ave|220 E Nittany Ave|Prime Property Group (PSU Houses)|{PS}||
632 W College Ave|632 W College Ave|Prime Property Group (PSU Houses)|{PS}||
427-435 W Beaver Ave|427 W Beaver Ave|Prime Property Group (PSU Houses)|{PS}|433 W Beaver Ave;435 W Beaver Ave;170 H Alley|*
127 S Barnard St|127 S Barnard St|Prime Property Group (PSU Houses)|{PS}||
425 W College Ave|425 W College Ave|College West LLC|{CW}|422 Clay Ln|*
316 S Allen St|316 S Allen St|College West LLC|{CW}||
231 S Atherton St|231 S Atherton St|College West LLC|{CW}||
507 W College Ave|507 W College Ave|College West LLC|{CW}||
512 W College Ave|512 W College Ave|College West LLC|{CW}||
513 W College Ave|513 W College Ave|College West LLC|{CW}||
706 W College Ave|706 W College Ave|College West LLC|{CW}||
134 N Patterson St|134 N Patterson St|College West LLC|{CW}||
117 E McCormick Ave|117 E McCormick Ave|College West LLC|{CW}||904 S PUGH ST
130 W Nittany Ave|130 W Nittany Ave|West College Realty|https://www.westcollegerealty.com/130-west-nittany.html||
Concourse Plaza|315 W Hamilton Ave|West College Realty|https://www.westcollegerealty.com/305-333-west-hamilton-avenue.html|305-333 W Hamilton Ave;305 W Hamilton Ave;307 W Hamilton Ave;317 W Hamilton Ave;319 W Hamilton Ave;331 W Hamilton Ave;333 W Hamilton Ave|305 W HAMILTON AVE;307 W HAMILTON AVE;317 W HAMILTON AVE;319 W HAMILTON AVE;331 W HAMILTON AVE;333 W HAMILTON AVE
The Allenway|315 S Allen St|Atlas Realty Management|https://www.theallenway.com/|Allenway;Allenway Building|*110 E FOSTER AVE
Marion Place|135 E Nittany Ave|Atlas Realty Management|https://www.marionplace.com/|Marion Place State College|
127 N Sparks St|127 N Sparks St|Westside Village|{WV}|129 N Sparks St|129 N SPARKS ST
131 N Sparks St|131 N Sparks St|Westside Village|{WV}||
129 S Sparks St|129 S Sparks St|Westside Village|{WV}||
238 E Fairmount Ave|238 E Fairmount Ave|Westside Village|https://www.rentwestsidevillage.com/availability||
400-406 S Allen St|406 S Allen St|Westside Village|{WV}|400 S Allen St;404 S Allen St|400 S ALLEN ST;404 S ALLEN ST
248-256 S Burrowes St|254 S Burrowes St|Westside Village|{WV}|248 S Burrowes St;250 S Burrowes St;256 S Burrowes St|248 S BURROWES ST;250 S BURROWES ST;256 S BURROWES ST
615 Clay Lane|615 Clay Ln|Westside Village|{WV}|122 N Gill St|122 N GILL ST
The Sanderling|616 W College Ave|Westside Village|{WV}|616 W College Ave|
619 W College Ave|619 W College Ave|Westside Village|{WV}||
623 W College Ave|623 W College Ave|Westside Village|{WV}||
633 W College Ave|633 W College Ave|Westside Village|{WV}||
639 W College Ave|639 W College Ave|Westside Village|{WV}||111 N SPARKS ST;113 N SPARKS ST
224-226 S Barnard St|224 S Barnard St|Westside Village|{WV}|226 S Barnard St|*
Riviera Apartments|1229 S Allen St|Brickwork Properties|{BW}|1231 S Allen St|1231 S ALLEN ST
Hampshire Apartments|626 S Pugh St|Brickwork Properties|{BW}|Hampshire|
Parkview Apartments|127 E Hamilton Ave|Brickwork Properties|{BW}|Parkview|
Twin Towers|1218 S Allen St|Brickwork Properties|{BW}||
Villa Court|307 S Corl St|Brickwork Properties|{BW}||321 S CORL ST
CSJV Townhouses|302 S Corl St|Brickwork Properties|{BW}||*306 S CORL ST
Corl West|407 S Corl St|Brickwork Properties|{BW}|419 S Corl St;421 S Corl St|*
255 S Corl St|255 S Corl St|Brickwork Properties|{BW}||
Falport 1215|1215 S Allen St|Brickwork Properties|{BW}||
The Pad|138 High St|Brickwork Properties|{BW}|539 E Beaver Ave|*
623 W Nittany Ave|623 W Nittany Ave|Brickwork Properties|{BW}|625 W Nittany Ave|625 W NITTANY AVE
Paramont Circle|980 Stratford Ct|Prime Management LLC|{PR}|Paramont Circle Apartments|*
Paramont Woods|917 Oakwood Ave|Prime Management LLC|{PR}|Paramont Woods Apartments|*
Kensington Court|918 Oakwood Ave|Prime Management LLC|{PR}||*
State College Collective on Northbrook|145 Northbrook Ln|State College Collective|{SC}northbrook/|State College Collective;State College Collective at Northbrook;Northbrook Greens;Copper Beech Northbrook;Copper Beech Townhomes|*120 107 NORTHBROOK LN
State College Collective on Farmstead|130 Farmstead Ln|State College Collective|{SC}farmstead/|State College Collective at Farmstead;Copper Beech Oak Hill|*130 170 FARMSTEAD LN
State College Collective Aaron I|1100 W Aaron Dr|State College Collective|https://www.statecollegecollective.com/aaron/|State College Collective AARON I|
State College Collective Aaron II|1003 W Aaron Dr|State College Collective|https://www.statecollegecollective.com/aaron-2/|State College Collective AARON II|
State College Collective on Oakwood|413 Oakwood Ave|State College Collective|{SC}oakwood/|400 Oakwood Ave;Copper Beech Oakwood|*
Yugo Echelon State College|330 W College Ave|Yugo|https://yugo.com/en-us/global/united-states-of-america/state-college-pa/echelon|Echelon State College;Yugo Echelon;Echelon;The Standard at State College;The Standard|
Yugo Pinnacle State College|412 W College Ave|Yugo|https://yugo.com/en-us/global/united-states-of-america/state-college-pa/pinnacle|The Metropolitan;Yugo Pinnacle;Metropolitan Apartments;Pinnacle;The Metropolitan at State College;The Met|
oLiv Highland|240 S Pugh St||https://olivhighland.com/|Oliv Highland|
oLiv Hetzel|114 Hetzel St||https://olivhetzel.com/|Oliv Hetzel|
The Maxxen|131 Hiester St||https://themaxxen.com/|The Maxxen State College;Maxxen;HERE State College|
The Legacy at State College|478 E Calder Way||https://www.thelegacystatecollege.com/|Legacy Apartments;The Legacy|
Park Hill Apartments|478 E Beaver Ave||https://www.liveparkhill.com/|Park Hill|
Calder Commons|520 E Calder Way||https://caldercommons.com/|Calder Commons Apartments|
RISE at State College|532 E College Ave||https://risestatecollege.com/|The Rise Apartments;Rise|
Meridian on College Avenue|646 E College Ave||https://meridianoncollegeavenue.com/|The Meridian;Meridian;The Meridian Apartments;Gateway Center|*
Haus State College|914 W College Ave||https://hausstatecollege.com/|Haus;Haus Apartments|
Beaver Gardens|521 E Beaver Ave|CM&F Associates|http://www.beavergardens.com/||*525 E BEAVER AVE
co.space|244 E Nittany Ave||https://www.thecospace.com/|the co.space|
Parkway Plaza|1000 Plaza Dr||https://liveparkwayplaza.com/|Parkway Plaza Apartments;Parkway Plaza Student Apartments|*1102 PLAZA DR;*2214 PLAZA DR;*3618 PLAZA DR;333 LOGAN AVE
South View Apartments and Townhomes|425 Waupelani Dr||https://www.southviewstatecollege.com/|South View Apartments;Southview;Imperial Towers|
Brexx at State College|300 Waupelani Dr||https://www.brexxpsu.com/|Brexx;The Retreat Apartments|
Southgate Apartments|713 Southgate Dr||https://southgatestatecollege.com/|Southgate Apartments and Townhomes|*
The Retreat on Westerly|418 Westerly Pkwy||https://www.retreatwesterly.com/|Retreat on Westerly|
Briarwood Apartments and Townhomes|679 Waupelani Dr|Morgan Properties|https://www.morgan-properties.com/apartments/pa/state-college/briarwood-apartments-townhomes/|Briarwood;Briarwood Apartment Homes & Townhomes|*728 W WHITEHALL RD;*771 W WHITEHALL RD
The Yards at Old State|1830 Blue Course Dr||https://www.theyardsatoldstate.com/|The Yards|*128 TAILGATE AVE;*167 WHITEOUT WAY
Alight State College|348 Blue Course Dr||https://www.alight-statecollege.com/|Alight;The Park at State College|
College Court|265 Blue Course Dr|Nittany Property Management|https://www.nittanypm.com/|College Court Apartments|
Hemmingway Place|1051 Teaberry Ln||https://www.hemmingwayplace.com/|Hemmingway Place Apartments|
The Pointe State College|501 Vairo Blvd||https://www.pointestatecollege.com/|The Pointe;The Pointe at State College|
Tremont Student Living|201 Vairo Blvd||https://www.tremontstudentliving.com/|Tremont;Lion's Crossing|
Vairo Village|10 Vairo Blvd||https://www.vairovillage.com/|Vairo Village Apartments|332 VAIRO BLVD;312 VAIRO BLVD
The Bryn|601 Vairo Blvd||https://www.livethebryn.com/|The Bryn Apartments|
The Heights at State College|201 Northwick Blvd||https://www.heightsatstatecollege.com/|The Heights|*155 DEWSBURY HTS;*166 GRIMSBY HTS;*209 LEVASHIRE HTS
The Valley|870 Toftrees Ave||https://www.thevalleystatecollege.com/|The Valley Apartments & Townhomes;The Valley State College;The Valley Apartments|880 TOFTREES AVE
The View|850 Toftrees Ave||https://www.theviewstatecollege.com/|The View Apartments;The View State College|
The Station State College|801 Toftrees Ave||https://thestationstatecollege.landmark-properties.com/|The Station|
Aspen State College|350 Squirrel Dr||https://www.aspenstatecollege.com/|Aspen;Aspen Apartments|250 SQUIRREL DR
Turtle Creek Apartments|240 Toftrees Ave|Toftrees Apartments|https://www.toftreesapartments.com/turtle-creek-apartments/|Turtle Creek;Toftrees Apartments - Turtle Creek Apartments|*318 TOFTREES AVE
Cooper's Pond Townhomes|701 Cricklewood Dr|Toftrees Apartments|https://www.toftreesapartments.com/coopers-pond/|Cooper's Pond|*
Toftrees|390 Toftrees Ave|Toftrees|https://www.toftrees.net/|Toftrees Apartments;Highwoods at Toftrees Apartments|*720 TOFTREES AVE;650 TOFTREES AVE;660 TOFTREES AVE;*540 TOFTREES AVE;*521 TOFTREES AVE;*430 TOFTREES AVE
Parkgate|331 Toftrees Ave|Toftrees|https://www.toftrees.net/|Parkgate Apartments|*359 TOFTREES AVE
Houseasaurus|527 W Beaver Ave|student co-op|https://houseasaurus.github.io/|Houseasaurus Co-op|
Imperial Townhomes|845 Southgate Dr|||Imperial Towers Townhomes|*
Marvin Gardens|211 Easterly Pkwy|Hendricks Investments|http://www.noahsarkinvestments.com/properties.html||*217 EASTERLY PKWY
University Court|625 S Pugh St||||619 S PUGH ST
Fraser Centre Apartments|217 W Beaver Ave|||Fraser Centre Residential|
131 W Park Ave|131 W Park Ave||||
The Willows|1728 Blue Course Dr||||*
Allen|729 S Allen St|The Apartment Store|{AS}allen/|Allen Apartments;731 S Allen St|731 S ALLEN ST;733 S ALLEN ST;735 S ALLEN ST;737 S ALLEN ST;739 S ALLEN ST
Irvin|109 E Irvin Ave|The Apartment Store|{AS}irvin/|Irvin Apartments|
333 S Allen St|333 S Allen St||||
Burrowes Street Apartments|331 S Burrowes St|The Apartment Store|{AS}burrowes-street-apartments/||*
South Allen|426 S Allen St|The Apartment Store|{AS}south-allen/||
Strouse/Weaver Townhomes|319 Strouse Ave|The Apartment Store|{AS}strouse-weaver-townhomes/||*;*1925 WEAVER ST
Southside Court|610 Southgate Dr|The Apartment Store|{AS}southside-court-2/|Southside Commons|612 SOUTHGATE DR;614 SOUTHGATE DR;616 SOUTHGATE DR;618 SOUTHGATE DR;620 SOUTHGATE DR;622 SOUTHGATE DR;624 SOUTHGATE DR;626 SOUTHGATE DR;628 SOUTHGATE DR;630 SOUTHGATE DR;632 SOUTHGATE DR;634 SOUTHGATE DR;652 SOUTHGATE DR;654 SOUTHGATE DR;656 SOUTHGATE DR;658 SOUTHGATE DR;660 SOUTHGATE DR;662 SOUTHGATE DR;664 SOUTHGATE DR;666 SOUTHGATE DR;668 SOUTHGATE DR;670 SOUTHGATE DR;672 SOUTHGATE DR;674 SOUTHGATE DR;676 SOUTHGATE DR
The Porch|236 E Foster Ave|Trout Housing|http://www.trouthousing.com/|234 - 240 East Foster Avenue|*
950 W Aaron Dr|950 W Aaron Dr||||
129 Locust Lane|129 Locust Ln|||Silent Moon building|
501 W College Ave|501 W College Ave||||
309 W Beaver Ave|309 W Beaver Ave|Hendricks Investments|http://www.noahsarkinvestments.com/properties.html||311 W BEAVER AVE;307 W BEAVER AVE
123 W Nittany Ave|123 W Nittany Ave|Hendricks Investments|http://www.noahsarkinvestments.com/properties.html||
529 W College Ave|529 W College Ave||||*
126 E Fairmount Ave|126 E Fairmount Ave|Hendricks Investments|http://www.noahsarkinvestments.com/properties.html||
318 W Nittany Ave|318 W Nittany Ave||||*
703-707 S Allen St|707 S Allen St||||*
720-728 W College Ave|726 W College Ave||||*
203-225 W Hamilton Ave|221 W Hamilton Ave||||*
725 S Atherton St|725 S Atherton St||||
406-420 S Corl St|406 S Corl St||||*
1006-1007 Golfview Ave|1006 Golfview Ave||||1007 GOLFVIEW AVE
1000 W Aaron Dr|1000 W Aaron Dr||||
Manorway|534 Easterly Pkwy||||*613 EASTERLY PKWY
870-940 Cricklewood Dr|930 Cricklewood Dr||||*
1210 N Atherton St|1210 N Atherton St|Hendricks Investments|http://www.noahsarkinvestments.com/properties.html||
The Towers|403 S Allen St|||Towers|
101 E Beaver Ave|103 E Beaver Ave||||*
108 W Beaver Ave|108 W Beaver Ave||||
Duckpond Apartments|834 E College Ave||||*
""".strip().splitlines()]
def k(s): return re.sub(r'\s+',' ',re.sub(r'[^A-Z0-9 ]','',s.upper())).strip()
P=json.load(open(D/'cache/gis_parcels.json')); A={}; 
for p in P:
    for a,n in p['addr'].items(): A.setdefault(k(a),[]).append((p,n))
PT={}
for r in json.load(open(D/'cache/gis/addr.json')) if (D/'cache/gis/addr.json').exists() else []: pass
out=[];miss=[];used={}
for l in ROWS:
    n,ad,mg,u,al,mem=(x.strip() for x in (l+'|||||').split('|')[:6])
    star=mem.startswith('*') and mem.strip()=='*'; mem=[] if star else [m.strip() for m in mem.split(';') if m.strip()]
    ps=[];bad=[];U={}
    for m in [('*' if star else '')+ad]+mem:
        s=m.startswith('*'); h=A.get(k(m.lstrip('*')))
        if not h: bad.append(m); continue
        for p,c in h:
            U[id(p)]=p['units'] if s else max(U.get(id(p),0),0)+c if U.get(id(p))!=p['units'] else p['units']; ps.append(p)
    if bad and not ps: miss.append((n,bad))
    elif bad: print('part',n,bad)
    units=sum(U.values()); p=ps[0] if ps else None
    if n=='The Retreat on Westerly':
        q=next(r for r in json.load(open(D/'cache/ocp_rows.json')) if 'Retreat on Westerly' in r[0]); p={'lat':q[3],'lng':q[4]}
    out.append({"name":n,"address":f"{ad}, State College, PA","lat":p and p['lat'],"lng":p and p['lng'],"type":"Apartment","website":u,"manager":mg,"aliases":[x for x in al.split(';') if x.strip()],"members":mem,"units_county":units or None,"tax":sorted({q.get('tax') or q.get('id') or '' for q in ps}),"sources":["manager"]})
    for q in ps: used.setdefault(id(q),[]).append(n)
json.dump(out,open(D/'cand_manual.json','w'),indent=1)
print(len(out),'rows; no parcel:',miss)
left=[p for p in P if id(p) not in used and p['units']>=5 and p['dist']<=4400 and p['type'] not in('CS','CX','CR','CB','CM','RF','CO','C5','CL','C2','C3','C4','AC','CY','VX')]
json.dump([{**{a:p[a] for a in('type','units','dist','owner','landmarks','lat','lng')},'addr':list(p['addr'].items())} for p in left],open(D/'cache/parcels_unmatched.json','w'),indent=1)
print('5+ unit parcels no manager row:',len(left)); 
if '-v' in sys.argv:
    for p in left: print(p['units'],p['type'],p['dist'],list(p['addr'])[:3],p['landmarks'][:2],p['owner'])
    for o in out: print(o['units_county'],o['name'],end=' ; ')
