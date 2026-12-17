# Florida (UF) collection lessons, 2026-12-15

## Discovery and roster
- Florida parcel facts come from one public layer (statewide cadastral FeatureServer, `CO_NO=11` is Alachua). It gives use code, residential units, year, and one parcel per condo unit, so a condo's size is a count. Envelope queries answer in 3 s; `PHY_ADDR1 LIKE` queries take 12 s; point + distance fails (SRID error). Script: `data/florida/parcels.py`.
- A realtor's condo pages (condosingainesville.com) carry the map pin but no address. Pin + parcel envelope gave address and unit count for 13 condos that the merge had left unresolved.
- A hijacked or expired domain is a rebrand signal: livplusgainesville.com serves gambling spam because Liv+ is now Alsander GNV. The parcel owner (MCI-LIV INVESTORS) proved it.
- The UF directory is half sublet ads. Their titles become canonical names in the merge ("Highbranch 3x3 Sublet"), so `prep_roster.py` cleans names and aliases before resolutions.
- `apply_resolutions` matches full names. Names copied from a printed, cut list silently match nothing, and ALIAS_TO needs the original name, not the new one.
- A landlord can leave the market between lead and crawl: Trimark's 20 buildings still rank in Google and the UF directory, but every page redirects to "no longer offering student housing". The buyer (Hackberry Lane, "Old Row at ...") lists the new Entrata portals on one page.

## Condos
- Condo rents come from feeds, not condo pages. One county MLS rental report on a local brokerage site (iHomefinder, 300 cards) plus the managers' AppFolio and Buildium portals covers every complex. One scan, split by street address.
- The parcel layer gives the street addresses that belong to each complex. Complexes with one unit number per house (Eagle Trace, Hailey Gardens, Victoria Station) match only through that list.
- A complex can show rent today and none next week. 62 condo pins stay in place either way; `combined_listings` writes "(no active listings)".
- The same parcel group can hold several complexes (Chase Hollow, Woodsedge, Victoria Station). The subdivision line on an MLS detail page settles which is which.

## Listing sources
- A hand-written pin for a browser backend needs `extractor_type: "dom"`. With "http" the refresh fails with "error: 'entrata_pp'" (21 buildings, my mistake).
- An Entrata portal without a `/<city>/<slug>/student/` link still has `/Apartments/module/student_property_info/property[id]/<n>/student/` on its home page (Hideaway, The Row on 3rd).
- G5: `g5_sniff` gives units without rates; `g5_graphql_floorplans` with the building's own `g5-cl-...` id gives rates. The page lists sister properties' ids too, so match one rent on the building's own page before choosing.
- Hub: the Sightmap feed has 400-660 bed rows and no rent. The rents are in the rendered floor plan cards.
- A manager's single floor plan page can serve seven buildings (Circa). Detection gave all seven the same 45 rows. Check for two buildings with the same backend and url after the first refresh.
- The first crawl follows "alt" pages to local locators (swamprentals, gatorrentals). Look at the host before believing a price.

## Rent basis
- Building type sets the basis for every row. By-the-bed buildings also sell whole apartments ("3-3 (Whole Unit)" $2,412), so those rows were stored per bed. `params.basis_unit_match` / `basis_bed_match` fix it per pin.
- When the portal never says per person, a local manager's card for the same home can prove it: whole 3BR $3,222 = 3 x $1,074.
- `text_plan_live` can take a deposit for a rent (North Pointe Villas, $500).

## Running next to other campuses
- 185 tabs in the shared scrape Chrome made every render hang. Keep to 3 renders per campus: `throttled.py <step>` wraps any aggregator step with a render cap.
- A step that uses the claude CLI fails silently at the shared usage limit. Count outputs (51 of 267 amenity files were missing). `amen_det.py` reads list items and comma lists with the alias map at no token cost.
- ADD rows lack `coord_method`, `student_score` and `tier`, and `build_json` stops on them. Fill them in the roster step.

## False data caught late
- **Locator pages print their whole search-filter list.** 3,309 of 6,142 amenity terms came from gatorrentals / swamprentals pages ("Golf Simulator" on 97 of 98 buildings). Tell: many buildings with exactly 25 terms. All removed; `enrich_amenities.py` now skips locator pages. Check for terms on 80% or more of the buildings of one domain.
- `range_fallback` read an "Also in Gainesville" block and gave Aspen Ridge the rents of two sister communities. Look at any row like "1-4 Bedroom (advertised)".
- Plan images also came from locator pages. `params.drop_images: ["swamprentals.com", "gatorrentals.com"]` is on every pin.
- Google ratings: 7 of 223 listings read in the first run were a neighbour, a nursing home or a rental agency. Compare every `google_name` with the name and aliases, and look for one place id on two buildings. A merge that is split later (Bivens Cove / Tivoli) keeps the wrong place id until the roster row gets its own. The Google listing of a condo association is the building when the parcel address matches.
- `text_plan_live` prints a heading row ("4 bed / 4 bath") next to the named plan, so plans are doubled. Filter with `filtered_source` `label_match`.

