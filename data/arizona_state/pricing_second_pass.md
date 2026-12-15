# ASU second-pass pricing search

Counts per verdict:

- ils_only: 26
- site_found_no_prices: 20
- found_priced_source: 11
- not_found: 11
- not_a_rental: 5

## Found priced sources

- **The Cleo Tempe** -> https://www.thecleotempe.com/floor-plans (property_site, Webflow + Hyly). How: Webflow static page text: floor-plan cards (Aura/Vista/Foundry/Horizon/Oasis) and detail pages show 'Standard: Call for Pricing  Upgrade: $769' per bed space; list page has price slider. Most plans say Call for Pricing. Sample: Oasis Upgrade $769 per bed (standard: call for pricing)
- **Echo Tempe** -> https://www.zendoor.com/our-properties/echo-tempe (manager_site, Zendoor (property manager site, AppFolio-style availability tab)). How: plain page text: 'Rent Range $1395 - $1650' plus 2BR/1BA 726 sf, availability link on Zendoor site. Sample: 2BR/1BA 726sf $1395-$1650
- **Hayden Square Condos** -> https://www.kennethjamesrealty.com/hayden-square-for-rent/ (local_realtor, MLS IDX (Kenneth James Realty site)). How: Kenneth James Realty (Tempe) per-building page; MLS listing cards in plain text with '$X / month', address, beds, baths, sqft, MLS#. Sample: 154 W 5th St #122 1BR/1BA 672sf $1,395/mo; #241 3BR/2BA 1403sf $2,500/mo; #211 $1,900/mo
- **Tempe Terrace Apartments** -> https://tempeterrace.com/ (property_site, custom static site). How: plain HTML table in page text: BEDROOM BATH ... MONTHLY PAYMENTS columns. Sample: 1BR/1BA 660sf $999; 2BR/2BA 928sf $1299
- **Grandes Cortes Apartments** -> https://www.grandescortesapts.com/ (property_site, Yardi RentCafe website). How: home page banner text: 'Studios as low as $899 / One Bedrooms as low as $1139, utilities included'. RentCafe-built site (/floorplans page shows Rent 'Call for pricing'). Sample: Studio as low as $899; 1BR as low as $1139
- **Moda Tempe** -> https://www.zendoor.com/our-properties/moda-tempe (manager_site, Zendoor (property manager site)). How: plain page text on Zendoor property page: 'Rent Range $1445 - $1845', 1-2BR, 650-900 sf, 20 units. Sample: 1-2BR 650-900sf $1445-$1845
- **The Modern Near ASU** -> https://www.zendoor.com/our-properties/the%20modern (manager_site, Zendoor (property manager site); own site themoderntempe.com has availability widget). How: plain page text on Zendoor property page: 'Rent Range $1225 - $1625', 2BR/1BA 810-860 sf. Property's own site themoderntempe.com shows 'No homes are open right now. Ask about our waitlist.'. Sample: 2BR/1BA 810-860sf $1225-$1625
- **The Commons On Lemon** -> https://www.weichert.com/AZ/Maricopa/Tempe/Commons_On_Lemon/for-rent/ (local_realtor, Weichert brokerage IDX page). How: Weichert Realtors (Courtney Valleywide, Tempe) building page lists 3 rental MLS listings with price/beds in plain text cards. Sample: 1215 E Lemon #234 2BR/2BA $1,550; #217 2BR/2BA $1,325; #105 2BR/2BA $1,595
- **525 Town Lake** -> https://www.525townlake.com/lease/ (local_realtor, WordPress (Downtown Tempe Lofts broker site)). How: plain page text on Lease page: 'Rentals can range from around $1,800 per month to $2,500 per month. Call 602.549.9000 for current pricing'; links to current rental listings. Sample: 2BR/2.5BA townhome-style $1,800-$2,500/mo range
- **North Shore** -> https://www.kennethjamesrealty.com/northshore-condos-for-rent/ (local_realtor, MLS IDX (Kenneth James Realty site)). How: Kenneth James Realty (Tempe) per-building page; MLS cards in plain text with '$X / month', address, beds/baths/sqft, MLS#. Sample: 945 E Playa Del Norte #3025 2BR/2BA 1094sf $1,795/mo; #3013 3BR $3,500/mo; #5020 $2,195/mo
- **Apache lofts** -> https://www.acoraam.com/apache-lofts (manager_site, AppFolio website (acoraam.com)). How: Acora Asset Management property page: 'Available Units' list of unit cards in plain text ('Unit 61 ... $895 / MONTH Studio 1 bath 450 sqft'), 10 units; same template as parkview-on-5th. Sample: Studio 450sf unit 61 $895/mo; 1BR/1BA unit 03 $995/mo

## Surprises / notes

- University Pointe family (8 buildings: University Pointe, Square, Gardens, Cortez Palms, Riviera Palms, George Ann, Lemon Grove, Suite 16) share universitypointe.com with zero prices; apply flows through a Rent Manager TWA sign-up (account needed).
- Zendoor (zendoor.com/our-properties/<slug>) is a manager site that shows 'Rent Range $X - $Y' as plain text: Echo Tempe, Moda Tempe, The Modern. Likely more Zendoor/Breneman buildings elsewhere on the roster.
- Kenneth James Realty (Tempe) has per-condo-community pages '/<name>-for-rent/' with MLS cards ('$X / month'): Hayden Square, North Shore. Guessed slugs for Chesapeake, Tides, El Adobe 404; use Google to find slugs. Weichert Realtors page covers Commons on Lemon.
- Acora Asset Management (acoraam.com/<slug>) AppFolio-style 'Available Units' cards: Apache Lofts has per-unit prices; Parkview on 5th had 0 units; Farmer Ave Lofts also Acora (own site is contact only).
- Grandes Cortes and Vue Nineteen 01 are Yardi RentCafe-built sites (/floorplans). Grandes Cortes shows 'as low as' prices only on home page banner.
- Del Sol: delsolapartments.com is a Scottsdale property, not 1200 E Spence; McKemy Homes at zendoor is 6105 S McKemy, not 112 S McKemy. Neither used.
- HOA-only sites: Villagio at Tempe, Scene One, University Shadows (not_a_rental). 250 Rio is a for-sale condo tower (Hines). Broadway Apartments (Mansermar) is subsidized disabled-adult housing.
- Dead/cert-error domains: elementtempenorth.com, commonsonlemon.com, valecondos.com, urbanrealtyaz.com, liveatatriumtempe.com, parkviewon5th.com, lyndonlaneapts.com, theresidencesonash.com, 250rio.com. Cert errors were not bypassed.
- Bot blocks (not solved): aimreservices.com (Roosevelt Place manager), bhhsaz.com Cloudflare. Google showed an unusual-traffic page after ~30 searches; switched to Bing.
- Camden Hayden: camdenliving.com page no longer exists (redirect to home); likely sold/rebranded.
