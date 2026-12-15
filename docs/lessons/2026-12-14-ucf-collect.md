# UCF (Orlando main campus) collection, 2026-12-14 (data only, nothing pushed)

Work notes; final numbers at the end (filled in when the run finished).

## Sources and what worked

- **Campus directory `ucf.offcampuspartners.com` (CoStar OCP).** Lead list only (`is_ils`). Server-rendered pages carry
  `#ocp-state` JSON (body escaped `&q; &s; &l; &g; &a;`), 40 placards a page, but `/housing/page-N` past ~19 answers
  "Gone. Redirect". Two routes past the cap:
  1. partition by neighbourhood / campus URLs (`/housing/neighborhood-UCF+Area_mbqq7zl`, `East+Orlando_y0yxn8t`,
     `Oviedo_f3vjvtv`, `Waterford|Avalon_9hzhe04`, `Winter+Park_lrwbxcd`, `Conway_kjvjmnb`,
     `/housing/campus-UCF+Main+Campus_2vmg63c`) -> 664 rows;
  2. **better:** the BFF JSON `/bff/listing/search/combined?url=%2Fhousing%2Fpage-N&v=4&seed=9627&pins=0&locale=en`
     is NOT capped: pages 1-33 gave 1317 of 1327 listings (page 34 empty). Same placard fields (name, geography,
     floorPlanSummary.hasPerBedPricing, isSublet). Run inside Chrome (Akamai), async IIFE with a progress var (CDP
     evaluate times out at 45 s), then `window.name` -> navigate to `http://127.0.0.1:<port>/` -> same-origin fetch of
     chunks to `recv_local.py`. A cross-origin fetch from the https page to the http receiver hangs the renderer
     (private-network block) and wedges the one-threaded receiver: restart it.
  The 653 extra BFF rows were almost all single houses / condo units 9-20 km out: no new communities. Directory exhausted.
- **Campus-made lists (best alias source):** UCF Parking off-campus shuttle routes (parking.ucf.edu/transportation/
  off-campus: 10 routes, 25 complexes) and the Orange County "Student Housing List" PDF. Old names on Reddit
  (Pegasus Landing = Knights Circle, The Marquee/Sterling University = The Aves @ Twelve 100, University House/UHouse
  = Lark, The Edge = The Verge, The Gatherings = The Quad, Village at Alafaya Club = Mercury 3100, Arbor/Jefferson
  Arbour = The Place at Alafaya) only resolve with these.
- **Google Places text search near UCF wastes calls:** "apartments" / "condominiums" queries came back with ~350
  subpremise unit addresses (Pasteur Dr / Solon Dr condo units). Nearby search with residential types did the real
  work. Suggestion for `discover_places`: drop results whose `types` include `subpremise` before they count against
  the per-area page budget.
- **Three Places passes** (core + 8 nbhds, then +4, then +3) were needed: the first pass only found ~178 residential
  places; Winter Park, Goldenrod, Avalon and Valencia East complexes came only with their own neighbourhood circles.

## Roster

- `select_roster` cut (A+B / top 150) replaced by `roster_ranked.json` -> `roster_final.json`, then a hand
  `resolutions.json` over every ranked row (reason per row).
- `apply_resolutions.py` ignores `building_type` and `property_address`-as-address. Campus-local fix:
  `data/ucf/building_types.json` + `data/ucf/fix_types.py roster_enrich.json roster_final.json` after
  apply_resolutions (student_housing list from own sites / shuttle list / county list; merge_candidates' `kind_of`
  had marked a dozen leasing communities "condo"). Suggestion: let apply_resolutions copy `building_type` and an
  `address` override.
- `campus_completeness.py` reported every reference name as `ranked_below_cut` (exact-name matcher). A fuzzy check
  (token_set ratio >= 80 on canonical + aliases) found the real misses. Suggestion: fuzzy + alias match there.
