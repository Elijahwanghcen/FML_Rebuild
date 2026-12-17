# Queued: do after the ASU / UCF / Ohio State collect runs finish (Elijah, 2026-12-14)

Shared-code work held back so it doesn't change `aggregator/` under agents that are still running.
Start only when all three campus agents have finished. Then add the ASU and OSU adapter gaps from their lesson files,
build the adapters, re-run `refresh_listings.py` for every campus they touch, and confirm UT and A&M rows don't change.

The layouts themselves (markers, where the data is, how to read it) are documented in
`docs/PLAYBOOK.md (Part 2)` §4, "Layouts seen, no adapter yet". Move each row into the extractor catalog when it is built.

## 1. Missing listing adapters: UCF list, 7 site layouts (`data/ucf/stage2_adapter_missing.json` has the evidence) - DONE 2026-12-14

All seven buildings are locked and priced (checked 2026-12-15): Ashton at Waterford Lakes and Alafaya Woods
`udr_floorplans`, Villa Valencia `zrs_fp_cards`, Summerlin `rentcafe_fp_detail`, Advenir at Polo's East and University
Apartments `text_rows`, Indigo Winter Park `text_rows` (one advertised row only: its `_serverFn` plan feed is still not
read). The "Also from UCF" adapter notes below are still open.

| Layout | UCF buildings | Note from the UCF run |
|---|---|---|
| UDR inline JSON (`"floorPlans":[...]` + JSON-LD offers) | ashton-at-waterford-lakes, alafaya-woods | plain HTTP 200 |
| ZRS / Yardi CMS cards (`div[data-fp][data-min-price]`) | villa-valencia-apartments | plain HTTP 200. DONE 2026-12-14: `zrs_fp_cards`, locked (see 1c) |
| SecureCafe onlineleasing floorplans.aspx (403 to plain HTTP) | summerlin-at-winter-park | own WP site has no prices |
| McKinley `_serverFn` XHR (Gatsby/TanStack) | indigo-winter-park-apartments | plans load client-side |
| Entrata `li.fp-group-item .fee-transparency-text` (variant for `entrata_pp`) | advenir-at-polos-east | Cloudflare; headed retry passes |
| Rates only in the property's PDF | university-apartments | |

Also from UCF:
- `university_rates` can't read UCF's tabbed rate tables (NorthView).
- `g5_sniff` misses the newer G5 price fields: 6 sites are only partly priced.
- `ion_wp` reads only the 4BR rows (Lark).
- Six buildings have a live config but no prices; they need the same fixes (Phoenix, Arden Villas, Liv at Winter Park,
  The Blake, Vista at Winter Park, Boardwalk).
- The details are in `docs/lessons/2026-12-14-ucf-collect.md`.

## 1b. Plans without prices: still capture the layouts (Elijah, 2026-12-14) - DONE 2026-12-14

**Done:** backend `plan_gallery` in `aggregator/layout_only.py` (registered at the end of `listing_adapters.py`) plus the
`params.unpriced_label` hook in `listing_post.apply_row_policy`; `convert()` keeps a row's own `price_label` when it has no
price. Wilson Place now has 12 named plans with images. 48 buildings surveyed (`data/<campus>/layout_only_survey.json`),
24 captured and locked (ASU 11, UCF 3, OSU 10), every image checked by eye. Picked up by the next `refresh_listings.py`.


Wilson Place (OSU, wilsonplaceapartments.com, TheGem WordPress theme) shows no rents but has 12 named plans with images, grouped
under bed/bath tabs (`#2BED2BATH` Adams, Lincoln, Madison, Monroe, Pierce, Washington, Washington ADA; `#3BED2BATH` Buchanan,
Wilson; `#3BED3BATH` Kennedy, Roosevelt, Taft). Images are `WP-floor-plans_<name>_72-thegem-post-thumb-small.jpeg`; the full size is
`...-thegem-gallery-fullwidth.jpeg`. We store 3 generic rows ("2 bed / 2 bath") with no names and no images, because
`text_plan_live` read only the tab headings. Fix: a reader that emits one row per named plan with its image, beds and baths
from the tab, and price null. Then check the other "plans but no prices" buildings (View on High, Blume, Ravine Flats,
StateHouse, ...) for the same gap.

