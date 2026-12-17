# Michigan State (East Lansing) collection, 2026-12-15 and 16

Campus slug `michigan_state`. Data only: nothing pushed, published or committed. Open: a second refresh on another day.

## Numbers

- 365 ranked rows, each decided by hand; 233 buildings in the roster (209 apartment, 14 co-op, 8 condo, 2 student housing). Reasons for the rows left out are in `resolutions.json`.
- 194 locked listing configs. 1,742 rows, 877 priced (758 whole apartment, 119 per bed). Complete units file: `out/units_2026-12-15.json`.
- 128 buildings priced, 66 with layouts but no rent, 39 with neither.
- 194 ready, 39 held (`holds.json`): 18 bot check, 21 others.
- Double check of the 105 buildings without a rent: see `double_check_results.json`; `double_check_verify.py` shows "not earned 0".
- Plan images: 306 different ones in 62 buildings, all looked at; 30 were photos or "coming soon" cards and are blank now.
- Photos: 142 buildings with 3 or more, 21 with 1 or 2, 70 with none (`photo_reasons.json`). Amenities: 178 buildings, median 8.
- Walks 233 of 233. Ratings: 178 kept, 4 refused by eye.
- Google spend $19.38: searchText 238 / $8.33, searchNearby 125 / $4.38, details 177 / $3.54, rating search 56 / $1.96, walks 235 / $1.17.

## Campus config

Geofence: Grand River Ave, Bogue St, Wilson Rd, Harrison Rd, Michigan Ave. 16 areas, each with a source. Two counties: Ingham has a public parcel layer
with owners, Clinton has outlines only. East Lansing licenses rentals but publishes no list.

## Lessons

- **A bot check on a building's site is not the end.** Look for the building on its manager's own site. Greystar's property pages gave 17 live rents for
  The View on Collins, and Morleigh's gave rents for Blue Spruce. Four buildings left the blocked list this way (`greystar_page`).
- **Read the manager's whole portfolio again at the end.** Morleigh moved its pages to `/properties-1/`, so the first pass saw 404s and I noted "no page".
  The second look gave 10 buildings with rents, and corrected an address (Kimberly House is 1111 Kimberly Dr, not 1019).
- **DTN's portal is blocked but its unit maps are not.** Each building has a Wix site whose `/availability` page frames a SightMap. Sister buildings
  share a map, so plans must be split by name, and the label "rate per person" stands beside whole-apartment prices (`sightmap_shared`).
- **404 is not a block.** `render_clean.js` exits with 7 for a 404 as well as for a refusal. My guard read that as a bot check and blocked 36 good
  sites. Only 403, 429, 5xx and challenge pages may block a host.
- **Amenity extraction fails silently at the CLI usage limit.** `enrich_amenities.py` saves nothing for that building and goes on. Compare the buildings
  that have a saved page with those that have an `amenities.json` after every run.
- **Compare each building's website with its rent page.** Two complexes still carried the manager's home page as their site, so they had no amenities or
  photos, although their rent pin already pointed to the building's own site.
- **Reddit counts from partial names are badly inflated.** 53 buildings changed when only whole names counted ("Abbot" gave three buildings 9 threads each).
  A bare name can also mean another building: "The Lodges" in threads is the large complex, not DTN's 14-unit building of that exact name.
- **A photo can pass for a floor plan.** 30 of 336 plan images were exteriors, gyms or bedrooms. `after_refresh.py` blanks them; run it after each refresh.
- **Look at photos of buildings on one shared manager page.** Hudgins and Gillespie show all their buildings on one page, so each building had its
  sisters' photos.
- **An owner claim needs the parcel record.** I wrote that two neighbours had one owner; the parcel layer shows two.
- **Log which searches were really answered.** A refused WebSearch looks like a normal result. `ws_extract.py` rebuilds the list from the transcript, and
  `gen_double_check.py` takes searches only from it.

## Order for the next refresh

`refresh_listings.py` (through `guard.py`), `after_refresh.py`, `write_listings.py`, `gen_holds.py`, `run_msu_roster.sh`, `build_json.py`, then
`photo_finish.py` and `fix_ratings.py` if photos or ratings were read again.
