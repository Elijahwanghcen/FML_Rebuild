# Postmortem: buildings left unpriced by the first pass (ASU, UCF, Ohio State, 2026-12-14)

## Question

After the three campus collections, 127 of 505 buildings had no rent (ASU 73, UCF 25, OSU 29). A second pass, searching
each building in a browser under its name plus the college, found an allowed rent source for 32 of them. A later layout
survey found one more, Villa Valencia: 33 in all. Were these misses one-off bad luck, or does the system need to change?

**Answer: mostly the system.** 20 of the 33 were on a site we already had. A reader was missing, the wrong reader was
accepted, or the price sat one link away. The other 13 needed a source the discovery step never looks for: a manager's
portfolio page, a local realtor's listing for a condo, the building's own page instead of its corporate parent's, or a
locator. Separately, 24 buildings that publish floor plans but no prices had stored generic rows ("2 bed / 2 bath") with
no plan names and no images, even though their sites show the layouts. That is a system gap too.

## Evidence

Sources: `data/<campus>/pricing_second_pass.json` (one verdict per building, with url, how the price is shown and samples),
`data/<campus>/layout_only_survey.json`, and the first-pass configs in `listing_config.json`.

### The 33 found sources, by why the first pass missed them

| Cause | n | Buildings | System or one-off |
|---|---|---|---|
| A. Layout with no reader (most already in "Layouts seen, no adapter yet") | 10 | Ashton, Alafaya Woods (UDR JSON), Phoenix, Liv (Entrata fee cards), Advenir (Entrata), Indigo (McKinley), NorthView (tabbed university rates), Villa Valencia (ZRS), The Blake (JSON-LD plans with no price; price in the card text), Tempe Terrace (rate table) | System: reader catalog |
| B. Feed or reader returned nothing or no price, the page printed a range or "from" price, and nothing fell back to it | 7 | Stadium View, Kenny Road (AppFolio feed empty today), Riverview ("starting at"), Boardwalk ("$849 per room"), Arden Villas (wrong backend, `entrata_pp` on a Webflow site), Grandes Cortes (home-page banner), 525 Town Lake (/lease/ page) | **System: no range fallback** |
| C. Price one link away: leasing portal or PDF | 3 | Summerlin (own site → SecureCafe portal, 403 to plain HTTP), Vista at Winter Park (own site → ResMan portal), Colony Club (scanned PDF brochure; needs OCR) | **System: the crawler doesn't follow Apply / availability / brochure links** |
| D. Source on a manager's portfolio page, the building has no site of its own | 5 | Echo, Moda, The Modern (Zendoor), Apache Lofts (Acoraam/AppFolio), Sonnenblick (KRG) | **System: discovery doesn't search manager portfolios** |
| E. Condo or townhome rented through local realtors | 6 | Hayden Square, North Shore (Kenneth James), Commons on Lemon (Weichert), Waterford Landing, Windmill Point (Florida Home Group), Royal Vista | Policy and system: no realtor step for condos |
| F. Corporate parent page used instead of the building's own site | 1 | The Cleo (Mark-Taylor page → thecleotempe.com) | System: prefer the building's own domain |
| G. Locator (borderline) | 1 | Riverwind (407apartments.com, marked `local_apartment_locator`) | Policy: is a locator allowed? |

Wrong "no public pricing" labels: 5 of the 33 had been labelled `no_public_pricing` by hand or by a rule while prices were
on the page: Grandes Cortes, 525 Town Lake, Villa Valencia, Riverwind and Commons on Lemon. Each was decided from one page
(usually /floorplans), without checking the home page or the portal.

### The 40 "site, no prices" buildings and layouts

- 24 now carry named plans with layout images, labelled "Call for pricing" (146 plans), through the new `plan_gallery`
  reader and the `unpriced_label` hook.
- Before this, the generic `text_plan_live` reader picked up only bed/bath headings, and `plan_images` couldn't attach images
  to unnamed rows. Wilson Place went from 3 generic rows to 12 named plans.
