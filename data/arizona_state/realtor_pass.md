# ASU (Tempe) local-realtor pass, 2026-12-14

Input: 37 buildings (26 ils_only, 11 not_found). Output: realtor_pass.json.

## Counts
- found_local_source: 10 (7 clean + Hayden Crossing, Camden Hayden, Tides at South; see round 2)
- local_source_no_current_listing: 1 (Silverwood)
- still_ils_only: 23 (includes Roosevelt Place, whose manager page is behind a bot wall)
- not_found: 3 (121 Townhomes, Decco 121, Amerine Family)

## Found
| Building | Source | Kind | Sample |
|---|---|---|---|
| Tempe Horizons | gerson.appfolio.com/listings (Gerson Realty & Mgmt) | manager_listings | 1117 E 8th #B2005 and #A2001, 2bd/2ba, $1,425 |
| Hermosa Place | gerson.appfolio.com/listings; KJR IDX | manager_listings | 510 W University #110 2/2 $1,495; #210 $1,395 |
| Greenhouse | Kenneth James Realty IDX | unit_listing | #325 1/1 $1,050; #170 1/1 $1,145; #246 2/2 $1,275 |
| The Vale | KJR IDX | unit_listing | 1111 W University #1010 2/2 $1,600; #2011 $1,750 (#2008 $5,500 outlier) |
| Worthington Place | KJR IDX | unit_listing | 616 S Hardy #118 2/2 $1,425; #214 $1,388 |
| Chesapeake | KJR IDX | unit_listing | 200 E Southern #157 2/2 $1,695; #376 1/1 $1,195; #142 2/2 $1,600 |
| Rialto | KJR IDX (matched by address only) | unit_listing | 1125 E Broadway #206 1/1 $1,300 |

Silverwood: Sundial Real Estate (AppFolio cards on sundialaz.com) manages it but lists no 1370 S Price unit today.

## Reusable local sources
1. Kenneth James Realty, https://www.kennethjamesrealty.com/tempe-condos-for-rent/ (Phoenix brokerage, Sierra Interactive IDX, 330 cards over 17 pages via ?pg=N). Rentals are the cards with "$X / month"; sale cards are mixed in. No building pages, subdivision text in the card. Detail pages show Last Updated, Date Available, listing office. Covered 6 of our buildings (Greenhouse, Vale, Worthington, Chesapeake, Hermosa, Tempe Horizons, Rialto). Reader: crawl pages, regex on "$N / month ... <address> ... N Beds N Baths N Sq.Ft. MLS# N", filter by our street addresses. Condo type only: /tempe-apartments-for-rent, /tempe-homes-for-rent are 404; /tempe-rental-properties actually shows sale homes. Borderline: multi-state IDX brokerage site, not a franchise portal; is_ils False.
2. Gerson Realty & Management Company, https://gerson.appfolio.com/listings (embedded on gersonrealty.com/tempe-homes-for-rent). AppFolio public listings, text cards (rent, sqft, bd/ba, address, availability). Manages units in Tempe Horizons, Hermosa Place; the listing office for many of the KJR cards. Current feed is rolling; filter on addresses. Best reader target (platform JSON-friendly).
3. Sundial Real Estate, https://www.sundialaz.com/ (AppFolio cards on homepage). Manages Silverwood (1370 S Price); currently nothing listed there. Watch for 1370 S Price.
4. Arizona Investment & Management (aimreservices.com) manages 604 Roosevelt Place; site gated by bot check, not read.
5. Leads not opened: padlab.co/tempe/the-vale (East Valley Urban / Padlab, Phoenix urban-condo specialist, page text did not render), urbanrealtyaz.com (Urban Realty, Vale and Orchidhouse; earlier cert errors), Nexus Property Management (64 E Broadway, Tempe), sunseekerrentals.com, propertyplususa.com.

## Rejected / notes
- Avail (avail.co), RentCafe, RentalSource, ShowMeTheRent, Movoto, ByOwner, HomeFinder, Zumper, RentHop treated as listing sites.
- Name variants found: Tides at South = Sono Tempe (4130 S Mill); McKemy Place = The Malibu; Urbana at Broadway = Campus Court / Great Community by ASU; Alegra = Alegre Park / LGL Capital on Lemon; Camden Hayden = Camden Tempe; Sakara Villas = The Brentwood (Rentable).
- Prices are from IDX cards on 2026-12-14 with no per-unit listing date except where noted (Tempe Horizons #2001: updated 2026-12-02, available 2026-09-10).

## Blockers
- Bing result lists truncated per page; did not use Google. AIM and some sites gated. Chrome fine. No CAPTCHA solved.

## Round 2 (2026-12-14)
New found:
- Tides at South = Sono Tempe, https://www.sonotempe.com/floorplans (own site, address 4130 S Mill matches, Yardi RentCafe widget; per-plan min-max rent ranges: studio $985-1,604, 1bd $982-1,712, 2bd/1ba $995-1,813, 2bd/2ba $1,045-1,925). community_page.
- Hayden Crossing, Nexus Property Management Tempe office, https://www.nexuspropertymanagement.com/arizona/tempe/vacancies (Propertyware): 2bd/1ba 800 sf $1,123.98 (Apts 104, 113, 201), $919.98 (Apt 213). IDENTITY FLAG: addresses 1923/1925 E Hayden Ln vs ours 1921; probably the same 13-unit complex, needs a human call.
- Camden Hayden, https://www.camdenliving.com/apartments/tempe-az/camden-tempe (owner's own page, not a realtor): 1bd from $1,489 (A1 East 696 sf), $1,519, $1,709 (A5.2 West). IDENTITY FLAG: page says 600 E Curry Rd, ours 800 E Curry.
- The Vale additionally: Nexus lists Unit 3014, 3bd/2.5ba, $2,910. Padlab page for The Vale says no homes listed now.
- Tempe Horizons: Gerson feed has 3 units (#B2005, #A2001, #A1003, all $1,425).
No own priced site found for The Malibu (McKemy Place), Campus Court (Urbana), Alegre Park (Alegra).
Full scans: Kenneth James condo-rent feed (17 pages, 149 rentals) has no other of our addresses or names; Gerson (28 cards): only 1117 E 8th and 510 W University; Sundial (24 cards): none of ours (720 S Roosevelt only, not ours); Property Plus USA (12 cards): none (1228 S McKemy is a different address). Sunseeker's rentals page shows no listings (requirements only). urbanrealtyaz.com does not load (not bypassed).
Reusable additions: Nexus Property Management Tempe office (vacancies page, Propertyware, 15 listings, covers Vale and Hayden Crossing); sonotempe.com pattern (G5 site with Yardi RentCafe widget).
