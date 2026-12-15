# Arizona State (Tempe) collection, 2026-12-14

Campus slug `arizona_state`. Data only: nothing pushed, no RMR writes. Template: `campuses/texas_am.json`.
Run in parallel with UCF and Ohio State (same repo, same Chrome, shared Reddit profile).

## Campus config

`campuses/arizona_state.json`: center 33.4190,-111.9330 (Hayden Library), core 2.4 km, max 12 km (keeps Tempe, west
Mesa and south Scottsdale; leaves out Downtown Phoenix, 13.8 km, which serves the Downtown campus). Neighbor cities
Mesa, Scottsdale, Phoenix, Chandler, Guadalupe. Directory = RentCollegePads `asu` search (offcampushousing.asu.edu is
its white label), plain HTTP, 94 rows: lead list only.

Walk geofence: University Dr (N), Rural Rd (E), Apache Blvd (S), Mill Ave (W). ASU's own history page says the
campus "reaches Rural Road, University Drive, Mill Avenue, and Apache Boulevard". OSM's outline (2.5 x 3.0 km) also
takes in Sun Devil Stadium, the athletics fields and Karsten golf land north of University Dr up to Rio Salado and
McClintock: left out, like A&M West Campus. Apache Blvd curves NW to meet Mill at Gammage; the straight edge was
155 m off, so the bend (OSM node near College Ave, 33.41468,-111.93705) is a fifth corner, added by hand
(`campus_geofence.py` only takes streets).

Neighbourhoods (centre, radius, source in the config's `source` field): Downtown Tempe, Tempe Town Lake, Apache
Boulevard, University Drive East, Maple-Ash, Broadway, Apache Station East (to Dobson, west Mesa), North Tempe, South
Tempe. Picked by bucketing Overture residential places and the directory rows on a 0.01 degree grid (free; no Places
grid over the whole metro), then named from the State Press housing guide, homes.com neighbourhood names and the
city's own neighbourhood names.

## Lessons

- **Reddit 429 looks like "0 results".** When old.reddit rate-limits, Chrome shows its own error page: `page.goto`
  returns null, `page.url()` is `chrome-error://chromewebdata/`, the title is just `old.reddit.com` and the body says
  "HTTP ERROR 429". The first ASU run logged 18 r/ASU and 4 r/phoenix searches as `0 total ... old.reddit.com`. A
  status-only or title-only 429 check misses this (main has since added the URL and body checks). Three agents sharing
  one Reddit login need one serial queue.
- **`webtext.to_text` / `links` crashed on a malformed href** (`http://[optima_express_organizer_login]/` on one PM
  site): `urljoin` raises `ValueError`, which killed `discover_pm_sites.py` after all 319 site fetches. Fixed in shared
  code: the bad link is skipped, valid input behaves as before.
- **`enrich_site.crawl()` never fetched a locked website.** The `if seed and not b.get("website_locked")` test wrapped
  the whole crawl, so every resolution with `website_url` (89 here) came out `no_website`. Fixed in shared code: the
  lock now only skips the query-string strip. Cached metas return early, so A&M/UT are unchanged; I deleted 54 stale
  ASU metas and recrawled (ok 166 -> 168 now).
- **Amenities run during the usage limit cached thin results.** The first `enrich_amenities` pass (median 7-8) ran
  while `claude -p` was failing; the rerun after the reset gave median 20 with 0 `llm_failed`. Re-run amenities after
  any LLM outage.
- **University Pointe is 8 small buildings behind one leasing office** (919/1011/1019/1031/1122 E Lemon, 1230 E
  Lemon, 1402 S Terrace, 914 E Lemon). Places merged them on the shared address; each has its own location page.
  None show rents (Rent Manager login only): `no_public_pricing`.
- **Realtor pages posing as building sites:** Kenneth James Realty (Chesapeake) and East Valley Urban (Hayden Square)
  are for-sale brokers; their "listings" are other homes. Websites cleared in resolutions.
- **Management changes found:** The Cleo (1275 E University) moved from Asset Living (thecleotempe.com, per-bed) to
  Mark-Taylor on 2026-12-04; the Mark-Taylor CRM has no plans for it yet (config kept on `union_crm_fp`, 0 rows).
  La Paloma's domain now serves Culdesac Tempe's page (Culdesac runs it: culdesac.com/tempe/la-paloma). Suncadia is
  marketed as 505 West (Harbor Group). Camden Hayden is no longer on Camden's Tempe list (only Sotelo and Tempe).
- **Entrata's 2026 theme defeats `entrata_pp`:** it returns plan names with no prices (Modera, Warhol, Madery,
  Solaire, Culdesac, La Paloma). New `entrata_unit_cards` reads the rendered cards. Several student sites hide their
  Entrata portal on another host: `<x>.prospectportal.com/tempe/<slug>/student/` worked for Flare, Nine20, The
  Marshall, The Carmin, Lofts on 8th, Parkside; Culdesac's portal iframe was only visible in Chrome's network panel.