- The rest have no layouts to capture: contact form only, an empty widget, plans only in PDFs, or a dead site (see
  `layout_only_survey.json`).

### The ones still unpriced, and why that is not a miss

| Verdict | n | Meaning |
|---|---|---|
| ils_only | 35 | The building rents, but only listing sites (Apartments.com, Zillow, ...) show prices; banned as a source. Mostly small older complexes with no website, owner-rented condos, dead or broken sites, and manager sites without rents. |
| not_found | 11 (ASU) | Only 2 returned nothing in search. The rest: bot check (Roosevelt Place), certificate errors (The Vale), identity mismatch (Del Sol), left the manager's portfolio (Camden Hayden), only single-unit sale pages (Bryn Mawr, Joshua Square, Kenneth Place), stale manager listing (Silverwood), units for sale (Decco 121). |
| not_a_rental | 9 | HOA-only sites, sold out, closing, converted to a university hall (The Point on Lane), subsidized housing. **These should have been dropped at the roster check.** |

## What changed in this pass (done)

- **13 new opt-in backends** in `aggregator/listing_adapters_extra.py`: `text_rows` (ranges, "from", cards; rendered page or
  PDF OCR; `prefer`/`fallback` chaining), `udr_floorplans`, `resman_portal`, `rates_table_rows`, `zrs_fp_cards`,
  `sierra_idx_listings`, `weichert_listings`, `realtor_unit_pages` and `krg_units`, plus the OSU and ASU agents' backends.
  None changes `detect()`. UT and A&M rows were checked identical.
- `plan_gallery` (`aggregator/layout_only.py`), the `params.unpriced_label` hook, and `convert()` keeping a row's own
  `price_label` when there's no price.
- Realtor and manager unit readers return a "no active listings" row instead of failing when nothing is listed.
- Catalog rows moved into `docs/PLAYBOOK.md (Part 2)` §4.

## System updates recommended

Ranked by how many of the 33 each would have caught automatically. Status as of 2026-12-15:

| # | Update | Status |
|---|---|---|
| 1 | Range fallback in `extract()` | **Done 12-15** (`price_fallback.py`, `post_fallbacks()` in `extract()`; refresh: unlocked pins only, locked opt-in `params.range_fallback`). Caught 5 of 33 alone, 6 more on a hop page (11); 0 false prices |
| 2 | Follow one hop to Apply / Availability / portal hosts | **Done 12-15** (`hop_targets()` / `hop()`, max 6 pages, never ILS, locator, application, sign-in or contact pages). Caught 5 of 33 through a portal adapter, 6 more with the range read on the hop page; 1 of 4 third-pass portal finds (MRI) |
| 3 | Evidence for `no_public_pricing` | **Done 12-15** (`evidence()`, `no_pricing_evidence.py`, refresh report section, 30-day recheck). 0 of 24 current labels have a valid quote; old pins listed as "unverified", rows unchanged |
| 4 | Stage 2c second-pass search | **Done as process**: NEW_CAMPUS_RUNBOOK Stage 2b, now three passes (second, local realtor, manager-first) |
| 5 | Prefer the building's own domain | **Done 12-15** (`enrich_site.pick_seed`; locked website stays). Moves 15 seeds on 5 campuses; The Cleo now crawls thecleotempe.com, but its prices sit on per-plan pages, so 0 of 1 priced automatically |
| 6 | Not-a-rental checks at the roster stage | **Done as rules**: NEW_CAMPUS_RUNBOOK Stage 1 step 5, PLAYBOOK Part 1 §5a-3 (checked by the agent, not automated) |
| 7 | Always capture layouts | **Done for these campuses** (`plan_gallery`, `unpriced_label`, `pdf_plan_links`); QC flag **done 12-15** (`layout_qc()`, `coverage_flags` + refresh report "Layout QC": 41 pins flagged today on 5 campuses) |
| 8 | Locator policy | **Done 12-15**: last fallback only (Elijah). `common.is_locator()`; `is_ils` no longer blocks locators; ranked last; pin gets `source_type: "locator"`. Riverwind has its own site, so its locator pin is flagged for replacement (not rewritten) |