- On-campus / UCF-owned rows rejected: Towers 1/3/4, Knights Plaza, Ferrell Commons, Nike/Hercules/Neptune, Lake
  Claire. NorthView (UCF-managed, off campus) and Knights Circle / Pointe at Central (UCF-affiliated) are kept:
  they are leased to students off the main campus land.

## Walk geofence

Gemini Blvd ring road = academic core (UCF master plan). `campus_geofence.py --streets` does not fit a ring, so the
15 polygon points are the outermost OSM Gemini Blvd nodes every 22.5 deg around the centre (Gemini North's west arm
toward Alafaya left out). Ring nodes stay within 97 m of the edges. Research Park, Rosen, Downtown, Lake Nona excluded.
Suggestion for `campus_geofence.py`: a `--ring <way name>` mode for loop-road campuses.

## Reddit

r/ucf 18 queries x 100 posts. r/orlando 4 queries first returned 0 (429); the coordinator's serial queue reran them
(exit 0, 08:40) -> 1342 posts, 171 threads fetched, 132 with comments (39 low-ranked stay empty). discover_reddit:
138 names, 58 in >=2 threads, 26 lookups, 12 located. Reddit names that only resolve by alias: The Hub (Hub On Campus),
The Villages (Village at Science Drive, "same company as Plaza"), The Nine / Nine at Central (The 9), Waterford Landings.

## Enrichment / listing sources

- `enrich_site` bug (fixed by ASU 12-14): website_locked buildings were never fetched. Re-run after deleting
  `meta.json` with status no_website + seed.
- `building_named_url` seed rule picked the WRONG building: Accolade East's seed became the Accolade West contact page
  (URL path names "accolade collegiate village"). Its listing config then scraped West's plans as East's. Fix: pin
  `website_url` in resolutions. Suggestion: the rule should require the other building's name tokens NOT to match a
  sibling roster row better.
- `enrich_amenities` silently left 74 of 123 buildings without amenities.json when the LLM hit the usage limit;
  `build_json` then reported "with amenities: 48 (median 0)". Re-run fixed it (123, median 21). Check that count.
- American Campus: the property page has no feed id; `/floor-plans` carries `/api/lightning/floorplans/<id>` (UCF: Plaza
  526, Crest 521, Village at Science Drive 522, Mercury 3100 950). Detection saw only the generic orlando page.
- Many Entrata sites hide prices ("Call For Pricing") but their own `*.prospectportal.com/.../student/` portal prices
  per bed: entrata_pp on the portal (Knights Circle, Current, Palma, Pointe at Central, The Verge, The 9, VERVE).
- RentCafe: `rentcafe_ysi` returned no_rows on 10 sites, `rentcafe_cards` on `/floorplans` worked for all 10 (rows carry
  `base_rent`, mapped to price_min by convert()).
- Knock: detect() passes the hex community id, `knock_doorway` needs the numeric property id
  (`doorway-api.knockrentals.com/v1/property/community/<hex>` -> property.id). 3 sites fixed by hand.
- Adapter gaps found (shared code not edited; suggestions):
  - g5_sniff reads `priceType == 'min_rent'`; G5 GraphQL now sends `rate` / `total_rent` / `startingRate`
    (6 sites run on a 3-card text_plan_live render workaround, partial).
  - Entrata `.fee-transparency-text` card layout (`li.fp-group-item`): entrata_pp misses the rent (Phoenix, Advenir
    Polos East, Liv at Winter Park, Calibre Bend).
  - UDR inline `floorPlans` JSON (Ashton at Waterford Lakes, Alafaya Woods).
  - ZRS cards `data-min-price` (Villa Valencia), SecureCafe floorplans.aspx 403 (Summerlin), McKinley `_serverFn`
    (Indigo), ResMan portal rent without `$` (Vista at Winter Park), AIR "Starting at" cards (The Blake),
    Webflow "Rates as low as" (Arden Villas), ion_wp single-rate rows (Lark: 4BR only), rates only in a PDF
    (University Apartments), `wp_entrata_json` termrent format (Current; portal works).
  - UCF Housing rates page (NorthView, housing.ucf.edu/rates/) is tabbed tables, not `<Name> Rates` headings:
    university_rates finds nothing. NorthView has no config (semester per-person rates are public).
