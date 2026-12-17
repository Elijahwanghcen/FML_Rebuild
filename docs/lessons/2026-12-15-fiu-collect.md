# FIU (Modesto A. Maidique Campus, Miami) data collection, 2026-12-15

Data collection only; nothing was published. Reddit is merged (last section). The second refresh has to run on another day.

## Numbers
- Discovery: 434 records -> 347 buildings -> 321 ranked. 52 kept, 269 dropped or merged: 130 condo/HOA, 87 out of area, 16 single units, 16 not rentals, 13 restricted housing, 5 aliases, 2 duplicate names.
- Of the 52: 34 are ready (33 with rent, Identity Miami layouts only) and 18 are on `publish_hold`.
- Holds: 14 have no site or manager page found; Giovanna and The Trail Lofts have a page without rent or plans; The Flagler's only rent looks outdated; Casa Luna's site does not resolve.
- 34 locked live configs, no rescues. Refresh: 34 ok, 0 failed, 793 rows, 679 priced, 716 with a plan image.
- Unpriced passes, all run with their searches logged, except three third-pass rows with no search of their own (Fontainebleau Milton, International Club, Lago Club). Second pass (28 buildings): 14 not found, 7 blocked bot check, 3 site no prices, 2 layouts only, 2 priced source. Local realtor pass (26): 8 listing site only, 8 not found, 5 blocked bot check, 3 site no prices, 1 layouts only, 1 priced source. Manager-first pass (26): 14 not found, 7 blocked bot check, 3 site no prices, 1 layouts only, 1 priced source. A bot-checked building was searched for other companies' pages, but its own site stayed unread. The first version of the last two passes had one shared note for 19 buildings and had not been run per building; the rerun found Sweetwater House's rent and The Flagler's outdated one.
- Walks 52 of 52; ratings 42 of 52. Google spend $8.94 (searchNearby 5.95, searchText 1.51, place details 0.80, rating search 0.42, walking routes 0.26).

## Was the search exhausted?
For 5 km: yes, as far as public sources go. For 5-8.5 km: no, that ring was cut by a scope rule (QUESTIONS.md item 10).

| Source | Candidates | Ranked rows it supports | Of those kept |
|---|---|---|---|
| County parcels + own-site finds (`cand_manual`) | 50 | 50 | 49 |
| Google Places, nearby + text | 721 | 291 | 39 |
| FIU off-campus directory (lead list) | 16 | 7 | 7 |
| Overture places | 262 | 24 | 4 |
| Local manager sites (12 sites with results) | 556 | 12 | 4 |
| Reddit (r/FIU, r/Miami; 641 posts read) | 56 names | 12 | 12 |

Places is mostly personal map pins, condo associations and shops, hence 291 in and 39 kept. The manager crawl added no building that was not already known. (Rows overlap: one building can have several sources.)

Independent check: the county has 88 parcels with 10+ units within 5 km. Each was traced (`data/fiu/parcel_audit.py`): they are kept buildings or their extra parcels, assisted or senior housing, FIU housing, hotels and other non-rentals, or small buildings with no page (QUESTIONS.md item 6). The audit corrected one record: 1062 NW 87th Ave (360 units) had been dropped as a "single unit" and is Doral View's second phase. It found no missing large rental.

Drops by reason (269): condo or HOA, individually owned 130; beyond 5 km with no FIU tie 87 (24 of them managed communities, the rest condos, small buildings and stray pins); personal pin or single unit 16; university housing, office or other business 16; income-restricted, senior or special-population 13; alias of a kept building 5; duplicate name 2.

Restricted housing seen on parcels but never a candidate: Sweetwater Towers (10750 SW 4th St, 100 units) and West Dade II (10305-10375 SW 40th St, about 180 units), both fully assisted in the Shimberg list.

## Geofence
Hand-drawn polygon: SW 8th St (north), SW 107th Ave (east), SW 17th St (south), a line near SW 113th Ave (west). It leaves out the arena, stadium, sports fields and support buildings, because a walk to those is not a walk to class.

## What is different about a commuter campus
1. **Fewer than 150 is the real answer.** County parcels (free, complete) were the check: every multifamily parcel of 10+ units within 5 km was listed; the 77 that matched no known building were searched by address (12 identified, 35 name only, 30 nothing found). What is left over is individually owned condos (171 communities of 40+ units) and small buildings with no public page.
2. **Scope rule used:** up to 5 km, real rentals of 10+ units; 5 to 8.5 km only with evidence of an FIU tie (own site names FIU, FIU directory).
3. **Florida public data worth reusing:** Miami-Dade parcel service (names, units, condo flag, owner) and the Shimberg assisted-housing list (drops restricted housing by address, not by guess). The parcel service pages: follow `exceededTransferLimit`, or it silently stops early.
4. **Florida realtor sites are not an open source here.** They carry MLS data whose notice limits it to consumers' personal use, and robots.txt can disallow the listing paths. Check both before reading a listing page. None is used for FIU.

## Bot checks
The shared tools retry a bot-checked page in the scrape Chrome, then with a saved clearance profile, then in a visible window. For FIU that ladder was off (`data/fiu/env.sh`, `data/fiu/guard/`): a refused host is recorded in `blocked_hosts.json` and skipped. Cost: 7 held buildings. Elijah decides how to get those.