1. **Range fallback before "unpriced" (B: 7, part of A).** When the chosen adapter gives 0 priced rows, run a `text_rows`
   range scan (rent range / starting at / as low as / per room) over the saved home and floor-plans pages before giving up.
   The row is labelled `advertised_range` or `advertised_from`. This belongs in `extract()`, after every adapter, like
   `attach_images`.
2. **Follow one hop (C: 3).** From the property site, follow links whose text or host says Apply / Availability /
   See units / Floor plans PDF / brochure, or that go to a known portal host (securecafe, rentcafe, myresman, entrata,
   prospectportal, appfolio). Try those pages with the same detection. Scanned PDFs go through OCR.
3. **"no_public_pricing" needs evidence (5 wrong labels).** The label is only valid with a quoted phrase ("Call for
   pricing", "Contact us for rates"), checked on the home page and the floor-plans page, plus a check that no portal link
   exists. Store the quote and its date in the config. The refresh report lists them, and they are rechecked monthly.
4. **Stage 2c, second-pass search (D, E, F, G: 13).** For every building still unpriced after Stage 2, a cheap model
   (Sonnet) searches "<name> <college>" and "<name> <city> apartments" and records `pricing_second_pass.json`. Allowed
   sources: property site, portal, manager portfolio, local realtor (condos), university. This pass took about 15 min per
   campus. Add it to `docs/NEW_CAMPUS_RUNBOOK.md` between Stage 2 and Stage 3.
5. **Prefer the building's own domain (F).** When a building has its own site and a corporate page, crawl the own site
   first.
6. **Not-a-rental checks at the roster stage (9 buildings).** HOA-only sites (sign-in, board, dues, documents), "sold out"
   or "for sale", closure notices, university-hall conversions, subsidized or income-restricted wording. These go to a
   REJECT reason in `resolutions.json` before enrichment, so nobody spends time pricing them.
7. **Always capture layouts (24 buildings).** A building whose site shows named plans must end with named rows, even
   without prices. Add a QC flag to the refresh report: "page shows N plan images, rows have no names".
8. **Locator policy (G).** Decide whether local locators (407apartments) count. If not, add them to `is_ils()`.

### Measured (2026-12-15)

Fixes 1, 2 and 3 re-run with `LA.post_fallbacks()` on each building's first-pass state (saved `raw/<slug>/` pages and
`listings.json`). Hop pages that were never saved were fetched live, for the postmortem buildings and one control per
platform only.

| Group | n | Caught | How |
|---|---|---|---|
| A. no reader | 10 | 7 | Hop to the real adapter: Phoenix, Liv (`entrata_fp_cards`, exact), Villa Valencia (`rentcafe_fp_detail`, 4 of 5 plans). Range on the hop page: Ashton, Alafaya Woods (UDR "from" per bed type), Advenir (exact), The Blake (from-price only). Missed: Indigo (the saved floor-plans page was another McKinley city), NorthView (tabbed university rate table), Tempe Terrace (rate table with no stated figure in the text) |
| B. range on the page | 7 | 7 | Range read: Stadium View, Kenny Road, Riverview, Boardwalk, Grandes Cortes (saved pages); Arden Villas, 525 Town Lake (hop page) |
| C. one link away | 3 | 2 | Summerlin (`rentcafe_fp_detail`, exact), Vista at Winter Park (`resman_portal`). Colony Club: the first-pass state already had priced rows, so the fallbacks never ran |
| D-G. not our site / realtor / corporate / locator | 13 | 0 | Expected: there are no own-site pages to read. The Cleo (F): fix 5 crawls thecleotempe.com, but the prices are on JS per-plan pages. Riverwind (G): its own site shows no price |
| **All** | **33** | **16** | 16 of the 20 that were on a site we already had |

