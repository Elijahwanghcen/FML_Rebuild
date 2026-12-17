# Illinois Urbana-Champaign (uiuc) collection, 2026-12-15 (data only, nothing pushed)

## Final numbers

- **Roster 579 buildings** (545 apartment, 27 student housing, 7 private dorm). Yardsticks: ASU 210, UCF 133, OSU 145.
  Unit evidence: 290 known 12+ (`publish_wave` 1), 94 known 5-11 (City of Champaign apartment layer), 195 without an exact count (139 have a footprint estimate). `units_note` on every row.
- **Dropped 329** with reasons in `data/uiuc/plex_dropped.json`: over the distance cut and not a named community 78, under 5 units in the city layer 65, footprint estimate under 5 93, house on a manager's list 46, address not found 35, others 12.
- **Held 9** (`publish_hold`): 310 E Chalmers, 110 E John, 106-108 E John, 503 E Clark, 311 E White, 57 E Healey, 807-809 S First, 411 E Healey (no first-party page found),
  903 N Lincoln (manager site "Coming Soon").
- **Configs:** 570 live and locked, 0 rescue, 9 without a pin (the held ones). 2,027 rows.
- **Priced 489 of 579** with a current rent. 10 JSM buildings show the last rent of a leased plan. 80 without any rent: no opening today 39, leased 23, layouts without a rent 9, held 9.
- **Plans:** 2,027 rows, 1,740 priced (20 are old JSM rents), 864 with a layout image.
- **Amenities:** 543 of 579 buildings, median 7. Deterministic, no LLM.
- **Photos:** 1,917 in `out/photos.json`, seen on contact sheets; 3+ photos 358 buildings, 1-2 photos 183, none 38.
- **Aliases:** 139 before the Reddit step, 272 after, on 176 buildings.
- **Walks** 565, **ratings** read 565, rated 100. Missing: 306 W Hill, 2006-2008 Vawter, 611 S State and the 12 Reddit additions (all found after the Google stop).
- **Google $25.72:** text search for ratings 16.07, searchText 2.80, walks 2.55, rating details 2.20, searchNearby 2.10. The last 81 rating reads passed the $25 cap with Elijah's approval; 2 of them found a rating.
- **Geofence:** University Ave (N), Lincoln Ave (E), Pennsylvania Ave (S), Fourth St / Armory / Wright (W). Classroom core only; the south farms and athletics would give false short walks.

## Passes over unpriced buildings

- Second pass: 25 buildings got prices from their own page or portal (`pricing_second_pass.json`). The last one, Yugo South 3rd Lofts, prints no rent on yugo.com
  but its ProspectPortal lists 28 options.
- Realtor pass (held buildings): 1 local source found (Neves Group rental list: Courtyard on Randolph, 306 W Hill, Vawter St), 4 on listing sites only, 3 not found.
- Third pass: 7 not found, 2 manager known but no listing. Elijah made no identity calls here.
- One-by-one check of the 103 unpriced buildings (`deep_pass_a.json`, `deep_pass_b.json`): 13 got a rent. Most of the rest rest on the manager's site and feed, not on a search by name; 5 were not searched.

## What worked

- The City of Champaign apartment layer gives unit counts. Urbana has none, so Urbana rows rest on a manager page or a footprint estimate.
- Manager feeds carry most of the campus: Green Street 131, University Group 121, AppFolio managers 99, JSM 42, Roland 16. Five new opt-in readers, rows in PLAYBOOK Part 2 section 4:
  `greenst_property_json`, `ugroup_property_json`, `jsm_building_units`, `roland_unit_index`, `appfolio_plan_ads`.
- AppFolio listing pages are also the best photo source for address-named buildings: 80 of 84 thin buildings gained photos.
- `webtext.fetch_html` now survives a render timeout instead of ending the run.

## Traps

- Manager label and city count can disagree. Green Street calls 305 S Fifth a 10-bedroom group house, the layer says 30 units; 56 E Green is a 5-bedroom house plus a 1-bed flat at Green Street, the layer says 36 units. Both stay dropped on the manager's word; not resolved.
- `campus_completeness.py` compares names. Here it reported 77 misses; by street address only 22 are absent, mostly Urbana posts with no unit count (`completeness.md`).
- Managers append other buildings' photos (JSM, Bailey, CPM), reuse one placeholder (Royse & Brinkmeyer, 8 pages) and put logo badges on images (Smile).
  `photo_fix.py` drops repeats and neighbours by image hash; the eye check removed about 170 more.
- `extractor_type: "dom"` is needed for DOM readers, otherwise refresh fails with a KeyError.
- `places_enrich.rating` accepts a place within 150 m on the street number or a loose name match, and trusts a stored place id. 8 ratings belonged to a manager's office, a gym or a neighbouring complex; blanked by hand (`rejected_match` in the private file). Read every rated match whose name differs from ours.
- Green Street: 909 S Third prints a total that does not fit its per-bed price; blanked with a note.
- **0 units in the city layer means "no count", not "no flats".** It hid 4 mixed-use buildings; 3 came back (601 S Sixth, 507 S Second, 303 S Fifth).
- A reject rule by word is too coarse: "Chapter" dropped Chapter at UIUC (private certified housing in an old fraternity house), "Newman" dropped a large certified dorm.
- **A manager's building page can say "Leased" while its AppFolio list has the next year's rent.** Ramshaw: 4 buildings. Read both (`feed_plus_page`).
- AppFolio addresses can start with a building name ("Rally Apts, 303 E. Clark St.") or list several addresses ("701-703 Hollycrest, 702 Crescent, 2003 W John"). Use `address_anywhere`.
- Roland keeps the Fall 2026 rate on units that are not available. Its list has 14 pages; reading page 1 only looks like "the index omits this building".
- A page link can open another building: Moisson's "506 W White" link shows 606 W Healey.

- **A leased plan without a rent may still have one in an archived copy of the manager's own page.** `jsm_building_units` takes `archived_rents`: the row says "Leased, was $X per person on <date>" with the source, stays `not_publicly_listed`, and a live rent for that plan replaces it. Ask before using old rents.

## Reddit merge

- 257 names, 104 not matched to the roster at first (37 in 2+ threads). Most were old names, short names, managers or university housing. 12 buildings added, 1 of them held.
- Renamed communities hide as "missing": The Linc / One North = The Foundry, One South = The Forge on Lincoln, The Place at 117 = Sterling on First, The Pointe = The Whitney, Gather Illinois = Yugo Urbana. A redirect from the old domain or an old address list settles them.
- `reddit_aliases.py` took manager names ("JSM", "Bankier"), a brand with two buildings ("Yugo") and a district ("Midtown apartments") as aliases. Refuse them in `reddit_aliases_skip.json`, and remove manager names from the roster's own aliases.
- `select_roster.py` credits threads on partial names: "309" gave every house numbered 309 three threads. `data/uiuc/reddit_credit.py` recounts on whole names; 175 rows changed.
- The 336 city-layer buildings without a lead overstate the gap: many rows are extra addresses of communities already on the roster. Reddit named only a handful of them.

## Open

- Second refresh on another day (step 15).
- Names not searched yet are in question 10.
- Gap: 336 city-layer buildings of 5+ units within 2.5 km (79 with 12+) have no manager or page we could find (`cache/gis_missing.json`).
- 38 buildings have no usable photo; hand search or a site visit.
- For publishing later: campus code on rate-my-rent, map pins, publisher review. Held buildings stay out until `publish_hold` is removed.
- Questions for Elijah: `data/uiuc/QUESTIONS.md`.