- Photos: contact sheets (data/ucf/photo_sheets.py) + eye check removed 56 of 584 auto picks (24 stock people,
  16 duplicates, 11 logos/banners). Entrata template image `pp_template_slots/navigation_amenities.jpg` is not a
  property photo. ZRS image server folders mix properties. Headless render got past 403 on Aperture, CODA, Calibre.

## Final numbers (2026-12-14)

- Discovery: OCP directory 664 (partitions) + 1317 (BFF) rows; Google Places 1534 places (3 passes); Overture; PM sites
  246; Reddit 12 located. merge: 434 records -> 279 buildings, 239 in scope; ranked 247.
- Roster: **134 kept** (35 student_housing, 96 apartment, 3 condo); **113 dropped** (94 rejected with reasons: personal
  pins/houses 16, out of range 11, on-campus UCF halls 10, unit pins 7, home builders 4, senior/public/restricted,
  commercial, HOAs; 12 aliased, 7 duplicate rows); 0 identity holds; 38 coord_review (7 pin_unverified) for the
  map-team pin check before publish. Target 150 not reached: OCP directory exhausted (1317/1327), three Places
  passes, every Reddit name >= 2 threads resolved.
- Listing configs: 126 of 134 buildings. **109 locked live** (`ucf_live_verified_2026-12-14`), 11 no_public_pricing
  (condos x4, Riverwind/River Park/The Park/Golden Oaks/Flats at Avalon Park show no rents, Hudson at East + The Place
  at Alafaya site down/none), 6 live but unpriced (adapter gaps), 8 without config (adapter missing: Ashton, Alafaya
  Woods, Villa Valencia, Summerlin, Indigo, Advenir Polos East, University Apartments; NorthView rates page).
  0 saved-page configs, 0 rescues (nothing frozen).
- Refresh: 3 full runs + 1 retry + 1 patch. Last two full runs identical: 2015 rows / 1856 priced (+2 buildings
  patched after -> 2025 rows, 1866 priced, 1691 with plan image, 109 buildings priced). Both on the same day (not two
  days apart).
- Plan images: eye-checked 103 buildings: 9 bad (5 photos, 3 placeholders, 1 promo) in data/ucf/plan_check/bad.json,
  10 dead (Trailside 8, Knights Landing 2), 21 SVG (valid), 3 need URL-encoding (Promenade at Aloma).
- Photos: 127 buildings with 3+ eye-checked photos (most 5), 7 with none: 4 condos/no site (Hunters Reserve, Waterford
  Landing, Windmill Point, Royal Vista Townhomes), Hudson at East (site dead), The Place at Alafaya (no own site),
  University Apartments (site has one 118x156 image).
- Walks 134/134, Google ratings 133/134 (Valencia Isle no match). Google spend $16.15 of $25.

## Playbook suggestions

1. `discover_places`: skip `subpremise` results; they burned ~$3 here.
2. `campus_geofence.py --ring <way>` for loop-road campuses.
3. `campus_completeness.py`: fuzzy + alias matching.
4. `apply_resolutions`: honour `building_type` and an `address` override.
5. `enrich_site` `building_named_url`: don't pick a URL that names a sibling roster building.
6. `detect()`: Knock hex -> numeric id lookup; ACC `/floor-plans` probe; prefer `rentcafe_cards` when ysi is empty;
   look for the Entrata `*.prospectportal.com` portal when the site says "Call For Pricing".
7. `build_json` QC: warn when amenities.json is missing for crawled buildings (LLM usage-limit gaps).
8. A plan-image blocklist file (bad images by URL) read by attach_images, so eye-check results stick.
