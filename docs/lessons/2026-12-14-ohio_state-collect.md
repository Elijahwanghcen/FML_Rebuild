# Ohio State (Columbus) collection, 2026-12-14 (data only, nothing pushed)

Work notes; the final numbers are at the end.

## Sources and what worked

- **OSU's own off-campus directory is not RentCollegePads.** `offcampus.osu.edu/myoffcampus/search-housing.aspx` (Off-Campus
  and Commuter Student Engagement) answers plain HTTP (no bot wall). The map view of page 1 (`&view=map`) carries every
  listing's marker (lat/lng, type, sector, property id: 917 rows, 569 locations); `?landlorddetail=<id>` lists each
  in-network owner's property ids (98 owners). Collector: `data/ohio_state/collect_osu_directory.py` (no Chrome needed).
  Lead list only (`ils_hosts: offcampus.osu.edu`). Most rows are single units in houses/doubles: Hometeam 176,
  Buckeye RE 149, Pella 115, KRG 73, Peak 67.
- `merge_candidates` drops every directory row titled with a bare street address (`fn_is_unit` returns True), so at OSU
  the directory would have contributed only named rows. `data/ohio_state/build_dir_cands.py` turns (a) the in-network
  owners that are buildings (Lark, Uncommon, StateHouse Varsity, ...) into `cand_ocp.json` and (b) street addresses
  where the directory lists 3+ apartment units (a small apartment building) into `cand_manual.json`.
- **Overture STAC 429.** With three campuses running, `stac.overturemaps.org` answered 429 for 10+ minutes.
  `overturemaps download --no-stac` over one union bbox worked at once (place 12 s, address 8 s, building 101 s).
  The per-area cache files `overture_<type>_<area>.geojsonseq` were then filled with the union file (core) and a
  one-newline placeholder per neighbourhood, so `discover_overture.py` ran without a download. Suggestion for the
  shared script: `--no-stac` fallback on 429.
- Google Places: `data/ohio_state/run_places.py` (OSU-only wrapper around `discover_places`): quadtree over the core
  plus only neighbourhoods reaching outside it, 4 main text queries per area, the 4 rare ones once. $6.79 for 687 places.
  Adding the Chambers Road area after the first merge brought it to $7.28 / 730 places.

## Roster review (PLAYBOOK Part 1 §5a)

- `select_roster`'s A/B cut was replaced by a hand review of **every** ranked row: `data/ohio_state/gen_resolutions.py`
  writes KEEP / ALIAS_TO / REJECT_PROPERTY_ROW / ADD with a reason per row, and `data/ohio_state/run_osu_roster.sh`
  re-runs select_roster → resolutions → roster_final (= ranked minus rejects) → apply_resolutions. Reason: the tier cut
  let in ~20 OSU residence halls and many PM single-house pages, and cut real named buildings far out.
- **OSU residence halls come typed `apartment`** (Google says "apartment complex" for Blackburn House, Morrill Tower,
  ...). The dorm rule in select_roster does not see them. Rejected by website (`housing.osu.edu`, `osu.edu/map`,
  `studentlife.osu.edu`). Playbook suggestion: treat a `housing.<univ>.edu` website as a university hall regardless of
  type.
- The reverse also happens: **8th and High** (private, 101 reviews, OSU directory owner) came typed `dorm` and was
  dropped before ranking; ADDed back.
- **No Greek-house filter in shared code**: Tau Epsilon Phi, Sigma Alpha Mu (and Evans Scholars house) rejected by hand.
- **Commercial brokerage pages pose as buildings** (`brownma.com/property/...`: sale listings incl. Galloway / Grove City
  properties, "Five-Property Portfolio"); `wagsrealestate.com` is mostly retail/office + small plexes. Rejected.
- PM address pages (Pella, GAS, Hometeam, Landis, 7rent): kept only when the footprint says ~8+ units and the address
  is in the University District (or the OSU directory lists 3+ apartment units there); house-scale ones rejected.
