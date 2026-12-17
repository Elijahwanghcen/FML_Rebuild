# Purdue (West Lafayette) collection, 2026-12-15

Campus slug `purdue`. Data only: nothing pushed, no RMR writes. Open: Reddit corpus, second refresh on another day.

## Numbers

- 427 ranked rows reviewed by hand; 273 buildings in the roster (248 apartment, 25 student housing). 136 rows rejected (32 Lafayette complexes over
  4.5 km and not in the directory, 11 run or master-leased by University Residences, 10 co-op houses, senior living, unit ads, personal pins),
  9 aliased.
- 264 locked listing configs, 264 ok on the last refresh, 2,314 rows (1,508 priced: 1,140 per unit, 368 per bed).
- 246 buildings priced, 7 layouts only, 20 held (`holds.json`).
- Plan images: 1,531 rows in 137 buildings.
- Photos: 216 buildings with 3+, 33 with 1-2, 24 with none (`photo_reasons.json`). Amenities: 253 buildings, median 8.
- Walks 273/273. Ratings: 129 kept, 14 rejected by eye.
- Unpriced passes: second pass 27 rows (8 not found, 11 source locked but empty today, 7 layouts only, 1 blocked); realtor pass 9 (8 not found);
  third pass 10 (2 merge candidates).
- Google spend $16.69: searchNearby 127 / $4.45, searchText 103 / $3.61, details 150 / $3.00, rating search 123 / $4.31, walks 266 / $1.33.

## Campus config

Geofence: W Stadium Ave (N), Northwestern Ave (NE), Grant St (E), Harrison St (S), Martin Jischke Dr (W): every general classroom building is
inside; athletics, residence halls, Discovery Park, airport and Research Park are outside. Two cities: West Lafayette and Lafayette.

## Lessons

- **A rating match needs an eye check, stored place ids included.** 14 of 143 ratings belonged to something else: a cinema
  ("GQT Wabash Landing 9", 1,468 ratings, on The Landing), seven managers or their offices, a neighbourhood, sister buildings. Most came from the
  roster's own `place_id`, because discovery merged an office or shop pin at the same street address. `fix_ratings.py` keeps the old value as `rejected_match`.
- **Read the rejected names too.** "BW Parks Property Management" at 1123 Main St was a manager that the crawl had missed
  (bwparks.com). It gave the source for that building and one new building (835 Main).
- **Compare every pin with every independent source.** Four pins were wrong: MARQ (NAD matched "101 Main St" of another town, 5.6 km),
  Edelweiss (parcel "S 250 W" for "N 250 W"), Stratford I (two "122 North" parcels averaged), Fowler Pointe (directory pin, 300 m). A parcel
  check alone missed MARQ, which has no parcel row. Fix pins before paying for walks.
- **Plan images: look at all of them.** 35 Granite buildings had the exterior as the "plan", because the first gallery image was taken. The
  drawings are in the same gallery without any label. A cheap filter (light corners, share of near-white pixels) cut 6,500 images to 270 to look at.
- **A quoted CSS `url("...(3D)...")` was cut at the first `)`** in `plan_images.py`: 8 plan URLs gave 404. Fixed; only quoted URLs change.
- **Unloadable images are a finding.** The sheet script counted them, which is how the cut URLs showed up (the other 20 were SVGs).
- **Locked pins need `extractor_type`.** Without it `locked_scrape` falls to the legacy map and raises `KeyError`, logged as `error: '<backend>'`.
  DOM backends need `"dom"`, not `"http"`. 25 buildings failed on this in refresh 1.
- **`build_json` price status is not the rent truth.** It reads the exploration files; `out/units_<date>.json` is what the refresh wrote.
- **Private-room ads in per-unit buildings.** "Room Inside a 4-Bed Townhouse" and "1 Bed in a 4 Bed" are per bed, while "Private Room in 1 bd"
  with "for the entire unit" is not. The regex lives in `gen_manager_pins.py`.
- **Deposits read as rent.** MARQ's "$500 deposit" became a $500 2BR when the plan was on a waitlist. Check low prices against the bed count.
- **AppFolio `medium` images fail the photo size gate; `large` of the same id passes.**
- **One RentCafe portal can hold sister properties** (hunterrvp: Regency Springs, Valley Tower, Prospect Hill): split by plan heading.
- **`text_rows` crashes on a row without a price when `price_basis` is advertised_***: give sold-out patterns `price_basis: "base"`.
- **The network's own filter can look like a dead site.** johnpurdueblock.com redirects to safebrowse.io here. Held, not bypassed.

- **Test the reject list again when the Reddit corpus arrives.** "2 N 9th St" and "400 Saw Mill Road" were rejected as single-unit ads. The county
  lists both as 20-39 units, and the manager (SmartDigs) had 50 open units in downtown Lafayette. One look at that manager gave five buildings.
- **Join every manager's full unit list with the parcel classes**, not only the addresses that a lead names. That is also how four Granite
  townhome complexes showed up that no source had named (Peninsula Pointe, Wyndham Trace, Bethel, Boiler Junction).
- **Old names are found by address, not by spelling.** The Quarters = Station 21, Village Manor = University Crossing, Whispering Winds = Happy Hollow,
  Timber Edge Estates = The Ravine, Cambridge Estates = Acorn Acres, Waterfront and Ouabache = Wabash Village.
- **A manager's name is not an alias of one building.** "Weida Apartments", "Granite Student Living", "Crestview Apartments" and "HUB On Campus" sat as aliases
  on one building each (from Google pins at the office) and pulled in the threads about the company.
- **`reddit_threads` in select_roster counts partial names**: "village" gave 19 threads to 8 buildings. `fix_reddit_threads.py` credits one building or none; 55 rows changed.
- **The same name in two towns.** Threads about "RiverWalk Apartments" mean River Walk in Lafayette, not Muinzer's Riverwalk in West Lafayette.
- **Crawl the site before the refresh.** Plan images attach from `raw/<id>/`; the first patch run had none for Deerfield Commons.
- **Signed image links are not photos to store.** Rent Manager (SmartDigs) gives every image a new URL per request.
- **Granite unit pages have an "Amenities" block after the contact form.** The first reader stopped before it; reading it raised at least 15 thin buildings.
- **A server-rendered page can hold an older listing than the loaded page.** Titan's HTML says "listed as of 2 November 2026"; after the scripts run it says fully leased. Keep the date in the note.

## Re-run order

`run_purdue_roster.sh` -> `gen_manager_pins.py --merge` -> `gen_complex_pins.py --merge` (lock) -> `refresh_listings.py purdue --workers 3` ->
`build_json.py purdue roster_enrich.json` -> `photo_finish.py` -> `places_enrich.py` -> `fix_ratings.py` -> `reddit_aliases.py purdue` (build_json.py also repeats it).
