# Questions for Elijah (minnesota)

## Q1. Walk geofence: East Bank only, or both banks?
**ANSWERED 2026-12-15:** both banks. The geofence is final.
- Evidence: the University's campus plan names three districts (East Bank, West Bank, St. Paul). East and West Bank are joined by the Washington Ave Bridge (covered walkway). West Bank holds Carlson, the Law School, Humphrey, Blegen/Anderson/Willey classrooms, Wilson Library and the arts quarter.
- Prepared: `walk_target` (both banks, one polygon joined by the bridge) and `walk_target_alternatives.east_bank_only` / `west_bank_only` in `campuses/minnesota.json`.
- Recommendation: both banks. Dinkytown, Como, Marcy-Holmes, Stadium Village and Prospect Park come out the same either way. East-only would show a Seven Corners building across the street from Carlson as a 15+ minute walk.
- Used provisionally: both banks. Blocked: nothing (walk times for west-side buildings are re-runnable for cents).

## Q2. St. Paul campus side: measure walks to the Minneapolis campus only?
- Evidence: the roster keeps buildings in St. Anthony Park, Lauderdale and Falcon Heights (for example Commonwealth Terrace, Como Apartments, Brewster Place, City Gables). They are next to the St. Paul campus but show 40 to 63 minutes on foot to the Minneapolis geofence.
- Recommendation: keep the Minneapolis geofence as the one walk target (the task's main campus) and add a short "near the St. Paul campus" note on those buildings, or a second polygon later.
- Used provisionally: Minneapolis only. Blocked: nothing.

## Q3. 925 4th St SE: rename to "925 Studios", and is it income-restricted?
- 12-15 update: the manager advertises affordable-housing compliance work. That does not prove this building is restricted. Please check before it is published; not dropped.
- Evidence: the city licence owner is "925 Studios, LLC" (45 units) and a RentCafe listing page calls it 925 Studios. Its manager's portfolio (propertyss.com) is mostly affordable housing, so it may be income-restricted.
- Recommendation: rename to 925 Studios, and drop it if the manager confirms income limits. Now on `publish_hold` under its address. Blocked: that one building.

## Q4. "UofM Flats" at 410 6th St SE
- Evidence: "U of M Flats" is also the brand of a different manager (Bader: Bierman Place, Breton, 624 Huron, 600 10th). Google calls 410 6th St SE "410 Apartments" (4.4, 11 ratings, same address). The name came from the directory.
- Recommendation: rename to 410 Apartments. On `publish_hold` now. Blocked: that name.

## Q5. Licensed buildings with no name, manager page or rent
**ANSWERED 2026-12-15:** they stay held now and are dropped if still empty after the second refresh. A building not searched yet, or whose "no manager found" rests only on Bing, gets a web search first. Steps are in STATUS.md.
- 22 holds are licensed apartment buildings that only listing sites mention (verdict `no_manager_found` in `third_pass.json`; unit counts from the city licence). No drop was made.
- Recommendation: keep them on hold and let the map team or Reddit put a name or manager to them; drop what stays empty after the second refresh. Blocked: those rows.

## Q6. Reddit and the 48 left-out buildings: settled
- r/uofmn names none of the 48 left-out buildings (name and street address both checked), and none of the 48 licensed buildings without a name. No decision changed. Nothing blocked.

## Q7. Downtown East: in or out?
**ANSWERED 2026-12-15:** out. 4th & Park (700 4th St S) and 240 Park Avenue are rejected: "downtown, no student evidence".
- Evidence: 4th & Park (700 4th St S, Weidner, 350 units, 19 min walk) and 240 Park Avenue (18 min) are in the roster only because they matched a city licence. Encore, East End and The Vicinity next to them were left out for lack of student evidence. Reddit has one Encore sublease post, by a graduate. Neither site speaks to U of M students.
- Recommendation: leave all five out. Used now: 4th & Park and 240 Park are on `publish_hold` (both have rents). Blocked: those two.

## Q8. "4th and Park" at 700 4th St SE renamed
- Evidence: the licence at 700 4th St SE is an 8-unit building with an individual owner. The real 4th & Park is 700 4th St S. Listing sites mixed them up.
- Done: the row is now "700 4th St SE", no website, photos, rating or amenities, on `publish_hold`. Please confirm the rename.

## Q9. The Burrow: 915 or 917 6th St SE?
- Evidence: Go Gopher's page prints 917 6th St SE; the city licence (6 units, Go Gopher contact) is 915, and 917 has no licence.
- Recommendation: keep 915. Blocked: nothing (on hold, no vacancy).

## Q10. 22 on the River: are its printed rents ordinary leases?
- Evidence: 22ontheriver.com lists 33 plans with rents ($1,020 studio to $3,721 two-bedroom). The same page says furnished units are offered by the month. No plan page says whether its rent is furnished, or for what lease length. The page is undated.
- Recommendation: ask the leasing office. Used now: plans without rents. Blocked: rents of that building.

## Q11. Not searched yet
- Nine held buildings were never properly searched, because no web search was available: Studio 622 4th St SE, UofM Flats, Ashmore Apartments, 409 University Ave SE, 1108 4th St SE, 315 11th Ave SE, 18 Arthur Ave SE, 330 5th Ave SE, 505 University Ave SE. Breton Apartments also needs a search for rents and its street number.
- The earlier "no manager found" verdicts in `third_pass.json` also rest on Bing searches. Repeat them with a normal web search before dropping anything.

## Q12. Two mixed-income buildings added
- Seven Corners Apartments (1400 2nd St S) and Karinsplass (2015 Riverside Ave), both Trellis, were first dropped as affordable housing. Seven Corners says it offers homes "to students" and limits income only on select units; Karinsplass has market-rate units with no student rule. Both are now priced and publishable.
- The pages do not say which printed rent belongs to which kind of unit. Recommendation: keep them, with that note. Blocked: nothing.

## Q13. Ox-Op, 1111 Washington Ave S: also downtown?
- Evidence: the city puts every licensed building around it in Downtown East (its own licence row has no neighborhood). No directory entry, no Reddit thread, and its site does not mention students. But it is an 11 minute walk from the West Bank, against 18 and 19 minutes for the two that were dropped.
- Recommendation: drop it under the Q7 answer. Used now: `publish_hold`. Blocked: that one building (it has rents).

- Q-night2: (1) 925 4th St SE is class LOW INCOME RENTAL at Hennepin: not_a_rental? (2) Five15 on the Park (515 15th Ave S): ~130 of 259 units low-income: partly restricted. (3) 110 E John St (UIUC) has an affordablehousingonline listing. (4) raw listings were rewritten for 75 buildings (see STATUS): rerun enrich_listings before publishing. (5) Cozē Flats, Priscilla Standish, At Home Apartments, Breton, Bader refuse scripts: see off_limits_sites.json.

- Q-night3: Fieldhouse Dinkytown rents are a ONE-TIME Chrome capture (data/minnesota/rescues/fieldhouse-dinkytown.json, 53 plans from fieldhousedinkytown.com/api/v1/floorplans/, read in Chrome 2026-12-16; scripts get a 404 shell, so refresh_listings cannot read it). The second refresh must read it again in Chrome and replace the rescue file.
- Q-night3b: enrich_listings on the 75 rewritten raw folders (roster_enrich_rewrite75.json) done 2026-12-16; build_json then failed the copy-and-compare (95 price statuses, 22 amenity counts lost) and out/ was put back. The raw listings.json of all 75 now hold the enrich result (31 listed, 44 not_publicly_listed); do not build from raw folders until the rest of the roster is re-read the same way.
