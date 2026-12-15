# UCF second-pass pricing

## Counts
- site_found_no_prices: 5
- found_priced_source: 16
- ils_only: 4

## Found priced sources
- Boardwalk at Alafaya Trail -> https://boardwalkapts.net/ | property_site | Plain page text on home: 'Smart rates of $849.00 per room, subject to change'. /leasing/ says call for current rates. | sample: {'plan': '4BR/4BA individually leased', 'beds': '4', 'price': 849}
- Arden Villas -> https://www.ardenvillasorlando.com/floor-plans | property_site | Webflow CMS cards div.floor-plans-item (8 plans), each prints 'Rates as low as: $X' plus beds/baths/sqft; fs-cmsfilter-field attributes carry price. | sample: {'plan': 'A1', 'beds': 'Studio', 'price': 1190}
- Ashton at Waterford Lakes -> https://www.udr.com/orlando-apartments/waterford-lakes/ashton-at-waterford-lakes/floor-plans/ | property_site | Plain page text on UDR floor-plans page: '1 BEDROOM (STARTING AT $1,547)' headers and per-plan 'Rent starting at: $X'. No JSON XHR seen in resource list. | sample: {'plan': '1 Bedroom group', 'beds': '1', 'price': 1547}
- Riverwind At Alafaya Trail -> https://www.407apartments.com/riverwind-apartments | local_realtor | Plain page text on a floor-plans/pricing section: 'FROM $749 / ROOM' and 'Spring move-ins available at $749/month'. | sample: {'plan': '4BR/4BA per room', 'beds': '4', 'price': 749}
- The Phoenix Orlando -> https://www.livephoenixorlando.com/orlando/the-phoenix-orlando/conventional/ | property_site | Entrata cards .fp-card: name, beds/baths, sqft, '$1,631/month' or 'Starting from $1,414/month' in fee-transparency-text; JSON-LD ApartmentComplex has Monthly Rent additionalProperty. Header text 'ranges from $1,414.00 to $2,066.00 /month'. | sample: {'plan': 'The Azalea', 'beds': '1', 'price': 1631}
- NorthView -> https://www.housing.ucf.edu/rates/ | university | HTML table (3 tables on page) with columns Community, Room Type, Building, Fall, Spring, Summer; NorthView rows priced per semester per person. Page currently shows 2027-28 year. | sample: {'plan': 'Private Bedroom 4/4 Apartments (Fl 1-7)', 'beds': '4', 'price': 5789}
- Advenir at Polos East -> https://www.advenirliving.com/poloseast/ | property_site | Plain page text on home page cards: plan name, 'BEDS / BATHS', 'SQUARE FOOTAGE', 'RENT: $1,363/MONTH'. Entrata website template (commoncf.entrata.com assets). | sample: {'plan': 'Austin', 'beds': '1', 'price': 1363}
- Alafaya Woods -> https://www.udr.com/orlando-apartments/oviedo/alafaya-woods/floor-plans/ | property_site | Plain page text: '2 BEDROOMS (STARTING AT $1,848)', per-plan 'Rent starting at: $X'. | sample: {'plan': '2 Bedroom group', 'beds': '2', 'price': 1848}
- Waterford Landing Condominium -> https://floridahomegrouprealty.com/en/mls-properties/property/2550-n-alafaya-trail-unit-10202-o6444515/ | local_realtor | Plain page text on an MLS-fed brokerage listing: 'Listed price: $1,295/mo' for Unit 10202; title 'Condo for rent'. Single unit only. | sample: {'plan': 'Unit 10202 condo', 'beds': '', 'price': 1295}
- Royal Vista Townhomes -> https://houseswithhart.net/home-search/listings/7930420519217415846-2018-ROYAL-VISTA-CT | local_realtor | Plain page text on brokerage IDX listing: '5 Beds | 3.5 Baths | 1,604 sqft | $2,650/month'. Listed Aug 27 2026, Active. | sample: {'plan': '2018 Royal Vista Ct townhome', 'beds': '5', 'price': 2650}
- The Vista at Winter Park -> https://sns.myresman.com/Portal/Applicants/Availability?a=1550&p=a24caa6f-cad9-40a7-97b3-9a0f7b06c1cf | leasing_portal | ResMan applicant portal server-rendered text: plan blocks show 'Rent 1,579.00 - 1,649.00' (no $ sign), unit rows '12 Month 1,649.00'. Resource list shows no JSON XHR on load (only /Portal/Applicants/PetPolicy). | sample: {'plan': 'Classic - 2 Bed 2 Bath (910 sf)', 'beds': '2', 'price': 1579}
- Indigo Winter Park Apartments -> https://www.mckinley.com/apartments/florida/winter-park/indigo/ | manager_site | JS-rendered (Gatsby) cards in page text: plan name, '$1299 - $1659', beds/baths/sqft, filters by Max Rent. Data comes from page-data JSON on mckinley.com (/page-data/apartments/florida/winter-park/indigo/page-data.json). | sample: {'plan': 'Harmony', 'beds': '1', 'price': 1299}
- Liv at Winter Park Apartment Homes -> https://www.livatwinterpark.com/orlando/liv-at-winter-park/conventional/ | property_site | Entrata .fp-card with 'Starting from $1,116 per month' per plan (E1 Studio, A1, A2 ...). 17mo/16mo lease terms noted. | sample: {'plan': 'E1', 'beds': 'Studio', 'price': 1116}
- Summerlin at Winter Park -> https://summerlinatwinterpark.securecafe.com/onlineleasing/summerlin-at-winter-park-apartments/floorplans.aspx | leasing_portal | SecureCafe/RentCafe floorplans.aspx server-rendered text: plan name, Bed, Bath, Sq.Ft., 'Rent $1,279 - $2,115'. Own site shows no prices and links to this portal. | sample: {'plan': 'Aqua', 'beds': '1', 'price': 1279}
- The Blake -> https://www.livetheblakeapts.com/residences.html | property_site | Plain page text cards: 'Design 1A / Starting at $1,612 / 698 Sq. Ft.'; JSON-LD FloorPlan has beds/baths/sqft; unit rows on /floor-plan/<n>-bedroom/design-xx.html. | sample: {'plan': 'Design 1A', 'beds': '1', 'price': 1612}
- Windmill Point -> https://floridahomegrouprealty.com/en/mls-properties/property/2541-n-alafaya-trail-unit-79-o6458042/ | local_realtor | Plain page text on MLS-fed brokerage listing: 'Listed price: $1,245/mo' Unit 79, 2541 N Alafaya Trail ('Condo for rent'). | sample: {'plan': '2541 N Alafaya Trail Unit 79', 'beds': '', 'price': 1245}

