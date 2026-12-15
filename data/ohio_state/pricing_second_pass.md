# Ohio State second-pass pricing search

## Counts
- site_found_no_prices: 15
- ils_only: 5
- found_priced_source: 5
- not_a_rental: 4

## Found priced sources
- Stadium View Apartments -> https://www.thestadiumviewapartments.com/
  - how shown: plain page text on home page "TERMS RENT $925 - $1125" for 1 Bedroom / 2 Bedroom; AppFolio availability widgets
  - platform: Duda site + AppFolio (thomasfortincollc.appfolio.com)
  - sample: [{'plan': '1-2 Bedroom', 'beds': '1-2', 'price': '$925-$1125'}]
  - identity: name only; page address is 858 Kinnear Road, NOT 1821 Kenny Rd; Thomas Fortin Co sister of Kenny Road. Our input address 1821 Kenny Rd is the Kenny Road Apartments address; Stadium View is really at 858 Kinnear Rd 43212. Fix address before wiring.
- Colony Club Apartments -> https://irp.cdn-website.com/359d2136/files/uploaded/2026+Colony+Club+Brochure.pdf
  - how shown: PDF brochure page 2 "Floorplans & Pricing" (image-ish text, gets no get_page_text; use pdf text extraction/OCR); home page also shows RENT RANGE $940 - $1395; /availability is AppFolio listings widget (0 results now)
  - platform: Duda site + AppFolio (greercommunities.appfolio.com)
  - sample: [{'plan': 'One Bedroom', 'beds': 1, 'price': '$940-$1225'}, {'plan': 'Two Bedroom Breakfast Bar', 'beds': 2, 'price': '$1085-$1395'}]
  - identity: True; Greer Communities LLC; 1190 Chambers Rd matches. Home page /: "RENT RANGE | $940 - $1395".
- Kenny Road Apartments -> https://www.kennyroadapartments.com/
  - how shown: plain page text on home page: "1 BEDROOM TERMS RENT $879 - $915 DEPOSIT $500"; /availability and /availability-by-floor-plan are AppFolio listing widgets (empty now, 0 units)
  - platform: Duda site + AppFolio (thomasfortincollc.appfolio.com)
  - sample: [{'plan': '1 Bedroom', 'beds': 1, 'price': '$879-$915'}]
  - identity: True; Thomas Fortin Co. 1821 Kenny Road, Columbus 43212 matches. Rent is a range only; no live units.
- Sonnenblick Apartments -> https://krgre.com/community-details/?propid=885
  - how shown: plain page text: availability cards in "Availability" section (unit address, promo, price "$1,490", beds/baths, Rent/Mo.); no XHR seen
  - platform: Kohr Royer Griffith Inc (krgre.com) WordPress
  - sample: [{'plan': '722 Thurber Dr W C, 1 Bedroom 1st Floor Flat', 'beds': 1, 'price': '$1,490'}, {'plan': '722 Thurber Dr W D', 'beds': 1, 'price': '$1,490'}]
  - identity: partial: listing cards use 722/726 Thurber Drive West; our address 730 Thurber Dr W is same complex; Page cards say "2 Beds 1 Bath" next to "1 Bedroom 1st Floor Flat" title (conflict, verify). Promo: 1st month free with 13 mo lease. First pass said no rental page; the ?propid=885 community page does list units. Prices appear only when units are available.
- Riverview Plaza -> https://www.bakerrentalcompany.com/property.php?id=11
  - how shown: plain page text in property description: "1 & 2 bedroom flat apartments starting at $665.00/month"
  - platform: custom PHP (property.php?id=11)
  - sample: [{'plan': '1 & 2 bedroom flat', 'beds': '1-2', 'price': 'from $665/mo'}]
  - identity: True; Baker Rental Company (local manager, mgr Lance Harris 614-268-7232). 750 Riverview Drive matches. Only a from-price, no per-plan prices.

## ILS-only (price only on listing sites)
- Park Place Apartments - Weinland Park
- The Deco
- Ravine Flats at Iuka
- The View on Fifth
- Battery B

## Surprising
- Stadium View Apartments is really at 858 Kinnear Rd (Thomas Fortin Co), not 1821 Kenny Rd; its site shows 1-2BR $925-$1125.
- Sonnenblick has priced availability cards on krgre.com/community-details/?propid=885 (722/726 Thurber Dr W, $1,490).
- Colony Club prices only in the 2026 brochure PDF (page 2) plus a home-page rent range.
- The Point on Lane is now an OSU residence hall (thepointonlane.com redirects to housing.osu.edu); rate loads via XHR housing.osu.edu/hms/rates/data (not retrievable).
- Park Place (354 E 11th) config URL 7rent.com/90e8thave is a different building; 354 E 11th is Grant Commons.
- Ohio Stater closes Oct 2026; Flats at Kramer Place all units sold; Chatham Village is an HOA with individually owned rentals.
- Shared managers: Coastal Ridge (Station 324, Aston Place, Jerome), JDS (Battery B, Jeffrey, King), Schiff (Wilson Place, Ravine Flats), Thomas Fortin (Kenny Road, Stadium View). None publishes rents except Fortin.
- Not checked beyond first pass: StateHouse (3 sites) still Call for Pricing; Pavey Square and View on High Entrata iframes render blank.