## 1c. Second-pass priced sources, 33 buildings (ASU 11, UCF 17, OSU 5) - DONE 2026-12-14

From `data/<campus>/pricing_second_pass.json` (verdict `found_priced_source`). New opt-in backends at the end of
`aggregator/listing_adapters_extra.py`: `text_rows`, `sierra_idx_listings`, `weichert_listings`, `realtor_unit_pages`,
`udr_floorplans`, `resman_portal`, `rates_table_rows`, `krg_units`, `zrs_fp_cards`; reused `appfolio_smart`, `entrata_fp_cards`,
`rentcafe_fp_detail`. Each pin verified live with `locked_scrape.scrape_property` (`locked_from:
<campus>_second_pass_verified_2026-12-14`), `floorplans_url` + `listing_note` in `resolutions.json`. Layouts are in
PLAYBOOK Part 2 §4. Picked up by the next `refresh_listings.py` of each campus (not run here). Riverwind is a locator source
(`source_type: local_apartment_locator`): pull it if locators are ruled out. NorthView rows are per semester.

- [x] ASU 525 Town Lake (`525-town-lake`): `text_rows`, 1/1 rows priced, advertised range; locked
- [x] ASU Apache lofts (`apache-lofts`): `appfolio_smart`, 10/10 rows priced, plan/unit rent; locked
- [x] ASU Echo Tempe (`echo-tempe`): `text_rows`, 1/1 rows priced, advertised range; locked
- [x] ASU Grandes Cortes Apartments (`grandes-cortes-apartments`): `text_rows`, 2/2 rows priced, advertised from; locked
- [x] ASU Hayden Square Condos (`hayden-square-condos`): `sierra_idx_listings`, 5/5 rows priced, listed unit; locked
- [x] ASU Moda Tempe (`moda-tempe`): `text_rows`, 1/1 rows priced, advertised range; locked
- [x] ASU North Shore (`north-shore`): `sierra_idx_listings`, 4/4 rows priced, listed unit; locked
- [x] ASU Tempe Terrace Apartments (`tempe-terrace-apartments`): `text_rows`, 2/2 rows priced, plan/unit rent; locked
- [x] ASU The Cleo Tempe (`the-cleo-tempe`): `text_rows`, 2/8 rows priced, plan/unit rent; locked
- [x] ASU The Commons On Lemon (`the-commons-on-lemon`): `weichert_listings`, 3/3 rows priced, listed unit; locked
- [x] ASU The Modern Near ASU (`the-modern-near-asu`): `text_rows`, 1/1 rows priced, advertised range; locked
- [x] UCF Advenir at Polos East (`advenir-at-polos-east`): `text_rows`, 4/4 rows priced, plan/unit rent; locked
- [x] UCF Alafaya Woods (`alafaya-woods`): `udr_floorplans`, 9/9 rows priced, plan/unit rent; locked
- [x] UCF Arden Villas (`arden-villas`): `text_rows`, 8/8 rows priced, plan/unit rent; locked
- [x] UCF Ashton at Waterford Lakes (`ashton-at-waterford-lakes`): `udr_floorplans`, 16/16 rows priced, plan/unit rent; locked
- [x] UCF Boardwalk at Alafaya Trail (`boardwalk-at-alafaya-trail`): `text_rows`, 1/1 rows priced, advertised from; locked
- [x] UCF Indigo Winter Park Apartments (`indigo-winter-park-apartments`): `text_rows`, 1/1 rows priced, plan/unit rent; locked
- [x] UCF Liv at Winter Park Apartment Homes (`liv-at-winter-park-apartment-homes`): `entrata_fp_cards`, 6/6 rows priced, plan/unit rent; locked
- [x] UCF NorthView (`northview`): `rates_table_rows`, 3/3 rows priced, per semester; locked
- [x] UCF Riverwind At Alafaya Trail (`riverwind-at-alafaya-trail`): `text_rows`, 2/2 rows priced, plan/unit rent; locked
- [x] UCF Royal Vista Townhomes (`royal-vista-townhomes`): `realtor_unit_pages`, 1/1 rows priced, listed unit; locked
- [x] UCF Summerlin at Winter Park (`summerlin-at-winter-park`): `rentcafe_fp_detail`, 3/3 rows priced, plan/unit rent; locked
- [x] UCF The Blake (`the-blake`): `text_rows`, 6/6 rows priced, plan/unit rent; locked
- [x] UCF The Phoenix Orlando (`the-phoenix-orlando`): `entrata_fp_cards`, 4/4 rows priced, plan/unit rent; locked
- [x] UCF The Vista at Winter Park (`the-vista-at-winter-park`): `resman_portal`, 11/11 rows priced, plan/unit rent; locked
- [x] UCF Waterford Landing Condominium (`waterford-landing-condominium`): `realtor_unit_pages`, 1/1 rows priced, listed unit; locked
- [x] UCF Windmill Point (`windmill-point`): `realtor_unit_pages`, 1/1 rows priced, listed unit; locked
- [x] UCF Villa Valencia Apartments (`villa-valencia-apartments`): `zrs_fp_cards`, 5/8 rows priced, plan rent (base + total with fees; 3 plans Call for pricing); locked. Added on main's request (second pass said no prices)
- [x] OSU Colony Club Apartments (`colony-club-apartments`): `text_rows`, 3/3 rows priced, advertised range; locked
- [x] OSU Kenny Road Apartments (`kenny-road-apartments`): `text_rows`, 1/1 rows priced, advertised range; locked
- [x] OSU Riverview Plaza (`riverview-plaza`): `text_rows`, 1/1 rows priced, advertised from; locked
- [x] OSU Sonnenblick Apartments (`sonnenblick-apartments`): `krg_units`, 6/6 rows priced, listed unit; locked
- [x] OSU Stadium View Apartments (`stadium-view-apartments`): `text_rows`, 1/1 rows priced, advertised range; locked