Third-pass and realtor-pass finds, one per platform:
- Caught: MRI (Roosevelt Park), by the hop, exact.
- Not caught:
  - Razz (Flats at Avalon Park): the saved home page links Razz only through its logo.
  - RealPage OLL (The Deco): the saved home page is a 2 KB shell.
  - SightMap (Hudson at East): renamed, and no page was saved.
  - Wix "items" pages (Tempe Palms).
- Royal Neil (PDF layouts, no price) stayed unpriced, as it should.
- The other realtor finds have no site of their own, so the fixes cannot reach them.

False prices: **0**.
- The range scanner ran over the saved pages of every building on the 5 campuses.
  - 926 priced buildings agree with their rows.
  - 7 differ, and each is a real figure on the page: other units, base vs total, or per bed vs per unit.
  - Every false hit found along the way got a guard: multi-listing pages, cross-sell carousels, filter bars, old lease
    years, and "$500 Starting at $1,299".
- The 48 layout-only buildings (layout survey, "Call for pricing") gave 1 hit, Villa Valencia, which is a real price.
- Controls, one per backend, with their priced rows forced to nothing. Each figure is a real rent stated on the building's
  own page:
  - Entrata: Lofts on 8th $899, exact.
  - RentCafe: Ovation $1,349-1,399.
  - SightMap: ARIUM Mission Bay $1,356-1,451.
  - Text plans: Galleria Palms $1,299, base rent; the pin reads the $1,364 total.
  - Knock: Venue at Winter Park $1,144-1,794.
  - Jonah: River House, one plan via hop.
  - Plan gallery: Wilson Place, "Call for pricing", stayed unpriced.
- The same scan flags wrong labels. These were not changed; they are left for the next build.
  - UT: the Town Lake pins and Venue on Guadalupe are `no_public_pricing`, but the page says "Starting at".
  - A&M: Saddlewood, Eastmark, Lark Northgate, Berkeley House and Sterling are unpriced, but the page prints rents.

Hop guard (Elijah, 12-15): the hop never opens application, sign-in, contact, tour or resident pages
(`FORM_URL`). Pages whose content is a password or email form with no $ are dropped. Floor-plan, availability and
pricing paths go first. An "Apply" link is followed only when its URL is a floor-plan or availability path. The catches
above came from floor-plan pages and still hold (The Blake re-checked live).

Regression:
- Every locked pin (UT 145, A&M 106, ASU 94, UCF 132, OSU 140) was replayed offline through the old and the new
  `refresh_listings.main()`, with the scraper stubbed to the last rows. The units and legacy JSON were byte-identical on
  all five campuses.
- `test_locked_pins_skip_the_refresh_fallback` checks that every locked pin gets no fallback mode.
- A live UT run was stopped at 52 of 145 (no full re-scrapes), before it wrote any output.


## Other system bugs found in the same run (already fixed)

- `enrich_site.crawl()` never fetched a locked `website_url`. About 50 buildings at ASU were marked as having no website.
- SightMap now sends plan names as objects, so labels came out as raw JSON on every campus. `convert()` now strips them.
- `webtext.links()` crashed on malformed hrefs.
- Reddit throttling: the 429 shows as Chrome's own error page, which the fetch script didn't detect. Fixed with paced,
  serial fetching and detection of that page.
- A fresh Chromium per page lost cookies and clearances. Now everything goes through one shared Chrome
  (`aggregator/shared_browser.js`).
- Hand-written pins without `source_id` / `property_name` crashed `refresh_listings --only` (runbook Stage 2 step 4 now
  lists the required fields).
- `apply_resolutions` skips `ADD` rows (`include_pinned` inserts them), so a field on an `ADD` row (`publish_hold`) was
  lost; both now carry it.