## Not found / no prices
- University Apartments: site_found_no_prices - Address 12017 Solon Drive matches. 1BR/2BR, rent includes cable/internet. A person would have to open the application package PDF; not verified.
- River Park Apartments, Ltd.: ils_only - Google results: own site + ILS only. RealPage OneSite used for resident login only.
- The Flats At Avalon Park: site_found_no_prices - Address 12001 Avalon Lake Dr; avalonparkorlando.com (master community) says call 407.273.4337. ILS (apartments.com, rentseeker) list it. Parkside at Avalon Park is a separate Greystar property.
- Villa Valencia Apartments: site_found_no_prices - Address 8100 Claire Ann Dr matches. 2 months free through 12/31/2026 promo. Plans: 1 BD W/Balcony, 2 BD W/Den, 3 BD W/Solarium, 2 BD W/Balcony, 2 BD W/Solarium (5 and 4 available).
- The Place at Alafaya: site_found_no_prices - Own domain dead. Address 11600 Mackay Blvd matches. ILS (apartmentfinder, apartmenthomeliving, homes.com) list it. 1,395-bed student property per JLL.
- Hunters Reserve: ils_only - Condo on Reserve Cir Oviedo. ucf.offcampuspartners.com also lists units (campus directory, banned).
- The Park Apartments: ils_only - Address 7528 Park Promenade Dr matches ILS.
- Hudson at East: ils_only - Owner Starlight; Bainbridge/Greystar mentioned on yelp. ILS addresses say 12530 Innovation East Dr (ours 12518).
- Golden Oaks: site_found_no_prices - Address 7701 Acorn Woods Cir matches. ILS forrent shows 'Starting at $925'. skybriz.com/SkyNest page is a staging/aggregator, ignore.

## Surprising
- NorthView rate is per semester ($5,789), UCF rates page 2027-28.
- Boardwalk and Riverwind are per-room rents.
- Arden Villas: Webflow page shows rents while Entrata portal does not.
- Riverwind source 407apartments.com is a local locator; borderline.
- Condos and Royal Vista give only unit-level realtor listings (FHG Realty, Houses with Hart).
- University Apartments rates are probably inside application PDF (not downloaded).
- Villa Valencia: Call For Pricing despite promo.