- **`rentcafe_ysi` returned no_rows on 4 sites that `rentcafe_cards` reads** (Murietta, Sentry, Ovation, Dolce
  Villagio). Detection froze ysi from a saved-page `rentcafe_inline` win.
- **SightMap detection took `sightmap.com/embed/api` (a literal path) as the embed id** on Tempe Vista; the real id
  came later in the page. Fixed by hand config; the regex in `detect()` should skip `api`.
- **Render-based adapters can come back empty under load.** Solaris (`text_plan_live` + render) gave 0 rows in the
  4-worker refresh and 4 rows on `--only --patch`. Retry-failed covers it.

## New adapters and options (shared `aggregator/listing_adapters.py`, all opt-in by config; detection untouched)

| Adapter | Site type | How |
|---|---|---|
| `union_crm_fp` | Union CRM / Mark-Taylor pages (`my.gounion.com`) | GET `my.gounion.com/api/v1/corporate/property/<id>/floor_plans/` with header `X-Domain: mark-taylor.com`; plan `min_rent` priced when `available > 0`. `<id>` is the `"property"` number beside `"seo_url"` in the page |
| `entrata_unit_cards` | Entrata 2026 theme | rendered page; unit cards `# / 2021 / 1 Bed, 1 Bath / 638 SqFt / A02 / Rent at $1,750`, plan cards `Name / 2 Bed, 1 Bath, 837 SqFt / Starting from $1,299/month`, and `Name / Studio / / 1 Bath / — / 600 sq. ft / $927 – $1,030/month` |
| `field_plan_cards` | marketapts.com template; manager pages | labelled lines `Sq Feet: / Bedrooms: / Bathrooms: / Deposit: / $ 1079.00 / per month` or `Bed(s): / Bath(s): / SqFt: / Rent: $a - $b`; deposits skipped |
| `stacked_plan_lines` | site-builder cards, one fact per line | `2 Bed / | / 2 Bath / 950 Sq. Ft. / Starting at / $1,299`; label-value `Price / $1100 & up / Beds / 1`; `params.price_before` for cards that print the price first (505 West) |
| `hyphen_plan_lines` | small static sites | `Spacious 1-Bedroom, 1-Bath` then `$1,455 / month` |
| `text_plan_live` `params.render` | plan cards drawn by script | read `_rendered(url)` instead of plain HTTP |

## Layouts seen, no adapter yet

| Marker / where it shows | Where the data really is | How to read it | Seen on |
|---|---|---|---|
| WordPress table: header lines `BEDROOM / BATH / FLR / EXTERIOR SF SM / M 2 / monthly payments / RE TAX` | server-rendered table, plain HTTP | values follow the header block in the same order (`2 / 2 / 1, 2 or 3 / 928 / 86 / $1299`); one table per plan | Tempe Terrace Apartments |
| Old RentCafe template (`floorplans.aspx`, `Rent Call for Details`) with prices only in a home-page promo (`Studios as low as $899`) | home page text only | `advertised_range` reads saved pages only; a live variant would read the home page | Grandes Cortes, Vue Nineteen01 |
| Rent Manager TWA (`<x>.twa.rentmanager.com/ApplyNow?propertyID=`) | behind applicant login | none public | University Pointe (8 buildings) |

## Plan images (eye check, 2026-12-14)

126 buildings, 627 images looked at (up to 8 per building, out of 1,158 unique URLs): 602 good, 24 flagged, 1 failed
download. Not fixed in data (no per-campus image override exists); listed for the publisher review:
- photos or placeholders, not plans: Yugo Tempe Villas (room photos), Axio (exterior), The Harlow (interiors), Red Sea
  Grove (interior), University Pointe (interior on the no-pricing placeholder row), Culdesac Cholla (photo; download
  returns HTML), Tempe Villa and Polanco (RentCafe `NoImage`), Willow Creek 1X1-650, The Regency C and Hayden Lane
  (both "coming soon");
- wrong plan: Ascent on Spence (one 1-bed drawing on 2-bed plans A and C), Agave (Suite uses the STUDIO drawing), Rise
  at the Retreat ("Waitlist" rows show a living room only), Lofts on 8th (rooftop level only), Redpoint (Cottage uses
  the Duplex drawing);
- maybe wrong beds (low confidence): The Retreat at Rio Salado Chase/Turner and Dwell Papago/Hayden (0 bed, drawings
  show a walled bedroom).
- RentCafe `dmslivecafe` image URLs carry raw spaces (19 URLs, 6 buildings); browsers cope, Python urllib does not.

Label problems seen on the sheets: 16 SightMap buildings have raw JSON plan names (`{"name":"A1","provider_id":..}`,
reported to main: shared extractor); Rise48 sites print `Waitlist` where the plan name goes (the name is the link two
lines up); Westmount "Explore more options"; Willow Creek STDO-405 beds=1 (studio).