## Mistakes caught by looking
- **Manager gallery page = wrong building.** Iberia Plaza's automatic photos came from a manager gallery covering 12 communities; only one photo is Iberia. Check the heading above the image.
- **A listing photo and "coming soon" cards posed as plans** (Coral Haven, MiLine, Green Briar). New pin flags `drop_images` / `drop_rows`.
- **Plan images can be dead while rows look fine:** Valencia's 19 image links answered 404. A contact sheet shows it; a count does not.
- **A manager's portal index page can say "Page Not Enabled" while its per-property page works** (ResMan `a=...&p=...`). Westwood and Springtree were nearly marked "no public rent". Take the link from the property page.
- **Google walking times can be badly long across expressways:** Atala 7.2 mi against 2.3 mi on OpenStreetMap; also Upland Park, Valencia at Doral, Doral West. The pins are right. Stored as Google gave them; treat these four as overstated.
- Upland Park's own photos look like renderings (new building). Replace them when real ones appear.
- `buildings.json` `price_status` is the first crawl's value and lags behind the refresh; use `units_<date>.json` for priced counts.

## New readers and flags (PLAYBOOK Part 2 section 4)
`amli_floorplans`, `wp_floorplan_cpt` (AgencyFIFTY3 WordPress), `params.drop_images`, `params.drop_rows`, `inventory_models` `params.image_base`. All opt-in by pin; `detect()` unchanged.

## Added after the audit
- **Check drops against the parcel's unit count.** A map pin named "Town Apartments" looked like one flat; the parcel beside it has 360 units.
- **A manager's "vacancies" page is the whole portfolio.** The Flagler's crawl followed one to an apartment in New Brunswick, NJ, and stored its amenities. Removed. `enrich_site` should not take `fpdetail` from a page whose address differs.
- The network drop around 02:30 on 12-15 left no false refusals: `blocked_hosts.json` was last written at 01:53, and only real HTTP refusals are in it. casalunaapts.com (no DNS) and thebirchwoods.net (TLS error) failed again after it came back.
- **Ask a search helper to log its queries per building.** Without that, "nothing found" and "not searched" look the same.
- **Area polygons drop rows silently.** `select_roster` cut 27 of 346 merged rows with no entry in `resolutions.json`: 6 dorm rows (five FIU halls and a duplicate of The One) and 21 outside the named areas. Seven of those are managed rentals. Five had a readable site with no FIU mention, one refused (Cherry Grove), one does not resolve (Sole). Read that difference by hand.

## Reddit merge (2026-12-15, afternoon)
- 44 names were not in the roster: 11 became aliases, 2 became buildings, 29 were dropped, "Vista" was matched but not stored, "Spanish Lakes" stayed unresolved. Every decision is in `data/fiu/reddit_decisions.json`. No paid lookups.
- **Added:** Waterford Point (244 units, 8 layouts, 6 priced) and Alameda West (on hold, site refuses automated visits). Both are in the 5-8.5 km ring. Waterford Point was missing from Google, Overture and the FIU directory; only a county parcel 8.3 km out showed it, without a name.
- **An odd name can be an old name.** "Vista Verde at Westchester" is Advenir at University Park before its 2018 sale.
- **One building sat in our lists twice.** "Sole" (6320 SW 8th St, dead site) was Alameda West, formerly Soleste Alameda. Compare addresses before writing a site off as dead.
- **`select_roster` gives Reddit credit on part of a name.** "Vista" credited Vista Del Lago IV, and a "... West" name credited Green Briar West and 7 West. `fix_rows.py` removes those three. Check `reddit_threads` by eye after every merge.
- `floorplan_tiles` now reads `data-beds="S"` as a studio. It stored a blank before. Ohio State also uses this reader; its next refresh may fill blank studio bed counts.
- The thread search can quote other campuses: The Verge (UCF) and The Standard (University of Miami) came from comparison posts.

## Deep pass on the 25 unpriced buildings (2026-12-15, evening)
- No building became priced in this pass (changed later the same day, see the last section). Six have rents on their own sites, but those sites refuse automated visits (QUESTIONS.md items 1, 14 and 15).
- **A 403 hid a wrong website.** summergroveapts.com was recorded as Summer Grove's blocked site; it belongs to Summergrove in Bowling Green, Ohio. A site that cannot be read is also a site whose address was never checked. Mark its website as unconfirmed.
- **The county parcel settles a near-miss address.** Look up both numbers: if only one has a parcel and its owner carries the community's name, it is the same place.
- The Trail Lofts (1010 SW 69th Ave) and Advenir at Ludlam Trail (1040 SW 70th Ave) are different parcels and owners. Do not share rents between them.

## Sites that answer scripts with 403 but load in a browser (2026-12-15, after Elijah's answer)
- All seven loaded on the first try: HTTP 200, no bot check. 73 rows, 40 priced. All seven are released.
- **The shared scrape Chrome already held Cloudflare clearance cookies** for advenirliving.com and prospectportal.com. A page that loads there proves nothing about the site letting us in. `render_clean.js` uses a fresh context with no cookies, no user-agent override and no retry, and exits with code 7 at any refusal.
- The standard ladder in `listing_adapters.py` (saved profile, then a visible window that waits on a challenge) was not used for these sites.
- **United Property Management prints the rent after its current special.** "From $2,048" at Royal Palms has a standard rent of $2,327. The printed rent is stored; the standard rent is in the availability note.
- A studio card on that template prints no bath count. Compare the row count with the card count before pinning (17 cards, 16 rows).
- Amenity words that matched wrongly: racquetball as pickleball/tennis, "cable ready" as cable included, cyber cafe as game room.
