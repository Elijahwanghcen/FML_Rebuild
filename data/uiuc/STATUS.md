# UIUC status (resume here)
- **GOOGLE IS FINISHED: $25.72 spent (last 81 ratings approved past the $25 cap, hard stop was $26.50). MAKE NO MORE GOOGLE CALLS.** private/places_enrich.json covers 565 of 568 roster rows: 565 walks, 565 rating reads, 100 rated. No walk or rating: 306 W Hill, 2006-2008 Vawter, 611 S State.
- (Old count) Roster = 569, steps 1-9 done. `run_roster.sh` rebuilds it end to end (gen_resolutions.py, unit_notes.py = unit evidence per row). Known 12+ units 285, est 12+ 57, 5-11 known 95, est 5-11 78, no count 51 (named complexes), est <5 3 (new builds, noted).
- Raw pages: write_raw.py (manager pages) + enrich_site (own sites, cache/roster_own.json; retry list cache/roster_retry.json after the 02:30 network drop).
- New opt-in readers in aggregator/listing_adapters_extra.py: greenst_property_json, ugroup_property_json, jsm_building_units, roland_unit_index, appfolio_plan_ads. PLAYBOOK Part 2 rows still to write.
- Pins: gen_config.py -> cache/pins_manager.json; own sites = enrich_listings.py (listing_config.json) + own_pins.py (hand pins, replaces text_plan_list and unread sites).
- Refresh #1 clean: 559/559 pins ok, 464 of 568 buildings priced. After any refresh run blank_bad_plan_images.py then write_listings.py then build_json. Plan images eye-checked.
- Photos done and eye-checked (pool: photos2.sh, photos_more.py, photos_big.py; rejects cache/photo_drop.json; photo_fix.py writes out/photos.json). building_photos.py overwrites out/photos.json: after it, copy to cache/photos_pool.json and rerun the other three.
- chain3 (refresh #1, amenities, build_json, photos) DONE 06:13. Roster 568 after adding Neves buildings (306 W Hill, 2006-2008 Vawter, Courtyard on Randolph now first-party, 715 S Randolph merged into it). NOW: patch-refresh Neves + failures, then passes, eye checks, completeness, lessons. Second refresh belongs to another day (step 15 stays open).
- NEXT: own_pins test -> gen_config -> merge_pins -> refresh x2 (--workers 3) -> build_json -> amenities -> photos -> unpriced passes -> completeness -> lessons.
- Waiting on main session: cache/reddit_corpus.json (waits on Elijah) -> discover_reddit -> re-merge.

- 12-15 pm: 611 S State added (568 rows), Aspen Court dropped (LIHTC), South 3rd Lofts priced (own portal), pass files written by write_passes.py, completeness checked by address (24 of 110 reference posts unmatched, all small Urbana addresses without unit evidence). LEFT: photo eye check, amenities rerun, build_json, lessons file, final report.

- DONE 12-15: steps 1-14. OPEN: step 15 second refresh on another day; Reddit (waits on Elijah) then discover_reddit, re-merge, run_roster.sh. No jobs running.

- 12-15 pm: last 81 ratings read (approved by Elijah 2026-12-15, those 81 only). Google total $25.72. Rated 100 of 568 after blanking 8 wrong matches. NO MORE GOOGLE CALLS.

- **DONE 12-15 night: Elijah's answers applied. Current numbers: 579 kept, 570 ready, 489 of them with a current rent, 10 more with the last rent of a leased plan (JSM, 2026-09-24), 9 held, 2027 rows, 1740 with a price (20 of them the old JSM ones), wave 1 = 290.** No jobs running. Older counts above are history.
- Order for a rebuild: run_roster.sh (ends with reddit_credit.py) -> gen_config.py -> new_pins.py -> deep_pins.py -> jsm_archive.py -> merge_pins.py -> refresh -> blank_bad_plan_images.py -> write_listings.py -> amenities -> photo_fix.py -> build_json.py (adds the Reddit aliases by itself).
- Aliases: confirmed nicknames sit in AL in build_manual.py; refused spellings in reddit_aliases_skip.json. `python3 alias_check.py built` after build_json.py must print no shared key.
- The 103 buildings without rent were checked one by one by a research agent (deep_pass_a.json, deep_pass_b.json). 5 of them were not searched: 106-108 E John, 310 E Chalmers, 503 E Clark, 807-809 S First, 411 East Park. Most other "no rent" verdicts rest on the manager's site and feed, not on a search by name.
- Roland's list was read whole (14 pages, 346 units): 16 streets are ours, the rest are houses of 1-3 units on the list. Ramshaw's whole AppFolio list (36 ads) was matched too.
- NO search engine by browser, curl or script. Only the WebSearch tool when it answers.
- OPEN: step 15 second refresh on another day; QUESTIONS.md 7 and 10; no more Google calls.

- 2026-12-16 photo_page_audit.py: 4 photo(s) on 1001 W Clark St came from another address's ad and were removed from out/photos.json. Run the audit again after any photo rebuild.

- 2026-12-16 double check (night 2): Smile's whole AppFolio feed (fairlawn.appfolio.com, 350 rows, pages 2-3 too) priced Busey Court (1bd $1,039 now / $1,049 Aug 2027, per person) and 507 S Fourth ($1,439 now); CPM's campuspm.appfolio.com priced 500 E Michigan Ave (rows say "500-510 E Michigan", CPM names the community "500 E Michigan"). appfolio_plan_ads got params.pages (fairlawn needs 3) and the three pins were patched (address_anywhere, address ranges). Refreshed with --only --patch, write_listings.py, build_json: 579 buildings, 492 priced, 2,031 rows. double_check_results.json: 58 manager_known_no_rent, 4 not_found, 3 priced, 15 not_searched (WebSearch did not refuse). JSM page prices and cached search summaries ("406 E Clark $975", "608 E Green $2,980", "502 E John $1,970") are NOT in JSM's live list: leads only. off_limits_sites.json written (Neves, county assessor, champaignil.gov).