### 1c (continued). Realtor-pass priced sources, 12 buildings (ASU 10, UCF 1, OSU 1) - DONE 2026-12-14

From `data/<campus>/realtor_pass.json` (verdict `found_local_source`; Hudson at East from its own-site SightMap). New opt-in
backends at the end of `aggregator/listing_adapters_extra.py`: `sierra_idx_feed`, `appfolio_units`, `propertyware_listings`,
`sevenrent_units`, `combined_listings`, `camden_next`; reused `text_rows`, `sightmap`. Pins `locked_from:
<campus>_realtor_pass_verified_2026-12-14`, `floorplans_url` + `listing_note` in `resolutions.json`, merged into
`out/units_2026-12-14.json` with `refresh_listings.py --only ... --patch`. Hayden Crossing, Camden Hayden and Hudson at East:
identity approved by Elijah 2026-12-14 (address differences in the notes; roster addresses unchanged).

- [x] ASU Tempe Horizons (`tempe-horizons`): `appfolio_units` (Gerson), 3/3 rows priced, listed unit; locked
- [x] ASU Hermosa Place Condominiums (`hermosa-place-condominiums`): `combined_listings` (Gerson + Kenneth James feed), 2/2 rows priced, listed unit; locked
- [x] ASU Greenhouse Apartments (`greenhouse-apartments`): `sierra_idx_feed`, 3/3 rows priced, listed unit; locked
- [x] ASU The Vale Condos (`the-vale-condos`): `combined_listings` (Kenneth James feed + Nexus Propertyware), 3/3 rows priced, listed unit; #2008 $5,500 furnished short-stay dropped (`max_rent` 4000); locked
- [x] ASU Worthington Place (`worthington-place`): `sierra_idx_feed`, 2/2 rows priced, listed unit; locked
- [x] ASU Chesapeake Condominiums (`chesapeake-condominiums`): `sierra_idx_feed`, 3/3 rows priced, listed unit; locked
- [x] ASU Rialto Apartments (`rialto-apartments`): `sierra_idx_feed`, 1/1 rows priced, listed unit; locked
- [x] ASU Tides at South = Sono Tempe (`tides-at-south`): `text_rows` (`fetch: auto`, RentCafe 403s), 6/6 rows priced, advertised range; locked
- [x] ASU Hayden Crossing Apartments (`hayden-crossing-apartments`): `propertyware_listings` (Nexus, 1923/1925 vs roster 1921), 4/4 rows priced, listed unit; locked
- [x] ASU Camden Hayden -> Camden Tempe (`camden-hayden-apartments`): `camden_next`, 13/13 rows priced, plan rent (base + total); locked. Same feed as `camden-tempe-apartments` (600 E Curry): possible duplicate, decide which row keeps it
- [x] UCF Hudson at East = East at Innovation (`hudson-at-east`): `sightmap` (embed 8xvr5mkmwjk), 59/66 rows priced, unit rent (base + total); locked
- [x] OSU Park Place Apartments - Weinland Park (`park-place-apartments-weinland-park`): `sevenrent_units`, 10/10 rows priced, listed unit (9 Leased with next available date); locked. Real address 90 E 8th Ave; roster 354 E 11th is Grant Commons


