# STATUS minnesota
- [x] 1 setup, 2 config, 3 geofence (PROVISIONAL both banks, alt in config), 4 directory (RCP white label, 504 rows), licence open data (cand_manual, 352 buildings >=5 units)
- [x] 5 Overture, Places ($7.74), PM sites (197 sites, 2378 rows), manager/AppFolio address evidence (manager_catalog.py), identity helper (identify_results.json)
- [x] 6 roster: run_umn_roster.sh (norm_addrs -> run_merge -> coord_fix -> select -> gen_resolutions -> apply) = 249 buildings, ~23 publish_hold
- [ ] 7 running (restarted 02:27 after a render timeout crash): run_enrich.sh -> run_site.py (shared page cache, timeouts caught), enrich_amenities, enrich_listings, build_json; log enrich.log
- next: campus_completeness; lock pins (AppFolio address_match etc.); refresh --workers 4; waiting on Reddit corpus from main (then discover_reddit + run_umn_roster.sh again, RESCUE list)

02:30 pins.py holds ~105 hand pins (AppFolio 13 portals, Live Close feed, KRCA, BBH, In the City, Elmwood, big sites via text_rows); apply AFTER enrich_listings. Roster 250 (24 hold). Reddit: corpus not delivered yet.

05:45 restart after usage limit: run_chain.sh (log chain.log) = run_site (3 threads, outage-window metas cleared) -> enrich_amenities -> enrich_listings -> build_json -> pins.py apply -> refresh --workers 3 (refresh1.log). Roster 251 (24 hold), 301 University Ave SE added. Next: check LLM failures, unpriced list, completeness, 3 unpriced passes, photos, walks+ratings, lessons. Reddit waits on Elijah.
05:57 LLM (claude CLI) 5-hour limit until 10:40: 72 buildings without amenity read; after 10:40 re-run enrich_amenities.py minnesota roster_enrich.json (only those re-read) + build_json.
12:20 resumed. refresh 1 = 175 ok / 6 no_rows (RentCafe -> rentcafe_cards). Now: second pin batch in pins.py, then refresh_listings --only new --patch.
12:50 184 pins applied; 154 priced / 3 layouts / 71 unpriced / 23 hold (unpriced.py). Next: layout pins for own-site buildings, then 3 unpriced passes (Sonnet helper).
13:20 191 pins; 155 priced / 10 layouts / 63 unpriced / 23 hold. Running search_pass.py (Bing, ~120 queries, search_pass.log) -> cache/search_pass.json. Photos run alongside.
12:20 photos1.log + places_enrich (max $10.04 for 251, total max $17.8) running in background
12:48 walks+ratings done; photo sheets eye-checked (drops go to photo_fix.py); search_pass still running
12:56 photo drops round 2; photos2.py rerun; plan sheets eye-checked; amenities_det.py wrote 72 deterministic reads
13:01 full refresh running (refresh3.log, --workers 3)
13:05 ratings audited: 139 rated -> 10 rejected, 129 kept (places_fix.py; re-run after places_enrich)
13:08 207 locked pins (158 priced, 10 layouts), 83 hold, $15.77 Google. Left: near-empty amenity LLM reads, QUESTIONS, lessons, PLAYBOOK notes, final checks
13:15 DONE except Reddit (waiting on corpus) and second refresh on another day. 251 kept / 168 publishable / 83 hold; 207 locked; spend $15.77. Lessons: docs/lessons/2026-12-15-minnesota-collect.md. Re-run order after Reddit: discover_reddit -> RESCUE in gen_resolutions -> run_umn_roster.sh -> run_site for new rows -> pins -> refresh --only -> passes.py -> build_json -> photos2/photos_final -> places_enrich + places_fix.
14:22 Reddit corpus complete: final merge started
- 14:29 Reddit: 62 names read; new building found (Minnesota Students' Cooperative, St Paul); free searches for leftovers
- 14:36 Reddit merge: roster 253 (+Minnesota Students' Cooperative priced, +1115 4th St SE held, 4 unsupported merges undone); next: photos, build, reddit_aliases.py, lessons
- 14:39 STOP using search_pass.py (Bing): coordinator rule; open sites directly only. Then deep_pass_a.json after the merge; part b waits
- 14:41 adapter appfolio_units: opt-in params pages/skip_stale added under lock (Millennium feed has 2 pages). Now pinning deep_pass_a/b finds
- 14:43 patch refresh of changed pins running (refresh_reddit2.log)
- 14:46 refresh 212 ok/0 failed, 1,788 rows, 1,340 priced. Next: holds, site/photos/walks for new rows, aliases, build
- 14:52 DONE: Reddit merge, deep passes a+b, aliases. 255 kept / 177 publishable (168 priced, 9 layouts) / 78 held; 212 locked; 1,788 rows; Google $15.93. Open: second refresh on another day, QUESTIONS Q1-Q12, searches in Q11

- ANSWERS from Elijah, 2026-12-15: both banks count (geofence final); Downtown East left out; empty holds dropped after refresh 2, see below.

## Second refresh: steps (not before another day)
1. Run the refresh, then `passes.py`, `run_umn_roster.sh`, `build_json.py`, `post_build.py`.
2. Lift the hold of every building that now has a rent or a layout.
3. **Drop rule (Elijah, 2026-12-15):** a held building with no manager or no rent that is still empty after this refresh is dropped, reason "no manager or rent found after two refreshes".
4. **Search first.** Do not drop a building until a normal web search (the WebSearch tool, not a search engine in a browser or script) has been done for it:
   - the nine marked "not searched yet", plus Breton Apartments (QUESTIONS Q11);
   - every `no_manager_found` row in `third_pass.json`: that verdict rests only on Bing results.
   Write the search and its result next to the building. If no search is available, the building stays held.
5. Archer Apartments: its site shows a bot check. It stays held; do not try to pass the check.
- 15:33 answers applied: 253 kept / 176 ready (167 with rent) / 77 held; 1,696 rows, 1,303 priced; 210 configs

- 2026-12-16 double check (night 2): Fieldhouse Dinkytown pinned from fieldhousedinkytown.com/api/v1/floorplans (read once in Chrome; scripts get a 404 shell): 53 plans, per person, min_rate (before incentive), no IZ plans, headed_rescue file data/minnesota/rescues/fieldhouse-dinkytown.json: NOT refreshable. WARNING: I ran raw_from_listings.py by mistake; it re-created meta-only raw dirs for 71 home-page-only buildings and 69 lost their listings.json. I rewrote listings.json for 75 buildings from the patched units file (extractor_version mn-rewrite-2026-12-16, adapters_tried empty, so their no-pricing evidence is gone: re-run enrich_listings.py minnesota roster_enrich.json for those before publishing). After build_json: 253 buildings, 129 listed, 77 held. The 167-with-rent figure from the 15:33 note was not reproduced (my count uses price_status). 5 sites with 403/bot checks are in off_limits_sites.json.
- 2026-12-16 10:25 REPAIR after the raw_from_listings.py mistake: out/units_2026-12-15.json was never damaged (1,723 rows, 169 priced buildings, 168 of them ready). out/units.json is now a copy of it; price_status and the lost amenities in buildings.json / amenities.json restored from cache/before_answers and cache/before_reddit. Broken versions kept in cache/broken_2026-12-16/. DO NOT run build_json.py for minnesota until the raw folders of the 75 buildings are read again with enrich_listings.py: a build from today's raw folders brings the damage back. Correct counts: 253 kept, 176 ready, 168 priced, 77 held.

## 2026-12-16 night 3 (research agent)
- Double-check: Minnesota 82 of 85 answered (3 not_searched: 616 12th Ave SE, 519 10th Ave SE, 237 Cecil St SE; WebSearch refused). UIUC 80 of 80 done. verify: not earned 0 for both.
- enrich_listings.py minnesota roster_enrich_rewrite75.json ran on the 75 rewritten folders (31 listed, 44 not_publicly_listed, 164 rows). listing_config.json unchanged (210 locked pins).
- build_json.py minnesota run after copying out/ to cache/before_build_2026-12-16/: comparison FAILED (price_status 95 buildings listed->not, n_amenities 22; units.json 1,723 -> 2,740 rows). out/ restored from the copy (diff identical); failed build kept in cache/after_build_FAILED_2026-12-16/. Aliases, photos, publish_hold, tier unchanged.

- 2026-12-16 evening: Elijah's drops / merges / releases applied (decisions_final.json, removed rows in decisions_removed.json, backup cache/before_decisions_1216/). AFTER ANY REBUILD run `cd aggregator; python3 apply_decisions.py minnesota`.
