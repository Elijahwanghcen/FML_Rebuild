# Penn State, University Park (penn_state) collection, 2026-12-15 and 16 (data only, nothing pushed)

## Final numbers

- **Roster 261 buildings** (229 apartment, 31 student housing, 1 co-op). 316 candidates after merging the sources: 261 kept, 48 left out, 7 merged into another row.
  Left out: run by the university 10, offices and organisations 10, single-unit or personal pins 5, and the rest one by one in `resolutions.json`
  (income-restricted, senior, owner condominiums with no rental source, fraternity co-op, motel, shelter, leasing offices).
- **Held 62** (`publish_hold`): no rent and no layout from a source we may use. Reasons per building in `holds.json`.
- **Configs:** 208 live and locked, 0 rescue, 53 without a pin. 1,021 rows in `out/units_2026-12-15.json` (the only dated units file; every script and the build read it).
- **Priced 184 of 261.** 53 of them show only prices of plans already leased (the manager still prints them). Layouts only 15. Held 62.
- **Plans:** 1,021 rows, 899 priced (268 leased), 590 with a plan image. Rent basis: 368 per person, the rest whole unit.
- **Amenities:** 185 of 261, median 6.
- **Photos:** 693 in `out/photos.json`, all seen on contact sheets. 3 or more: 140 buildings. 1 or 2: 36. None: 85 (reasons in `photo_reasons.json`; 40 of them have no page of their own or a blocked one).
- **Walks** 261, **ratings** 108 kept, 10 refused by eye (office, shop or neighbour).
- **Aliases** 275 on 161 buildings.
- **Google $16.42 of $30:** rating text search 4.59, searchText 4.31, searchNearby 3.57, rating details 2.64, walks 1.31.
- **Geofence:** N Atherton St, W Park Ave, Bigler Rd, Pollock Rd, Shortlidge Rd, E College Ave. Classroom core only. The engineering buildings west of Atherton are outside, so west-side walks can read a few minutes long.

## Buildings without rent: the double check

77 buildings: 24 without a site, 53 with a site or manager but no rent (15 of those have layouts).
- 44 had all four steps done. 17 truly not found (no source after 3 or more searches each). 24 have a known manager who shows no rent.
- 16 blocked (3 hosts). 5 identity cases (3 duplicates, 2 open).
- 16 were not searched by name: 6 blocked ones and 10 with layouts. The WebSearch budget ran out. Their managers' lists were read whole.
- Found by this stage: 203 E Fairmount, $2,120. The portal writes "203 E. Fairmount, APT 219" with no "Ave", so the address filter had dropped it.

## What worked

- Seven managers hold more than half of the roster (ARPM 53, Apartment Store 25, Continental 15, PMI 15, Westside Village 14, Nevins 13, Brickwork 11). Reading each list whole gave the roster. Pins: ARPM table 43, Apartment Store 25, AppFolio 30, hand-checked page rows 80.
- Centre County address points and parcels give unit counts for every row. `address_named_stock` is on: 76 of 261 rows are named by street address.
- Reddit named Hendricks Investments, a manager no list had. It gave rents for two buildings and layouts for three.
- New opt-in readers and options, rows in PLAYBOOK Part 2 section 4: `arpm_floor_table`, `aptstore_catalog`, `price_match` for `appfolio_units`, `delay_s` for `text_rows`.

## Traps

- **A step list is not proof of a search.** The first double check marked 40 buildings done too generously; `double_check_verify.py` caught it. The second round ran the missing searches and logged each query (`double_check_more.py`). Log the query when you run it, then derive the steps from the log.
- **Look in what you already have before searching.** `step4_portfolio.py` looks for every address and old name in all 907 saved manager pages. Free, and it showed that PMI's "Keystone Building" is in Bellefonte, not the one on W College Ave.
- AppFolio addresses drop the street type. Match on number and street name.
- Long crawl delays (apartmentstore.com 600 s, arpm.com 10 s) are fine when the queue starts in the first hour. Queue pictures together with pages.
- The photo gate calls a picture with a flat border a plan. ARPM pads its photos with a brand bar, so whole buildings came out empty; `photos_run.py` lets ARPM pictures through unless the name is a plan, then the eye check decides.
- ARPM prints 150 px thumbnails. The photo gate refuses them; the originals are one name change away (drop `-150x150`). File names can carry two suffixes (`-scaled-1170x785`): strip size first, then `-scaled`.
- Photos carry banners ("RENTED FOR 2027-28", "SPRING SEMESTER AVAILABILITY!"), logos, dogs and campus shots. 64 were removed by eye.
- The note text decides the rent basis in one reader ("per person" inside a note). See PLAYBOOK Part 2 section 4.
- Rows hidden in HTML comments are old (Hendricks).
- The county's count for Fraser Centre (481) is hotel and condominium points, not flats. A sale listing says 26 homes.
- A shared Chrome fault gave empty pages early on: after the fix, re-reading changed 21 buildings.

## Not settled

See `data/penn_state/QUESTIONS.md`. Nothing is published. Publishing needs the campus code in rate-my-rent, map pins from the map team, a publisher review, and `publish_hold` removed per building. No second refresh was made.
