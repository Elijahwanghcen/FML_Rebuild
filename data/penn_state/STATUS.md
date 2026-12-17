# Penn State STATUS (updated 2026-12-16 02:15)
Collection finished. Data only: nothing pushed, published or committed. No second refresh made.
RULE before any step that opens a site: `export FML_STOP_AT_CHALLENGE=1 FML_ALLOW_HEADED=0`. At most 4 browser workers. No search engine by script. Stop at any bot check and list it in QUESTIONS.md.

## Numbers
- Roster 261 (229 apartment, 31 student housing, 1 co-op). Held 62, reasons in `holds.json`.
- Pins 208, all live and locked. Rows 1,021 in `out/units_2026-12-15.json` (complete; `out/units.json` is the build copy). 899 priced, 268 of them leased plans. 590 rows with a plan image.
- Buildings: 184 priced (53 only with leased-plan prices), 15 layouts only, 62 neither.
- Amenities 185 buildings. Walks 261. Ratings 108. Aliases 275 on 161 buildings.
- Photos: 693 in `out/photos.json`, all seen on contact sheets. 3 or more: 140 buildings. 1 or 2: 36. None: 85 (reasons in `photo_reasons.json`; 40 of them have no page of their own or a blocked one).
- Google $16.42 of $30 (`places_call_log.csv`). Never repeat cached reads.
- Double check: 77 buildings without rent, 44 with all steps done, 17 truly not found, 16 not searched by name (budget out). `double_check_verify.py` shows "not earned 0".

## Rebuild order
`run_roster.sh` (build_manual.py, gen_resolutions.py, holds.json, fix_positions, fix_reddit_threads, fix_types) -> `merge_pins.py` -> `write_listings.py` -> `cd aggregator; python3 build_json.py penn_state`.
After any refresh: `blank_bad_plan_images.py`. The scripts below read `out/units_2026-12-15.json` by name: change that in gen_holds.py and plan_sheet.py if a new dated file appears.
Photos: `photo_arpm.py` -> `photos_run.py` -> copy out/photos.json to cache/photos_pool.json -> `photo_fix.py` (reads cache/photo_drop.json) -> `photo_sheets.py`.
Double check: `double_check_more.py` (query log) -> `double_check_write.py` -> `double_check_verify.py penn_state`.

## Waiting on Elijah
QUESTIONS.md: duplicates, blocked sites, College West prices, stay-in questions, names, geofence.

## Left undone
- Web search by name for 16 buildings (6 Brickwork, 5 at The Canyon, 5 small ones at Continental and Hendricks).
- Second refresh (by instruction).

- 2026-12-16 evening: Elijah's drops / merges / releases applied (decisions_final.json, removed rows in decisions_removed.json, backup cache/before_decisions_1216/). AFTER ANY REBUILD run `cd aggregator; python3 apply_decisions.py penn_state`.
