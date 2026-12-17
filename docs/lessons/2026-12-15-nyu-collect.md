# New York University data collection, 2026-12-15/16

Data collection only; nothing was published. The second refresh has to run on another day.

## Numbers
- 386 buildings looked at: 297 kept, 54 cut by the scope rule (`cut.tsv`), 35 dropped earlier (`dropped.tsv`: closed, condo, no page of its own, area).
- 201 can be published: 188 priced, 13 layouts only. 96 on `publish_hold`: 40 sites refused us or showed a bot check, 28 pages loaded with nothing available, 11 on manhattanskyline.com (stopped answering), 4 show rents only through StreetEasy, 3 have a portal whose terms forbid automatic reading, 10 other.
- 233 locked live configs, no rescue, no frozen rents. Units file: `data/nyu/out/units_2026-12-15.json`, 2,298 plan or apartment rows, 1,434 priced, 1,088 with a plan image.
- Photos (publishable buildings): 170 with 3 or more, 6 with 1-2, 23 with none. 792 photos.
- Walks 297 of 297. Ratings 249 after 10 wrong matches were rejected by eye.
- Google $15.92: searchText 3.89, rating search 10.47, walking routes 1.57.
- Double check: 118 buildings: 9 priced, 51 with every step done and no rent shown, 47 closed to us, 11 `not_searched` (Manhattan Skyline, waiting for the second refresh), 0 "not found".

## Geofence
West 8th Street, Broadway, Houston Street, MacDougal Street: the Washington Square core. Tandon (Downtown Brooklyn) and Langone are separate places and are not in it.

## What to reuse
1. **Do not guess addresses on a site.** `enrich_site` tries /floor-plans.aspx and /floorplans/. Nine New York hosts served us normally and then refused everything after those guesses. They carry 26 buildings. Open only pages the site links to (`data/nyu/run_site.py`).
2. **When a site refuses, look for the manager's page for the building before holding it.** Greystar's sitemap gave four rents in minutes; `greystar_page` was already in the code.
3. **A stop list enforced in code works better than a reminder.** `guard/sitecustomize.py` refuses listed hosts for every script. Its first version blocked some sites wrongly, because a 404 page mentioned a captcha script: test the status and the page text together.
4. **NYC open data settles addresses and size.** GeoSearch + PLUTO + HPD give homes, year, class, owner and managing agent. City class showed a hotel and several condo towers posing as rentals.
5. **`is_ils` did not know StreetEasy, RentHop, Nakedapartments, Transparentcity and Leasebreak.** Two buildings' "availability" link redirects to StreetEasy and was read as their own page. They are now in `ils_hosts` of `campuses/nyu.json`; they belong in the shared list.
6. **An official-looking domain can be a content site.** thegraysonnyc.com has the address, phone and amenities of the building, and a disclaimer that it is only informational. Open the About page when the other articles have nothing to do with the building.
7. **Landlord building pages show the landlord's other buildings.** Stonehenge, Dermot, Solil and Heatherwood pages carry photos of sister buildings. Photos of 8 buildings had to be cut to those that name the address.
8. **Room photos came in as plan images on 236 rows.** See PLAYBOOK Part 2 §4, New York landlords.
9. **Student residences quote per person, per semester or per 9 months.** EHS prints a 9-month total (`per_academic_year`). Heritage rents rooms by the person and studios by the unit in the same list (`basis_unit_match`).
10. **A crash in the shared Chrome looks like an empty site.** A leftover service worker broke every Playwright attach from 16:10 to 16:21, and 60 folders came out empty. Mark such pages "not read" and read them again (`aggregator/orphan_worker.js` fixes the cause).
11. **Code faults seen, not changed in shared code:** `geo.py _area_centroid` loses precision on small footprints (worked around in `run_select.py`); the UNIT pattern in `merge_candidates` cuts "The Westminster"; the photo finder misses `thumbnail.aspx?p=`, Sanity and CSS-background images (`photo_own.py` reads them).

## Not done
Second refresh; manhattanskyline.com; amenities for 8 publishable buildings; photos for 23.

## Added 2026-12-16
- **Scan every pinned page that gives no rent for dollar amounts.** "No apartment today" was wrong for 3 buildings: the pattern did not know "Alcove Studio" (Related) or a card without a bath count (Brodsky), and the RealPage reader skipped printed "From $X" plan prices (220 Water). A 2-minute scan of the rendered pages found all three.
- **New Jersey address points can fall on the neighbour.** 19 of our 34 Jersey City and Hoboken pins were 27-423 m off. Check against the state parcel layer and named map footprints before paying for walks (`coord_fix.py`, `name_check.py`).
- **A site named after the building can be a brokerage page** (70-charlton.com, thegraysonnyc.com). Look for "Listing courtesy of", "RLS by REBNY" or a broker's name in the footer.
- In New York, WebSearch returned almost only StreetEasy and other listing sites. About 100 answered searches led to one new page we could use (111 Worth); the city's HPD register named managers more cheaply.

## Added in the second search turn (12-16, morning)
- The registered managing agent's AppFolio list had rents that the building's own page did not. Look at the links on a building's site for `*.appfolio.com` sign-in pages, then open that account's public `/listings` page.
- Read a portal's terms before opening it, not after. on-site.com allows its apply page in robots.txt and forbids copying in its terms.
- New York searches by name and address return almost only StreetEasy and other listing sites. The finds came from re-reading own sites and managers' lists.
- A site that dropped the connection on one day can answer the next day (The Alabama).

## Brokerage notices in New York (12-16)
- The standard New York broker-feed notice (RLS) is not only "personal, non-commercial use": it also says copying and redistribution are "strictly prohibited". Read the whole notice and the terms page before any listing page.
- Of 11 New York brokerages checked, none was open under the new rule. The list with quotes is `data/nyu/off_limits_sites.json`.
- A leasing broker's "exclusive projects" page tells which buildings it leases; use it to choose whom to ask for permission.
