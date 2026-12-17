# University of Minnesota Twin Cities (Minneapolis) data collection, 2026-12-15

Data collection only; nothing was published. Reddit is not merged yet and the second refresh has to run on another day.

## Numbers
- Discovery: 1,607 deduplicated source records (352 licence buildings, 571 Google Places, 504 directory, 180 Overture) plus 2,378 raw manager-site records -> 830 merged -> 643 ranked rows. 251 kept, 318 dropped, 73 aliased (one kept row was then merged into another).
- Drops: 105 houses / duplexes / plexes on manager sites, 58 subsidised or senior, 48 outside the student area with no student evidence, 48 licensed buildings with no name or source, 22 condo, the rest directory or map-pin noise, halls, offices.
- After the Reddit merge and the second rent pass: 253 kept, 176 publishable (167 priced, 9 layouts only), 77 on `publish_hold`. Elijah left out Downtown East (4th & Park, 240 Park Avenue). (First report: 251 / 168 / 83.)
- Holds (77): 33 have a live manager feed with no unit today, 12 have a page without rents or layouts, 9 are not searched yet, 1 (Ox-Op) waits on the downtown question, the rest have no public page or name. Reasons are in `publish_hold`.
- 210 locked live configs, no rescue, no frozen rents. Last refresh 212 ok, 0 failed; without the two dropped buildings 1,696 rows, 1,303 priced.
- Photos: 161 buildings with 3 or more, 27 with 1 or 2, 67 with none. 813 photos, looked at on contact sheets.
- Walks 253 of 253. Ratings: 139 matched, 10 rejected after reading every name, 129 kept. Google total $15.93.
- Google spend at the first report $15.77: searchNearby 4.03, searchText 3.71, rating search 4.10, place details 2.70, walking routes 1.24.

## Was the search exhausted?
For buildings of 5+ units inside the student neighbourhoods, yes: every active Minneapolis rental licence with 5+ units within 3.2 km was traced. What is missing from the roster is public housing, nonprofit affordable housing and small Seward buildings without student evidence. The St. Paul side has no such licence file here, so it rests on the directory, Places and manager sites.

## Geofence
Both banks joined by the Washington Avenue Bridge. Final (Elijah, 2026-12-15). East-only and west-only polygons are in `campuses/minnesota.json`. See QUESTIONS.md Q2 for the St. Paul side.

## What to reuse
1. **City rental licences are the best source when a city publishes them.** Minneapolis gives address, unit count, owner, contact domain and coordinates. It works as discovery source, as completeness check and as a hint to the manager (the contact email's domain).
2. **Quadrants matter.** `norm_addr` and the geocoder treat "4th St SE", "4th St S" and "4th St NE" alike. This campus needed its own key with the quadrant (`data/minnesota/run_merge.py`) and a coordinate pass (`coord_fix.py`).
3. **`campus_completeness.py` ignores `resolutions.json`** and reported 3,086 missing rows. Compare by address against the decided drops instead (`completeness_umn.py`).
4. **The local managers' AppFolio portals carry this market.** 84 of 212 readers are AppFolio. Most small buildings have zero to three vacancies, so "no listing today" is normal; those buildings are on hold and can lift on the next refresh. Use `split_listings` for portals that print the unit after a comma.
5. **Saved pages of a manager's portfolio poison three later steps.** Amenities, photos and plan images of other buildings were attached to ours (Dinkytown Rentals, Millennium, Kost, Dennis, QT, and one whole AppFolio portal). Use the building's own unit pages, and drop a photo whose file name or caption carries another address.
6. **53 buildings had photos posing as floor plans**, nearly all from AppFolio listings. They are pinned with `drop_images: ["*"]` and `no_page_images`.
7. **Read every Google rating's name.** Ten of 139 were a manager, an owner's office, a shop or a neighbour. One of them also exposed a wrong merge: 2600 University Ave SE is University Flats (condos), Accolade is 2650.
8. **Rent basis cannot come from the building type alone.** Co-ops and some student buildings here rent the whole apartment; Bierman Place rents by the bed. 12 pins set `basis_unit_match`, one sets `basis_bed_match`, and The Link needs both. Compare rent by bedroom count per building: if it does not rise, it is by the bed.
9. **Millennium's property pages are from 2021.** Never use their rent; the AppFolio portal is live.
10. **A 404 costs a browser render** in `enrich_site` unless it is treated as final. A shared page cache and a negative cache (`run_site.py`) cut the crawl a lot for managers with many buildings.
11. **Amenities when the LLM limit is hit:** `amenities_det.py` reads lists and phrase rules with verbatim evidence. The buildings still near zero have pages that print no amenities, so an LLM read would add nothing.

## Reddit merge (added after the first report)
- 62 names were not matched to the roster. 27 became aliases, 7 were buildings we had under a near spelling, 25 were dropped (other cities, University halls, managers, outside the area), 1 was left out (Encore), 2 were new buildings. A third new building was hidden inside another name group.
- **New buildings:** Minnesota Students' Cooperative (five student houses by the St. Paul campus, 12 rooms priced), Seven Corners Apartments and Karinsplass Apartments.
- **Check a name group's spellings, not only its title.** "seven corners apartments" sat inside "GrandMarc Seven Corners", although one thread warns they are different places.
- **"Affordable" in a manager's slogan is not an income limit.** Both Trellis buildings were dropped on it. Read the building's own rental criteria before applying the non-rental rule.
- **Leftover names test old merges.** Looking up "Dinkytown Flats" showed four addresses merged into a neighbour with a different licence owner (515 10th Ave SE, 315 University Ave SE, 400 6th St SE, 1115 4th St SE). Compare licence owners for every merged address.
- `select_roster` credits threads on partial names: The Marshall's 19 threads also went to a former Marshall co-op, and Stadium Village Flats' 21 to Stadium Village Apartments. `fix_types.py` counts again on whole names.

## Rents found after the first report
- **AppFolio prints 300 cards a page.** Millennium has 391. Reading page 2 (`appfolio_units`, opt-in `pages`) priced 6 held buildings and added units to 11 more. `skip_stale` drops posts whose text only names past years.
- `build_json.py` takes `price_status` from the first scan. Run `data/minnesota/post_build.py` after it.
- Google Sites picture links stop working within an hour. Do not store them.

## Not done
- Second refresh on another day.
- Web searches for the buildings in QUESTIONS.md Q11.
- 31 publishable buildings have fewer than 3 photos; reasons are in `out/photos.json`.