- `build_json` stamped `verifiedAt` with today on an offline rebuild; reset it by hand after one (runbook "Changing the
  roster after the build").
- ASU/UCF never recorded the roster topN, so the roster could not be re-run safely; it now goes in
  `campuses/<slug>.json` as `roster_top_n`.
- Google place ids were written to tracked files (`out/buildings.json`, `roster_final.csv`) on every campus, A&M and UT
  included. Since 2026-12-15 they go only to the gitignored `data/<campus>/private/place_ids.json`; `places_enrich` and
  `site_buildings` read them from there.

## Addendum 2026-12-15: realtor pass, manager-first pass, drops and holds

After this postmortem two more search passes ran on what was left (NEW_CAMPUS_RUNBOOK Stage 2b):
- **Local realtor pass** (46 buildings): 12 priced. Sources: Kenneth James Realty's IDX condo feed (5 Tempe condos,
  one reader for all 17 pages), Gerson's and Sundial's AppFolio listings, Nexus' Propertyware widget, 7rent's unit
  pages, plus own sites found through renames (Sono Tempe, Camden Tempe, East at Innovation's SightMap). Three
  address near-misses were approved by Elijah.
- **The Deco (OSU)**: Elijah pointed to its RealPage Online Leasing page. Not blocked, just slow (20-60 s); the
  shared scrape Chrome passes its DataDome check. New `realpage_oll` reader: 11 plans, rents and images.
- **Manager-first pass** (47 buildings, county parcel records for managers and unit counts): 7 priced (Tempe Palms,
  The Ivy, Roosevelt Park via MRI ProspectConnect, University Apartments' PDF, Sakara Villas via Sundial, Broadway 121
  via TenantCloud, The Flats at Avalon Park via Razz), 4 layouts only, 7 drop candidates.
- **Dropped** with Elijah's yes: 16 (the 9 not-rentals above, plus 121 Townhomes, Copper Rock, Kenneth Place, Joshua
  Square, Amerine, The Place at Alafaya, Clintonville Apartments); Camden Hayden folded into Camden Tempe.
- **Held** (`publish_hold`, kept and refreshed, not published): the 30 real buildings with nothing to show. Reasons
  are in each `resolutions.json` row.
- A drop bug: the first drop step treated `listing_config.json` `properties` as a dict and removed no pins. Fixed in
  the same pass; the runbook now says it is a list.

| Campus | Buildings | Priced buildings | Layouts only | Held (nothing yet) | Priced rows |
|---|---|---|---|---|---|
| ASU | 221 → **210** | 148 → **173** | 1 → **12** | **25** | 2,341 → **2,414** |
| UCF | 134 → **133** | 109 → **129** | 5 → **3** | **1** | 1,866 → **2,017** |
| OSU | 150 → **145** | 121 → **128** | 4 → **13** | **4** | 1,252 → **1,285** |
| **Total** | 505 → **488** | 378 → **430** | 10 → **28** | **30** | 5,459 → **5,716** |

## Final numbers after the refresh (2026-12-14, before the addendum)

Only the 57 changed buildings were re-scraped (`refresh_listings.py <campus> --only <ids> --patch`), merged into
`out/units_2026-12-14.json`. That run: ASU 185 sources, 1 failed (Venture on Wilson: no AppFolio vacancy today, known);
UCF 133 with 0 failed; OSU 138 with 0 failed.

| Campus | Buildings | Priced buildings | Layouts with "Call for pricing" only | Nothing | Priced rows |
|---|---|---|---|---|---|
| ASU | 221 | 148 → **159** | 1 → **11** | 72 → **51** | 2,341 → 2,373 |
| UCF | 134 | 109 → **126** | 5 → **3** (2 moved to priced) | 20 → **5** | 1,866 → 1,948 |
| OSU | 150 | 121 → **126** | 4 → **10** | 25 → **14** | 1,252 → 1,264 |
| **Total** | **505** | 378 → **411** | 10 → **24** | 117 → **70** | 5,459 → 5,585 |

The 70 with nothing left are mostly `ils_only` (35), `not_found` (11) and `not_a_rental` (9, to drop), plus sites with no
layouts at all (contact form only, empty widgets, PDF-only plans).
`out/units.json` (the build-phase file) doesn't have these yet; the dated `units_2026-12-14.json` does.