### 1c (continued). Third-pass sources, 8 buildings (ASU 4, UCF 1, OSU 3) - DONE 2026-12-14

From `data/<campus>/third_pass.json`. New opt-in backends: `mri_prospectconnect` (end of `listing_adapters_extra.py`),
`pdf_plan_links` (end of `layout_only.py`); `text_rows` gained `pdf_link` + `fetch: pdf_text`; `refresh_listings.py` honors the
pin flag `no_page_images`. Reused `appfolio_units`, `plan_gallery`. Pins `locked_from: <campus>_third_pass_verified_2026-12-14`,
`floorplans_url` + `listing_note` in `resolutions.json`, merged with `refresh_listings.py --only ... --patch`. 3 UT + 3 A&M
locked pins give identical rows before/after. Catalog rows in PLAYBOOK Part 2 §4.

- [x] ASU Tempe Palms Apartments (`tempe-palms-apartments`): `text_rows` on `tempepalmsaz.com/items`, 2/2 rows priced, plan rent per unit (1BR $1,300, 2BR $1,650), all utilities included (in the note); `no_page_images`; locked
- [x] ASU The Ivy Apartments (`the-ivy-apartments`): `appfolio_units` (Sundial, `1116 E Lemon St`), 2/2 rows priced, listed unit; locked
- [x] ASU Roosevelt Park Apartments (`roosevelt-park-apartments`): `mri_prospectconnect` (Clerel, community 210), 4/4 rows priced + 4 plan images, advertised range (3) / base (1), all waitlist; sqft 487/860 hand-read from the images; locked. Third pass had it as layouts-only: the rent appears only after the search POST
- [x] ASU Del Toro Apartments (`del-toro-apartments`): `text_rows` on Golden Resources `id1.html`, 1 row (2BR/1BA 800 sf), "Call for pricing", no image on the site; `no_page_images`; locked
- [x] UCF University Apartments (`university-apartments`): `text_rows` + `pdf_link` "Application Package (PDF)" + `pdf_text`, 4/4 rows priced, advertised from (1BR 650 sf $1,449 / $1,499 upgraded, 2BR 900 sf $1,549 / $1,599); undated PDF (Last-Modified 2025-05-07) said in the note; `no_page_images`; locked
- [x] OSU Royal Neil Apartments (`royal-neil-apartments`): `pdf_plan_links` (Skilken Neil-A..D.pdf), 4 rows 1BR/1BA 515/545/565/620 sf, "Call for pricing", no image file online (PDF URL in availability; D5 upload left to a person); locked
- [x] OSU Park Royal Apartments (`park-royal-apartments`): `pdf_plan_links` (Skilken Park-1..3.pdf), 3 rows 1BR/1BA (PDFs print no sqft), "Call for pricing", no image file online; locked
- [x] OSU Battery B (`battery-b`): `plan_gallery` on `livebatteryb.com/floorplans/`, 2 rows + 2 plan images (Pullman 645 sf, L Shape 655 sf), "Call for pricing"; locked
- [ ] ASU Sakara Villas at Tempe (`sakara-villas-at-tempe`): NOT locked, waiting on Elijah (Sundial brands 910 E Lemon St "The Brentwood Apartments"). Pin ready in `data/arizona_state/third_pass_pending_pins.json`: `appfolio_units` `910 E Lemon St`, 5/5 rows priced, listed unit
- [ ] ASU Decco 121 / Broadway 121 (`decco-121`): NOT locked, waiting on Elijah (TenantCloud listing at 123 E Broadway Rd, roster 121). Pin ready in `data/arizona_state/third_pass_pending_pins.json`: `text_rows` `fetch: render` on the AZ Leasing TenantCloud map search, 1/1 rows priced, listed unit
- [ ] UCF The Flats at Avalon Park (`the-flats-at-avalon-park`): NOT locked, waiting on Elijah (Razz sites at 3855 Avalon Park E Blvd, roster 12001 Avalon Lake Dr, ~9-10 mi from UCF). Pin ready in `data/ucf/third_pass_pending_pins.json`: `combined_listings` of two `text_rows` `fetch: render` (TC1 + TC2), 6/6 rows priced, listed unit