## Final numbers (2026-12-14)

- **Discovery:**
  - 369 merged candidates (Overture 116, Places grid, RCP lead list, PM sites, Reddit 17 located), 321 ranked.
  - Roster 221: 178 apartment, 37 condo, 6 student housing; tier A 98 / B 70 / C 54 (one `dorm`-typed row is private).
- **Resolutions:**
  - ADD 60, KEEP 20, ALIAS_TO 4.
  - REJECT 40. Reasons: university-owned housing; income-restricted (Encore on Farmer, Desert Willow, Apache ASL Trails); out of range Reddit names (Del Coronado, Arcadia Cove, Finisterra, Visconti, Glen at Mesa); closed/renamed (Sonoran Ridge is now Nexa); non-residential; duplicates.
  - Held: none.
- **Completeness vs the RCP lead list:**
  - 11 "missing": The Cleo, SoL and Nexa are in the roster under other names.
  - The other 8 are single-unit addresses or outside 12 km.
- **Listing configs:** 178 buildings, 81 locked (live-verified today). Outcome:
  - 148 ok with rows;
  - 28 no public pricing (University Pointe x8, HOA condo sites, call-for-details sites);
  - 2 failed with reasons: Venture on Wilson has no AppFolio vacancy today; The Cleo is in the Mark-Taylor CRM with no plans yet;
  - 0 frozen rescues, 0 saved-page configs.
  - Not configured: 41 no-website buildings; Tempe Terrace (table layout, no adapter); Camden Hayden (not on Camden's site).
- **Plans:**
  - 2762 rows, 2341 priced, 2413 with a plan image.
  - 148 buildings priced, 126 with plan images.
  - Two refresh passes the same day agree (2790 rows each, same failures); no second-day refresh.
- **Walks and ratings:** walks 222/222 (Routes, polygon edges); Google ratings 208/222.
- **Google spend: $19.62 of $25.**

  | Endpoint | Calls | Cost |
  |---|---|---|
  | searchNearby | 182 | $6.37 |
  | searchText | 216 | $7.56 |
  | routes_walk | 222 | $1.11 |
  | details_rating | 213 | $4.26 |
  | searchText_rating | 9 | $0.32 |

- **Reddit (main's serial queue):**
  - 40 queries (18 r/ASU, 18 r/Tempe, 4 r/phoenix).
  - The first run had 22 zero-result queries, all 429s; the rerun was clean.
  - Corpus: 1973 posts, 214 threads with comments.
  - discover_reddit: 274 threads, 250 distinct names, 17 located.
- **Shared-file edits (backups in the agent scratchpad):**
  - `aggregator/webtext.py`: urljoin guard.
  - `aggregator/enrich_site.py`: a locked website is now crawled.
  - `aggregator/listing_adapters.py`: new opt-in adapters listed above; detection untouched.
- **Photos (`out/photos.json`, every building eye-checked):**
  - 166 buildings have 3+ photos (717 total); 7 have 1-2; 48 have none.
  - Why the 48 have none: 40 `no_site_found`, 3 `site_blocked` (250 Rio 401, Parkview 500, Atrium bad cert), 3 `site_has_no_photos`, 2 `only_stock` (Parkside, The Regency), 1 `wrong_entity` (Camden Hayden: Camden's page shows other cities' properties).
  - Removed by eye: stock, campus and skyline shots, logo overlays, renderings of open buildings, duplicates, and other properties' photos (Camden, Culdesac on La Paloma, the University Pointe shared pool hero).
  - Re-host at publish: Bradford (Google Sites links expire), Vale (http only). Shorehaven refuses curl.
  - Playbook suggestions:
    - `building_photos.py` should undo RentCafe/Cloudinary crop transforms (510x115 crops fail the gate; this lost Ascent, Cityscape, Sofia, Villatree).
    - `image_gate` should allow http-only hosts.
    - Contact sheets with one row per building, 5 photos, 6 buildings per sheet are faster to check.
- **Open questions for Elijah:**
  - Samuel: roster says open, but the site shows only renderings.
  - Yugo Tempe Terrace and Yugo Tempe Villas share an address and photos: duplicate?
  - Camden Hayden: not on Camden's site (sold or renamed?).
  - The Cleo: management handover; no plans yet.
  - University Pointe: 8 buildings, no public rents.
  - Exclusions: ASU-owned housing, and income-restricted housing (Encore, Desert Willow, Apache ASL Trails).
  - Radius: 12 km.
- **Publish needs:**
  - rate-my-rent campus code and PROFILE_CAMPUSES entry.
  - Map-team pins.
  - Publisher review of the flagged plan images (above) and the junk plan names (Rise48 `Waitlist`, Westmount "Explore more options").
