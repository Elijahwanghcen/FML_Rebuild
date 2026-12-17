# University of Washington (Seattle) data collection, 2026-12-15/16

Data collection only; nothing was published. Main Seattle campus only.

## Numbers
- Discovery: Seattle rental registration (RRIO), King County parcels, 1,015 Google Places, Overture, 57 university directory rows and 1,338 Reddit threads, joined by street address.
- 383 buildings kept, 21 rejected with a reason. 235 publishable (214 priced, 21 layouts only), 148 on `publish_hold`.
- Holds (148): 59 have a live manager feed with no unit today, 35 have a site that shows automated visits a check, 35 have no listing page found, 9 have a page without a usable rent, 3 are income-restricted, 2 are university-owned, 5 are single questions (QUESTIONS.md).
- 302 pinned buildings, 0 failed. 2,124 rows: 2,060 units or plans, 1,504 priced. 54 buildings have plan images.
- Photos: 229 buildings with 3 or more, 35 with 1 or 2, the rest with none. 1,156 photos, looked at on contact sheets.
- Walks 380 of 383 (three buildings were added after the last Google call). Ratings: 249 kept.
- Google total $26.95: nearby search 10.01, text search 1.54, rating search 13.48, walking routes 1.92.
- The build reads `data/washington/out/units_2026-12-16.json`.

## Roster rule
- University District and U Village: every registered rental of 5+ units that is an apartment building. 121 small or rooming addresses without any source are in `small_unsourced.json`.
- Outside: Roosevelt 20+ units within 800 m of the Link station, Northgate 50+ within 800 m. Elsewhere only buildings tied to UW by the directory, a whole-name Reddit mention or their own site. 136 larger buildings without a tie are in `ring_no_tie.json`.

## Was the search exhausted?
- For addresses, yes. Of 363 registered addresses with 5+ units in the U District and U Village, 246 are in the roster, 16 are second addresses of roster buildings, 96 are listed as small or rooming and 5 were rejected.
- For rents, not fully. After the third search turn 20 buildings are still `not_searched` because their owner is a private person or unknown. 72 are closed as "manager known, no rent", 9 as "not found" and 42 are behind a bot check or a ban on copying. The third turn's 77 searches gave no usable new rent.

## Geofence
15th Ave NE, NE 45th St, Montlake Blvd NE, NE Pacific St. The medical center, west campus and the stadium side are outside (QUESTIONS.md Q3).

## What to reuse
1. **The rental registration names the managing company.** Its AppFolio portal usually exists under the company's name. This priced many small buildings without a web search. Do not store people's names.
2. **Search with the listing sites blocked** (`blocked_domains`). The manager's own page then comes up first. Search one address at a time: a query with three addresses joined by OR only ran the first.
3. **Greystar's own property pages** (`greystar.com/sitemap-pdp.xml`) are readable when a building's own site shows a check. Portfolio sitemaps (Thrive) help the same way.
4. **Small owners keep rents in a Drive PDF** linked from a Google Site. Read it with `pdf_text` and print the sheet's date in the note.
5. **The whole chain must be repeatable.** `rebuild.sh` runs roster, holds, build, price status and Reddit spellings. `auto_hold.py` sets and lifts holds from the latest units file.

## Mistakes to avoid
1. **A shared browser can fail silently.** Chrome was down from 16:10 to 16:25. 158 buildings were read again and 55 changed from unreadable to readable.
2. **Several domains can show one page.** Apex, Kelsey, Pacific Sunrise and Lakeview share a home page, and Theo shows Iron Flats. Their rents are separate, but their photos are shared or stock.
3. **A manager's property page shows its other buildings too.** Coho's pages gave each building five photos of its neighbours. Only the file with the building's name was kept.
4. **`webtext.to_text` keeps commented-out HTML.** Savanna's rents and four of Russell Hall's five units sit in comments. Check what a visitor sees before using a price.
5. **Income-limited units (MFTE, MHA) are mixed into market-rate buildings.** Drop them by label.
6. **Guessed page paths cause refusals.** Follow links from the home page only.
7. **`photos2.py` read every manager portal even for one building.** It now reads only the portals of the buildings asked for.
8. **Partial Reddit names give wrong credit.** "Cedar" is a university hall, and "aPodments" is a brand with many buildings.
9. `build_json.py` takes `price_status` from the first scan. Run `post_build.py` after it.

10. **In an AppFolio list, the link before an address can belong to the previous ad.** `photos2.py` took 10 photos (3 buildings) and 66 amenities (18 buildings) from a neighbouring ad or the whole list. It now reads one card at a time, and `af_audit.py` checks the address on every unit page. An ad that is gone redirects to the manager's whole list. `data/minnesota/photos2.py` has the same line.
11. **One ad can make two buildings.** Managers advertise under a second street number. Read the ad's text for the building's name before adding an address from a feed; three duplicates came from this.
12. **A saved floor-plan page can be the next building's page.** Mondrian, Koru Court and Davidson had a neighbour's vacancy table.
13. **An owner's site can be years old.** identityseattle.com still prints 2017-18 rents.

14. **A dead page is not a dead building.** Lakeview's floor plan links were gone, but its home page now leads to the group's shared site, which prints ten layouts with rents and labelled photos. Open the home page and use the menu before closing a building.
15. **A single-page site can hide a unit map.** Rooster's floor plans are a SightMap that loads only after a click on the menu. Search the page source for `sightmap` and other portal names.
16. **Match every portal against every building, on all its street numbers.** Trimark's ad for University Townhomes uses 4546 19th Ave NE, and Husky Townhomes is registered at 700 but advertised at 702 NE 42nd St. Also match spelled-out names ("Avenue Northeast").
17. **Small owners may use Buildium** (`<name>.managebuilding.com/Resident/public/rentals`). Casal Properties priced Pinetree that way.
18. **Read the ad's text for income limits, not only its title.** Track 66, Brooklyn 65 and Luna are wholly income-restricted and had been counted as priced. `data/washington/cache/mfte.py` scans every ad.
19. **`build_roster.py` drops an address without a map point.** It prints "no geocode"; read that line. Two buildings were lost this way.

## Not done
- The 20 buildings with a private or unknown owner (QUESTIONS.md Q10).
- A second refresh on another day.
- 39 publishable buildings have fewer than 3 photos; reasons are in `out/photos.json`.
- Answers to QUESTIONS.md.