- Rebrands/duplicates: Verve Columbus → Lark (vervecolumbus.com redirects); Stadium View is 858 Kinnear (1821 Kenny is its
  office and Kenny Road Apartments' address); the directory's "Weinland Park" owner merged two Thrive buildings.

## Reddit

- Main ran one serial queue for all campuses (first attempt at 01:48 hit HTTP 429 for every query; restarted 06:22, OSU
  first, exit 0 at 07:21). Numbers: 48 searches (24 queries x r/OSU + r/Columbus), 0 zero-result searches, 2993 posts,
  140 threads with comments (r/Columbus 122, r/OSU 18). discover_reddit: 254 distinct names, 56 in 2+ threads, 32 new
  Places lookups (31 located).
- r/Columbus dominates the threads, so most Reddit-only names are city-wide (Dublin, Westerville, downtown, Easton).
  Reddit-only rows further than 3.5 km were rejected with that reason; 600 Goodale (r/OSU mention, 2.9 km) and One at the
  Peninsula (OSU directory + Reddit) kept. Suggestion: weight r/<campus> threads over city-sub threads in select_roster.
- enrich_site locked-website bug (fixed by ASU in shared code mid-run): 6 OSU metas with `no_website` + seed deleted and
  re-crawled.

## Enrichment gotchas

- **ADD rows have no `lat`/`lng`/`coord_method`**: `include_pinned`/`apply_resolutions` ADD rows carry only `pin_lat/lng`,
  so `build_json` dies with `KeyError: 'lat'`. OSU fix is local (`data/ohio_state/fill_add_rows.py`: footprint at the
  directory marker). Suggestion: give ADD rows the select_roster coordinate step in shared code.
- **A usage-limit pause mid-`enrich_amenities` leaves no amenities.json** (llm_failed results are not cached, which is
  right) but `build_json` then reports "with amenities: 0" without warning. Re-run after the limit resets.
- **`enrich_listings.py <slug> <subset roster>` overwrites listing_config.json with the subset** (merge keeps only locked
  entries). Re-detecting 74 buildings shrank the file from 82 to 1 config; restored by re-running on the full roster
  (cached). Never run it on a subset before configs are locked.
- No-site rule (§5a): 30 directory/Places rows had no own site and no manager page after resolve_website + PM-site crawl
  + one web search (only ILS rows): dropped with reason (incl. Heritage Apartments 416 Google reviews, Ravine Ridge,
  University Commons, 12 small directory-address buildings). Victorian Heritage is income-restricted: dropped.
- Google: walks + ratings for 156 buildings cost $4.35 (routes 155, details 126, text 30): campus total $12.75.

## Listing layouts (same columns as PLAYBOOK Part 2 §4 "Layouts seen, no adapter yet")

Built during the OSU run (new backend names only, opt-in by config; `aggregator/listing_adapters_extra.py` +
3 functions at the end of `listing_adapters.py`). Main can move these into the §4 catalog:

| Marker / where it shows | Where the data really is | How to read it | Seen on |
|---|---|---|---|
| Entrata 2026 "fp-card / inner-card-container" or "fp-row" template; `entrata_pp` gives blank names / no price / "Sold Out" | server-rendered cards (entratasnipit.<site> 200; rendered page when 403) | `entrata_fp_cards` | Uncommon Columbus + others in lc_patch_A |
| thrivecos.com community page | server-rendered `div.unit-card[data-floorplan-name]` | `thrive_unit_cards` | Grant Commons, 1460 Grant, Jeffrey Park buildings |
| RentPress WordPress plugin, one site for several communities | `#rentpress-app data-floorplans` JSON | `rentpress_json` + `params.property_name` | Langham, Fairfax, Essex (thegrandviewcollection.com) |
| G5 site; `g5_sniff` gets plans without prices | `POST inventory.g5marketingcloud.com/graphql` apartmentComplex(locationUrn) | `g5_graphql_floorplans` (rateDisplay / startingRate) | Green\|House |
| hand-built site, `li[data-plan-id][data-price]` | data attributes in the page | `data_plan_cards` | The Urban |
| old RentCafe FP_Detail tabs (`data-selenium-id Bed_n/Rent_n`) | rendered page (403 to plain HTTP) | `rentcafe_fp_detail` (+ `params.extra_urls`) | The Thurber (fragile: 1 of 3 test runs empty) |
| schema.org `FloorPlan` with its own `offers.price`; `jsonld_floorplans` drops the price | JSON-LD in the page | `jsonld_floorplan_offers` | The Canterbury, Kingsbury Plaza (harborgroupmanagement.com) |
| Duda-style "Name / 1 Bedroom / 1 Bathroom / 610 Sq Ft / $1425 / mo" lines | page text | `name_stack_cards` | Apartments on Edgehill |
| Pella Company (pellaco.com, Drupal): one node per unit | `/property-search?keys=<street>` teasers | `pella_search` (unit-priced) | 14 Pella addresses |
| RentEngine embed (`rentengine.io/c/<acct>?multifamilyPropertyIds=`), Vercel 429 to plain HTTP | rendered embed, one card per unit | `rentengine_rendered` | Chambers, East Village (Peak Property Group) |
| small sites printing "Bedrooms: 1 Bathroom: 1 Square Feet: 538 $1,320" or a rate table | page text | `text_regex` (pattern in the config) | Valencia on High, The Quinn, Colony House, Iuka Park Commons, 353 E 13th, OSU Gateway |

Still no adapter / no data:

| Marker / where it shows | Where the data really is | How to read it | Seen on |
|---|---|---|---|
| interactive CAPTCHA on every route (incl. real Chrome) | unknown | none (never solve a CAPTCHA); hand check only | The Deco |
| Entrata `entrata_pp` config with 0 priced rows | probably the 2026 card template | try `entrata_fp_cards` | The View on High, Lusso (auto configs) |
| StateHouse (statehousecolumbus.com) "Call for Pricing" on every plan | Entrata plans without rent | `entrata_pp` returns unpriced plans | StateHouse Norwich, Lane; Highline "No lease terms available" |

| Marker / where it shows | Where the data really is | How to read it | Seen on |
|---|---|---|---|
| Wood Companies WordPress property page (`woodcompanies.com/<slug>/`), RentPress fields `property_availability_matrix`, `unit_rent_effective` in the HTML, entity-escaped | several `"units":[...]` arrays (one per plan block) in the page, plain HTTP 200, no JS | `rentpress_embed` (html.unescape, union every units array by unit_code; whole-unit rent; label = `unit_type` "Diplomat - 310") | The Diplomat, The Dennison, Parkside on Pearl, Hubbard Park Place, Brunner Building (replaced the AppFolio 20-60 m radius match; same units) |

## Plan images

- Eye-check (52 contact sheets, 1033 distinct images, 103 buildings) found 89 bad images on 99 rows / 31 buildings:
  exterior photos 35 (Pella unit pages, Park Place on 7rent), interior photos 32, dead links 20 (Grandview Village,
  ucarecdn), placeholders 2. 76 of the bad rows came from "plan card on the saved page".
- **`plan_image_overrides.json` can only FILL a missing image, not clear one** (plan_images.py applies rules to rows without
  `layout_image_url` and needs a replacement `image`), and refresh attaches images with `fetch=False`, so `image_gate`
  never runs at refresh. OSU workaround (campus-local): `data/ohio_state/blank_bad_plan_images.py` clears the 99 rows in
  `out/units_*.json`; **re-run it after every refresh**. Suggestion: an override rule `{"match":..., "drop": true}` in
  shared code, and image_gate on refresh-attached images.

## Final numbers (2026-12-14)

- Buildings: 456 merged candidates -> 415 ranked -> **150 kept** (140 KEEP + 7 KEEP_UNIT_SOURCE incl. renamed, 2 ADD;
  6 aliases merged), 0 held, 257 rows dropped with reasons (house-scale 70, no own site 37, brokerage/plex 34, city-wide
  Reddit far 27, residence halls 21, small far 17, ...). Types: apartment 128, condo 13, student_housing 8 (pending
  Elijah), dorm 1 (Lumen on Ninth, private).
- Listing sources: 131 configs (130 locked, 1 unlocked: The Windsor), 0 saved-page configs, 0 rescues (0 frozen);
  19 without config (17 no public pricing, 1 blocked The Deco CAPTCHA, 1 Sonnenblick no rental page).
- Refresh twice (same day, both 131/131 ok): 1719 rows, 1252 priced, 121 buildings priced; plan images on 1214 rows /
  76 buildings after clearing 99 bad rows. Two refreshes agree row for row. Second-day refresh still to do.
- Photos: 122 buildings 3+ checked photos, 13 with 1-2, 15 none (all with §5e reasons in out/photos.json).
- Walks 150/150, Google ratings 121/150 (private/places_enrich.json).
- Google spend $12.75: searchNearby $2.66, searchText $5.74, routes_walk $0.78, details_rating $2.52,
  searchText_rating $1.05.