## Images
- "(no image)" on a contact sheet was mostly the sheet maker: SVG plans, and RentCafe URLs with spaces. `sheets.py` quotes the URL and turns SVG into PNG with `qlmanage`.
- A card that says "Floor plan coming soon" can be an SVG with the building's logo (Old Row). Only the eye finds it.
- The first photo pass left 165 of 322 buildings under 3 photos. `photos_round3.py` (plain, then rendered; image URLs anywhere in the HTML; the manager's unit listings) brought the live set to 214 of 254 with 3 or more.

## Reddit merge and second look (2026-12-15, evening)
- **`unresolved_candidates.json` is a list of lost buildings, not noise.** The merge drops any candidate whose address is not in the local address index. 619 were there; about 20 were real complexes, and Reddit found the biggest (The Crossing at Santa Fe, 14 threads). Geocode every row that has a street address (US Census geocoder) before `select_roster`. Streets missing from the Census file too (SW 75th Ter, SW 44th Way) come from the parcel layer's centroid.
- Students keep using old names for years: The Nook is Centric on 34th, The Niche and BLVD are The Quarters, The Nine is Lark, University House is Alight. One shared street address proves a rename; the two sites rarely mention it.
- `S_LEGAL` in the parcel layer names the condo ("PRAIRIEWOOD", "WOODS EDGE SOUTH"). It settles which complex owns a street number when several share a parcel group. Envelope queries only; `PHY_ADDR1 LIKE` never returns. Saved in `legal_ranges.json`.
- One manager feed can price many condos: universityrealtyfl.appfolio.com has 53 units in about 40 buildings. When a condo has no rent, look up who manages it, then match that manager's whole feed to all buildings.
- **Test a locator's rents against buildings that have their own site.** gatorrentals.com is years old (The Laurels $889 against $1,493); swamprentals.com is current. An old rent looks exactly like a real one.
- An MLS search page needs two checks before use: robots.txt and the notice at the bottom. Two of two here ruled out our use.
- A guessed coordinate nearly went in with a new building. ADD rows take a pin only from a geocoder, the building's or manager's page, or a parcel.

- Reddit threads credited by shared words are wrong often. `data/florida/reddit_threads.py` credits exact names and aliases only; a bare "Midtown" or "the Hub" counts for no building.
- `reddit_aliases.py` also applies one-word names that are streets or districts ("39th Avenue", "Midtown", "Pine Forest"). Refuse them in `reddit_aliases_skip.json`.
- Street spelling in `address_match` needs every form: "Ter", "Terrace" and "Terr". Charleston Place had two listed units and showed none until "Terr" was added.

- Dropping a source means every output, not only `listing_config.json`: rows, photos, website links, amenities and first-pass rows in `raw/`. savvygainesville photos were still on 9 buildings after its pins were refused. `ils_hosts` in `campuses/<slug>.json` keeps a host out for good.
- A locator page without a price ("Total Rent", "$0" as plan names) is not a layout. It kept three buildings on the ready list.

- Read a brokerage site's terms page before the first photo is taken, not only robots.txt. condosingainesville.com allows all robots and forbids copying; 55 photos and 77 amenities had to come out again. Managers' AppFolio listing pages gave new photos for most of those condos.
- After removing a host, also block it in every reader of saved pages (`amen_read.py` read 41 terms back in from `raw/`).
- RentCafe sites that answer 403 to plain HTTP read fine with `rentcafe_cards` in the shared browser. A site with a move-in chooser (Towne Parc) has a direct page per term: `/flexfloorplan/<school>/<term>/S`; the term id must be renewed each year.

### After the merge, the second look and the source clean-up
332 kept = 270 ready (258 with rent) + 62 held. 2,168 rows, 1,850 priced. Aliases 455 on 224 buildings. Google about $21.38.

## Final numbers (first run, 2026-12-15)
- 501 ranked rows: 322 kept, of which 254 live and 68 held. Priced live: 238; layouts only: 16.
- 2,084 live plan or unit rows, 1,793 priced, 1,694 with a plan image. 304 configs, 303 locked.
- Photos: 214 with 3 or more, 11 with 1 or 2, 29 with none. Amenities: 207 with 5 or more, 15 with 1 to 4, 32 with none.
- Walks: 254 of 254 live. Ratings: 226 of 254 live; 7 wrong matches rejected. Google: about $20.59.
- Open: Reddit corpus, the second refresh on another day, QUESTIONS.md.