## 2. ASU / OSU adapter gaps

Add these here when those runs finish.
- OSU The Deco: `realpage_oll` on the Loft Living OLL page (Elijah's link), 11 plans priced + layout images, locked 2026-12-14.

## 3. Held buildings and open decisions (2026-12-15)

**30 buildings held** (`publish_hold` in each campus's `resolutions.json`; kept and refreshed, not published): ASU 25,
UCF 1 (Hunters Reserve), OSU 4 (Station 324, Aston Place, The Jerome, The View on Fifth). The reason, and any fix to make
later, is in each note. List them with:
`python3 -c "import json;[print(b['objectID'],'|',b['publish_hold']) for b in json.load(open('data/<campus>/out/buildings.json')) if b.get('publish_hold')]"`

Fixes recorded in the holds, to do when a building is revisited:
- Alegra → rename Alegre Park; The Atrium → address 1835 E Don Carlos Ave; Parque Villa → city Tempe 85282.
- Silverwood, The Rockford (Sundial) and Farmer Avenue Lofts (Acora): point their pins at the manager's AppFolio feed
  (`appfolio_units` with the street address), so they price themselves when a unit lists.
- Venture on Wilson: sold; its old AppFolio pin fails every refresh. Switch it off until the new owner has a site.

Still open from the 2026-12-14 runs (Elijah):
- Locator policy: DECIDED 2026-12-15 (Elijah). Local locators count, but only as the last fallback for a building with
  no site of its own. Riverwind has its own site, so its 407apartments pin is reviewed in the postmortem-fixes build.
- OSU `student_housing` type for Luxe Belle, Altitude, Wilson Place, Lark, Griff, View on High, Blume, Rambler.
- UCF identity: Collegiate Village Inn, The Villages, Flats vs Parkside Avalon; ASU: Samuel, Yugo Terrace vs Villas.
- Stadium View (OSU) address → 858 Kinnear Rd; Metal Works (sister of The Jeffrey) not in the roster; Park Place
  Weinland's roster address (354 E 11th Ave is Grant Commons; the building is 90 E 8th Ave).
- Code fixes from the postmortem: range fallback in `extract()`, follow one hop, evidence for `no_public_pricing`,
  own-domain preference, the layout QC flag.
- `out/units.json` per campus is the build-phase file; the current rows are in `out/units_2026-12-14.json`.
