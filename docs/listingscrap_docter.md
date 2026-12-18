# Listing Doctor

Standing log for campus listing repairs on FML_Rebuild. Operator runbook: [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md). Platform fingerprints and the Cloudflare ladder: [PLAYBOOK.md](PLAYBOOK.md) Part 2.

**Owner:** Elijah WangChen. Report times in America/Chicago. Nothing here is a live Rate My Rent write.

## Role

Fix one building's extractor or pin when a refresh comes back unpriced, empty, or blocked, then leave every other building alone. A repair is a parser change, a repo-relative capture, or a URL correction. It is not a new campus and not a roster edit.

## Standing Workflow & Knowledge Rules

Two standing rules from Elijah:

- **Merge to `main` automatically before notifying campus sub-agents.** Never ask Elijah before merging verified Listing Doctor PRs into `main` (PR merge oversight is `@Listing_Manager`'s responsibility). Once a fix is verified and tests pass, merge the PR to `main` FIRST, then message the originating campus sub-agent (so a fresh pull of `FML_Rebuild` immediately includes the fix) and report to `@Listing_Manager`.
- **Document every new workaround or discovery here.** Anytime a Listing Doctor agent discovers a new way to get around a scraping blocker, extraction quirk, or site issue, add it to `docs/listingscrap_docter.md` so any new agent reading this doc inherits all accumulated knowledge and expertise.

## Guardrails

Failure ladder, cheapest first. Stop at the first step that returns real rows. Never skip ahead to a harder step.

1. **Off-portal CMS or the real portal path.** Entrata plans live on `/<city>/<slug>/student/` or `conventional/`, or on `entrata.<site>`, not always on the marketing Floor Plans page. Prefer a JSON or CMS feed when one exists.
2. **Headed browser** with the persistent profile (`~/.fml_dom_profile`), and only when `DOM_PROFILE`, `DOM_HEADED=1`, or `DOM_CHALLENGE_WAIT_S` is set. That wait is for a non-interactive "just a moment" page. An interactive check stops the property.
3. **Cookie handoff.** Elijah clears the challenge in his own Chrome. Do not print cookies.
4. **Batch re-test** of hosts already on `data/_orchestration/blocked_sites.json` (`aggregator/block_check.py`). A site that opens in a person's Chrome with no check can be captured once. Only a real interactive check goes to Elijah.
5. **Chronic failure.** Leave last-good rows in the archive, keep a stub for this run, and report it. Do not wipe the building. Do not invent a rent. Use `price_status = not_publicly_listed` when the page has no price.

Never:

- Solve a CAPTCHA or a Cloudflare interactive challenge. No solver, no cookie theft, no evasion. Log it and leave the property.
- Spoof a browser fingerprint, or change the user-agent to pretend the client is something it is not. `common.UA` stays a current Chrome string shared by HTTP, Playwright, and curl.
- Drive box Chrome from Shell. One Chrome driver at a time: the shared scrape profile allows one process, and the refresh takes the profile lock before a second DOM pass.
- Touch a switched-off host. Read `data/site_permissions.json`, `data/<campus>/off_limits_sites.json`, `data/<campus>/blocked_hosts.json`, and `data/_orchestration/blocked_sites.json` before a fetch. A host with `enabled: false` is not requested.
- Edit an unrelated building's pin, parser, or rows while fixing the one that failed.
- Commit secrets, cookie jars, or browser profiles.

## Box Chrome, Playwright, and `rescue_from_page.py`

RentCafe, some Entrata student portals, and other Cloudflare hosts return 403 to a cloud VM's plain HTTP client. The page still renders in Chrome on the shared Linux box when the check is not interactive.

1. Capture the rendered HTML in that Chrome. Do not click through a challenge.
2. Save it as `data/<campus>/chrome_pages/<slug>.html` (repo-relative, committed). This is the input `aggregator/rescue_from_page.py` reads.
3. Run the building's own parser on that file:

```bash
cd aggregator
python3 rescue_from_page.py <campus> <slug> <backend> [source_url]
```

DOM backends (`entrata_pp` and the other names in `DOM_BACKENDS`) go through `node dom_extract.js <backend> file://<chrome_pages file>`. HTTP backends, including `rentcafe_inline`, receive `params.html_files` pointing at that file and do not open a browser.

4. Paths in `listing_config.json` are repo-relative (`data/<campus>/chrome_pages/<slug>.html` or `data/<campus>/rescues/<slug>.json`). `listing_adapters._abs_params` joins them to the repo root. A leftover Mac path (`/Users/elijahwangchen/FML_rebuild/...`) is rewritten onto this checkout before the file is opened. If the rewritten file is missing, do not paper over it with a guess.
5. `saved_html_banned` still refuses `text_plan_list` and any `params.html_files` entry that is a raw snapshot or an absolute path outside the repo. A config whose files are only checked-in `chrome_pages` captures is allowed, because that file exists on the Linux box. `text_plan_list` stays banned.
6. `rescue_from_page.py` writes `data/<campus>/rescues/<slug>.json` when the parser returns rows. A rescue is a snapshot. Re-capture it when the refresh report says the prices are stale. One Chrome at a time while a capture is open.

## Fixes to date

| Building | What was wrong | Fix |
|---|---|---|
| Envoy Apartments West Campus (`westsidegroup.com/envoy-apartments/`) | The west-campus pin pointed at the company homepage (`appfolio_smart`) and came back as a placeholder. | PR #3. `westside_page` reads the dedicated page: 1 bed / 1 bath, 425 sqft, $1,175, floor plan `envoy-1br-floor-dimension.png`. |
| Hyde Park Court (`westsidegroup.com/hyde-park-court/`) | AppFolio returned `(no public pricing found)` while the property page already lists rents. | PR #3. Same reader. Gallery floor plans attached. Furnished rows labeled Furnished. |
| Tower View Apartments | `rentable.co` is not a rent source. The public price is one vacant unit on the manager's AppFolio. | PR #4 priced it with `appfolio_listings` on `eqre.appfolio.com/listings` and `address_match` `926 e. dean keeton` (1 bd / 1 ba, 550 sqft, $1,495, available 2027-01-01). PR #3 keeps that pin. |
| 1883 at Cameron & Montgomery House | Montgomery's student URL is 404; the community is one listing, `1883-at-cameron-house`, at 2707 Rio Grande. The Cameron student page shows `Total Monthly Leasing Price`, and `entrata_pp` variant C kept a glued unpriced label. | PR #5. The structured card (title, beds/baths/sqft, total, lease term, plan image, detail URL) is parsed. The total stays `price_basis: total`. `convert()` emits `price_min` from that total. Base-rent `.fp-card` rows and the old `Studio, 1 Bath - $2,459` line are unchanged. |
| North 40 | `rentcafe_ysi` against `north40apts.com/floorplans` hits RentCafe's wall from this box (plain HTTP 403). A saved `html_files` path of the form `/Users/elijahwangchen/FML_rebuild/...` does not exist here, so the loader used to fall through to that fetch. | PR #5. Backend `rentcafe_inline`, `extractor_type: http`, `params.html_files` = `data/ut_austin/chrome_pages/north-40.html`. Mac prefixes rewrite onto this checkout. The capture parses to North 40 - 2 Bed 1 Bath, 2 bd / 1 ba, 850 sqft, $899, with the RentCafe floor-plan image. |
| Olentangy Village | `http://www.olentangyvillage.com/` died on a refresh with `Remote end closed connection without response`. The host 301s to `https://www.olentangyvillage.com/olentangy-village-apartments-columbus-oh`, the same 17-plan section. Several prices are now a starting range (`Starting At $879-999`) with the size on the next line (`313-525 Sq. Ft.`). | Pin the HTTPS path. `text_plan_live` `params.card_facts` reads that size and range (low stays `base_rent`, a higher top is `advertised_range`) and attaches the `1023x768G` drawing whose alt is the plan name. Studios still have `missing.png`, so those two rows have no image. |
| Colony Club Apartments | Brochure page 2 still has three layouts in its text layer (One Bedroom $940–$1225 / 600, Two Bedroom Breakfast Bar $1085–$1395 / 800, Two Bedroom Open $1085–$1395 / 800). `fetch: pdf_ocr` never read that layer. With no `tesseract`, OCR returned empty and the home-page fallback collapsed the building to one `RENT RANGE` row. The AppFolio feed lists units but `rent_or_starting_at` is the word `RENT` and `total_monthly_price_range` is empty, so it does not win. | `fetch: pdf_text`. `pdftotext -layout` when poppler is installed; otherwise an in-process text-layer read (`_pdf_text_layer`). OCR only when the layer is empty. The one-row home-page fallback stays for a PDF that truly will not read. |
| StateHouse Varsity | Not a parser regression and not a 403 on the portal. `https://entrata.statehousecolumbus.com/columbus/statehouse-varsity/student/` is HTTP 200. The first Lease Term is now Spring Semester (01/09/2027–07/31/2027), and that HTML contains one plan: 3BR/3BA - 3.2, $1,475. Annual (08/20/2027–07/31/2028) is the next `<option>` and is the same 13 plans and rents as 2026-12-14. PR #5's Total Monthly Leasing Price path does not apply: these cards are variant B base rent. `statehousecolumbus.com` (the marketing host) is Cloudflare `Just a moment` HTTP 403 from this VM. | `params.lease_window: "Annual"` on the existing `entrata_pp` pin. Before the DOM load, the option value is read from the live `<select>` and the URL gets `?lease_start_window_id=` (22889 on 2026-12-18). |
| 855 Chambers Rd EFF | Search still lists 13 teasers. Six hrefs are `/index.php/properties/...` (apts 12, 9, 27, 1, 7, 2). `pella_search` required `href="/properties/`, so those six were dropped and the building looked like 7 units. The unit pages themselves are HTTP 200 with the same rents as 2026-12-14. | The teaser regex allows an optional `/index.php` prefix and strips it before dedupe. `$775.00 - $775.00 /month` already matches the second `$… /month`. |
| The Deco | No off-portal feed answered. Every live URL below is HTTP 403 from this VM. Do not solve it. Capture rendered HTML in box Chrome. | Left on `realpage_oll`. The capture the current parser reads is the OLL URL. `livethedeco.com/Floor-plans.aspx` is the RealPage CMS page (indexed with plan names) but its `CmsSiteManager/callback.aspx` proxy is the same 403, so there is no JSON feed to switch to. `capi.myleasestar.com` plan images still return HTTP 200; that is not the plan list. Guessed `*cms.loftliving.com` hosts 302 into RealPage's queue-it waiting room (`x-queueit-connector: akamai`) and then redirect-loop. That is not a property feed. |
| Ohio State campus id | `campuses/ohio_state.json` had no `rmr_campus`. `publish_buildings.py` then asks Rate My Rent for `ohio-state`. The live campus id is `osu` (`new_profiles.py` already maps it that way). Same shape as `campuses/michigan_state.json`: a top-level string. | `"rmr_campus": "osu"`. |
| Elmhurst Village (`elmhurst-village`, UCF) | `realpage_cms_proxy` on `https://www.elmhurstvillage-apts.com/Floor-plans.aspx`. The www host 301s to the apex, and `https://elmhurstvillage-apts.com/CmsSiteManager/callback.aspx?act=Proxy/GetFloorPlans` is HTTP 404 (Jonah `PHPSESSID`, not Cloudflare). The floor-plans page is `https://elmhurstvillage-apts.com/floorplans/` (HTTP 200, `generator` Jonah Systems). | `jonah_app_json` reads `<script id="jd-fp-data-script-app">` in that one response. 2026-12-18: 20 priced available units (Sterling 1/1 846 sqft, Lexington 2/2 1089, Cambridge 3/2 1306). `pricingReflectFees: true` means `rent_min` is the Total Monthly Leasing Price and `price_entity.adjusted.low_no_fees` is the labeled Base Rent. Floor-plan images are each unit's `thumbnail.src` SVG on `elmhurstvillage-apts.com`. Not a 403. |
| Knights Landing Apartments (`knights-landing-apartments`, UCF) | `inventory_models` on `http://knightslanding.pmiflorida.com/models/` failed in the refresh with `Remote end closed connection without response`. The site is Razz (`$inventory`, `x-razz-app: frontend-client`). `https://knightslanding.pmiflorida.com/models/` is HTTP 301 to `/models`, then HTTP 200. Default images are `https://ucarecdn.com/{uuid}/`, which is HTTP 404. | Pin the https URL and `params.image_base` = `https://images.myrazz.com/uc-image/` (the JSON-LD `layoutImage` host; same opt-in as Valencia at Doral). That URL is HTTP 200 `image/png`. 2026-12-18: 2x2D $1,516 and 2x2U $1,472, both 2 bd / 2 ba, 1000 sqft. The models JSON has no availability string. From this VM, Python followed the http 301 and got 200 once; the pin no longer depends on that cleartext hop. |
| `publish_buildings.py` `cmd_plan` | `UnboundLocalError: cannot access local variable 'held'`. `cmd_plan` calls `held()` (the `publish_hold` lookup) and also unpacks `building_ops` into a local named `held`, so Python treats every use of `held` in that function as the local. | The hold reason is `hold_reason` in `building_ops` and `cmd_plan`. `held()` is unchanged. `building_ops` was the only other function with a local of that name; it never called `held()`, and it uses `hold_reason` now so a later edit cannot trip the same shadow. Regression: `aggregator/test_listing_doctor.py` `test_cmd_plan_does_not_shadow_held`. |
| Red Cedar Flats (`red-cedar-flats`) | `wp_entrata_json` on `https://www.redcedarflats.com/wp-json/theme/entrata/v1/floor-plans` is HTTP 404 `rest_no_route`. `/wp-json/` is 404 too. The homepage and `https://www.redcedarflats.com/floor-plans/` are HTTP 200. The theme is University Partners 2026. Each plan is a server-rendered `<dialog class="floorplan-modal">` (code, "N Bed \| N Bath", Starting at, an Options & Pricing row, layout image). Sold plans use `floorplan-modal--sold` and print no dollar. JSON-LD FloorPlan objects have no price. The fine print on every card says rates are per person/per bed. The old full-unit tier (2 Bedroom Flat $2,110) is not on the page. | `university_partners_plans` reads those dialogs. 2026-12-18: 19 priced Private rows (1b-Flat $1,385 through 4bhc $955) and 1bhc (Private), Sold Out, with the option text "Sold Out" and no dollar. `params.basis_bed_match` `\(Private\)` keeps those rows per bed. Apply stays on `entrata.redcedarflats.com`; the floor-plans page already has the rents, so the portal was not opened. |
| Lakeview Apartments (`lakeview-apartments`) | `http://www.lakeviewapartmentshaslett.com/layouts` closes the connection. `https://www.lakeviewapartmentshaslett.com/layouts` is HTTP 200 and prints Starting from rents. `text_plan_live` still reads the five bedroom plans and skips The Studio, whose line is "1 room/ 1 bathroom", not "1 bedroom". | `text_rows` on the https URL. 2026-12-18: The Studio 0 bd / 1 ba, 300-400 sqft, from $850; The Geneva 1/1, 700, from $925; The Chalet 2/1, 900, from $925; The Alpine 2/1, 900, from $925; The St. Moritz 2/1, 990, from $1,075; The Aspen 2/1.5, 1,100, from $1,100. `price_basis` is `advertised_from`. Water, sewage, and trash are included. |
| Andrea Hills Apartments (`andrea-hills-apartments`) | `http://andreahillsapartments.com/` returned no rows. `https://andreahillsapartments.com/` is HTTP 200. The old patterns matched only the prose "One and two bedroom apartments" and stored two unpriced layouts. The page now prints one dated rent. The footer address is 2515 Kerry Street; the roster address 2417 Kerry St was not changed. | https URL. The dated line is `2 Bedroom, available Feb 1, 2027` at $1,000. The 1-bedroom layout stays unpriced. The unpriced 2-bedroom duplicate of that prose was dropped. |
| Nine DTN SightMap buildings (Abbott Pointe, Arbor Glen Apartments, Campus Hill Apartments, Capitol Villa Apartments, Carriage Hill East, Cedar Village Apartments, Glenwood, The Oaks Apartments, Collingwood Apartments) | Had unit prices on 2026-12-15. On 2026-12-18 each SightMap still lists units (59 to 235) and `pricing_display_option` is still `base_rent`, but `show_pricing` is false, `pricing_strategy` is null, `expenses` is empty, and `price`, `display_price`, `display_full_price`, `total_price`, `total_display_price`, and `leasing_price_url` are null on every unit. Floor-plan objects have no price field. `/availability` on each property site is HTTP 404. The Wix homepage loads and does not print a floor-plan rent. Floor Plans links to `<property>.securecafe.com/onlineleasing/<slug>/floorplans.aspx`. Unit outbound links point at that RentCafe host or at `tours.dtnmgt.com` / `www.dtnmgt.com`. | Pins stay on `sightmap_shared`. Last-good archive rows stay. Plain HTTP to `cedarvillage.securecafe.com/.../floorplans.aspx` is HTTP 403, title "Just a moment...". Headless Chrome on this VM stayed on that interstitial. `dtnmgt.com` is in `blocked_hosts.json` from the 2026-12-15 403 and was not requested. A box Chrome check of those RentCafe floor-plans pages is needed before any pin moves. Do not treat the homepage promo lines as the floor-plan list: Capitol Villa "Select 2-bedroom apartments are available for immediate move-in at $599 per person"; Campus Hill the same sentence at $500 per person; Carriage Hill East "$500 OFF 3-Bedroom Townhomes" (a concession, not a rent). |
| Michigan State campus id | `publish_buildings.py` falls back to the slug with dashes, so it queried `michigan-state`. The live Rate My Rent campus is `msu`. | `campuses/michigan_state.json` has `"rmr_campus": "msu"`. |
| Arizona State campus id | The publisher default is `arizona-state`. Rate My Rent rejects that campus id. | `campuses/arizona_state.json` has `"rmr_campus": "asu"`. |
| West 6th, The Howe, Hayden Lane, Red Sea Grove | `http://` URLs failed the refresh with `Remote end closed connection`. | Canonical `https://` pages are HTTP 200 to the same parsers. West 6th `https://www.west6th.com/floor-plans/` (31 priced). Howe `https://thehoweapartments.com/floorplans` (4 priced; www redirects). Hayden Lane `https://www.haydenlaneapts.com/floorplans/` (JSON-LD, 2 priced). Red Sea Grove `https://redseagrove.com/availability/` (1 priced; the 2-bed line still says unavailable). |
| Apache Rock (`apache-rock-apartments`) | The https page is a 2 KB Airo shell (a spinner). The old hyphenated lines are gone from the HTML, so a short-page render is the wrong next step. | `hyphen_plan_lines` reads `plans:[...]` out of the `/assets/index-*.js` the shell's module tag names. 2026-12-18: Spacious 1-Bedroom, 1-Bath $1,455 and Spacious 2-Bedroom, 2-Bath $1,855, both all-inclusive, 12-month. |
| Volta on Broadway and The Retreat at Rio Salado | SightMap still answers, but every unit's `price` / `display_price` / `total_price` is null (Volta 14 priced units became 192 unpriced; Retreat 41 became 276). The publisher `no_prices` guard then holds the building. | Both floor-plans pages are Decron G5 Floor Plans Plus. `g5_graphql_floorplans` with the page's `locationUrn` reads `startingRate`. Volta: S1 $1,270 (2), A1 $1,429 (7), A2 and B1 none, B2 $2,033 (1), C1 $2,219 (3). Retreat: Turner $1,449, Fenway $1,560, Royal $1,578, Marlin $1,650, Met $1,782, Miller $1,801, Wrigley $1,951; Chase, Kaufman, Rogers, Mariner have no units. |
| Riverside | `text_plan_live` with `render` failed the refresh (layout QC / refresh failed) even though the page is HTTP 200. The dollars are not in the HTML. | Same G5 widget. `locationUrn` `g5-cl-1nyut0jv56-shelter-asset-management-llc-tempe-az`. 2026-12-18: Studio $942 (9 available, 400 sqft), 1x1 $1,339 (2, 650), 2x2 $1,184 (7, 850). |
| Alight Tempe (`alight-tempe`) | `text_plan_live` on plain HTTP is `no_rows`. The host answers HTTP 202 `sg-captcha` (182 bytes). Headless Chrome clears that check with no prompt. The live cards are Ion single-rate rows: struck old rate, special current rate, plus add-on dollars ($15 / $35 / $45 / $75) that `text_plan_live` would treat as rents. `ion_wp` DOM only reads `.fp-option-rates`, which this page does not have. | `ion_wp_rates` with `params.render` (waits for `.floorplan h4.rate`) and `name_from: big_label`. The current rate is the special; the struck number is `was $N`. 2026-12-18 from the rendered page: 4B 4/4 $605 (was $705), 3B 3/3 $645 (was $745), 2B 2/2 $879 (was $979). The desktop and mobile copies of the same card collapse. |
| University House Tempe (`university-house-tempe`) | `ion_wp` `no_rows`. Plain HTTP is the same SiteGround 202. Headless Chrome on this VM stops on "Robot Challenge Screen" / "complete the captcha". That is an interactive check. | Not changed. Needs one box Chrome save of `https://uhtempe.com/rates-floorplans` as `data/arizona_state/chrome_pages/university-house-tempe.html`, then `rescue_from_page.py arizona_state university-house-tempe ion_wp_rates` (that parser reads `html_files`; the DOM `ion_wp` parser only reads option rows). Do not solve the captcha. |
| Suncadia / 505 West (`suncadia-apartments`) | `https://www.harborgroupmanagement.com/apartments/az/tempe/505-west/floor-plans` is HTTP 503, body "Technical Difficulties", `last-modified` 2026-11-21, served by nginx/varnish. The same static file is every `/apartments/` and `/explore-apartments` URL, and headless Chrome gets that file too. The corporate homepage is HTTP 200. The sitemap index still lists `505-west_sitemap` (lastmod 2026-12-17) and that sitemap is the same 503. Search still names this URL as the official site. It has not moved. | Not a bot wall and not a box Chrome capture: a browser receives the same static 503. Pin left on `stacked_plan_lines`. Last-good rows stay. |
| The Howell (`the-howell`, NYU) | `text_rows` on `thehowellnyc.com/floorplans/` matched plan names and stored them unpriced (`note`: no rent on the page). The same HTML now embeds Jonah `jd-fp-data-script-app` with a `units` array. `pricingReflectFees` is false. `rent_min` equals `adjusted.low_no_fees`. | Pin `jonah_app_json` (the Elmhurst reader). 2026-12-18, six available units, `price_basis: base`. S6 — #HOWE10F, studio, 1 ba, 520 sqft, $3,631, Available Now, move-in 2026-08-25. S3 — #801, studio, 1 ba, 473, $3,812, move-in 2026-11-02. B4 — #504, 2/2, 1037, $7,085, move-in 2026-11-11. S7 — #903, studio, 1 ba, 559, $3,900, move-in 2026-11-20. A5 — #1402, 1/1, 747, $4,000, Available Dec 31. A5 — #1502, 1/1, 747, $5,262, Available Dec 31. Floor-plan SVGs on `thehowellnyc.com/assets/images/Greystar_TheHowell_*.svg`. `thehowellnyc.securecafe.com` stays a recorded bot-check host and was not requested. |
| The Dime (`the-dime`, NYU) | `https://livelease-dime.web.app/` is HTTP 200 and is an empty `<div id="root">`. `text_rows` with `fetch: render` had nothing to read. The module `/assets/index-*.js` (building id `thedime`) bakes the unit table into a CSV template. The UI price is the `rent` column. `recurringCharges` is not added. `currentSubState` Occupied is hidden. | `livelease_csv` fetches the shell, then that module, and parses the CSV. 2026-12-18: Unit 18H 2/2 875 sqft $7,800 available 8/10/26; Unit 16F 1/1 562 $5,000 available 9/6/26; Unit 6B 1/1 580 $5,200 available 9/6/26; Unit 17B 1/1 575 $5,000 available 9/19/26; Unit 6A 2/2 851 $8,150 available 10/6/26, Private Terrace; Unit 10E 1/1 539 $5,250 available 10/9/26; Unit 18I 1/1 616 $5,425 available 10/22/26. `price_basis: listed_unit`. The favorites webhook on `chareny.n8n.urbanmix.tech` is a POST that emails a list. It was not called. |
| The Ludlow (`the-ludlow`, NYU) | `www.theludlownyc.com` is NXDOMAIN. `theludlownyc.com` has an SOA (`ns09.gcd-dns.com`, serial `2026121703`) and no A record, on this resolver and on 8.8.8.8 and 1.1.1.1. The old `text_rows` pin cannot connect. | Bozzuto's floor-plans page is HTTP 200 and client-renders "Loading floorplans...". It embeds `https://sightmap.com/embed/1ywy8xq0vq0`, API `https://sightmap.com/app/api/v1/jlw0nrjrp2y/sightmaps/121179`, asset name The Ludlow, created 2026-12-18. 34 floor plans, 253 units. `show_pricing` is true and `price`, `display_price`, `display_full_price`, `total_price`, `total_display_price`, `available_on`, and `leasing_price_url` are null on every unit. `sightmap_priced` keeps priced units only. Today that is one row: `(no active listings)`, availability "SightMap loaded; no unit is listed with a rent today". |
| 222 East 12th Street (`222-east-12th-street`, NYU) | Still `text_rows` on `https://iconrealtymgmt.com/search?visible=1&start=0&all=1`, which is HTTP 200 and says "1 - 36 of 36 listings". The address is not in the HTML. Cards now read `Address](listing url) Neighborhood Bed type $price/mo.`, so the old pattern, which wanted letters between the address and the bed type, would miss a unit that comes back. | Patterns allow an optional `](url)` after the address. "Studio convertible One Bedroom" does not also match the One Bedroom pattern. Live run 2026-12-18: one `(no active listings)` row. The other Icon pins were not edited. |

### The Deco — headers from this VM (2026-12-18, America/Chicago morning)

Plain HTTP with `common.UA` (Chrome/158). No challenge was solved.

`https://oll-leasing.loftliving.com/oll/?siteId=4021219` and the same URL with `#!/oll/search-floorplan` (the fragment is not sent):

```
HTTP/1.1 403 Forbidden
Mime-Version: 1.0
Content-Type: text/html
Content-Length: 395
Expires: Fri, 18 Dec 2026 08:26:24 GMT
Cache-Control: max-age=0, no-cache, no-store
Pragma: no-cache
Date: Fri, 18 Dec 2026 08:26:24 GMT
Connection: close
```

Body title `Access Denied`. Akamai edgesuite reference page (`errors.edgesuite.net/18.…`), not a Cloudflare challenge.

`https://www.livethedeco.com/`, `https://livethedeco.com/floor-plans`, `https://livethedeco.com/Floor-plans.aspx`, `https://livethedeco.com/wp-json/`, and `https://livethedeco.com/CmsSiteManager/callback.aspx?act=Proxy/GetFloorPlans` (and `GetUnits`):

```
HTTP/1.1 403 Forbidden
Date: Fri, 18 Dec 2026 08:26:24 GMT
Content-Type: text/html
Transfer-Encoding: chunked
Connection: keep-alive
Cache-Control: no-store, no-cache, max-age=0
Server: sitedistrict-nginx
X-Server: sitedistrict
X-SD-Served-By: proxy-1
```

Body title `Access Denied` (a spinner page, not `Just a moment`).

Box Chrome capture for the current parser: save the rendered OLL page as `data/ohio_state/chrome_pages/the-deco.html` and run `aggregator/rescue_from_page.py ohio_state the-deco realpage_oll`. Do not click a challenge.

## NYU batch, 2026-12-18 (America/Chicago)

Plain HTTP with `common.UA`. No challenge was solved. `alginny.com` and every other `publish_hold` building were not requested and were not edited. `*.securecafe.com` hosts already recorded as bot-check pages were not requested.

### Equity Residential — box Chrome HTML capture

All 11 property pages are HTTP 403 from this VM. `Server: cloudflare`, `cf-mitigated: challenge`, title `Just a moment...`. There is no off-portal unit feed on a host this VM can read.

- `https://www.equityapartments.com/robots.txt` is HTTP 200 and only disallows `/roommates/profile`, `/roommates/matches`, and `/guestcard`.
- `https://www.equityapartments.com/sitemap.xml` is the same HTTP 403 challenge.
- `https://api.eqr.com/` is HTTP 403, body "The requested URL was rejected" (an F5 block page, not a unit catalog).

Capture each rendered property page in box Chrome. Do not click the challenge.

| Building | URL |
|---|---|
| 71 Broadway | `https://www.equityapartments.com/new-york-city/financial-district/71-broadway-apartments` |
| Parc East | `https://www.equityapartments.com/new-york-city/gramercy-park-murray-hill/parc-east-apartments` |
| 600 Washington | `https://www.equityapartments.com/new-york-city/west-village/600-washington-apartments` |
| 777 6th Avenue | `https://www.equityapartments.com/new-york-city/chelsea/777-6th-avenue-apartments` |
| Beatrice | `https://www.equityapartments.com/new-york-city/chelsea/beatrice-apartments` |
| Prism at Park Avenue South | `https://www.equityapartments.com/new-york-city/nomad/prism-at-park-avenue-south-apartments` |
| The Brooklyner | `https://www.equityapartments.com/new-york-city/brooklyn/the-brooklyner-apartments` |
| 180 Montague | `https://www.equityapartments.com/new-york-city/brooklyn-heights/180-montague-apartments` |
| Atelier | `https://www.equityapartments.com/new-york/brooklyn/atelier-apartments` |
| The Pier | `https://www.equityapartments.com/new-york-city/jersey-city/the-pier-apartments` |
| 70 Greene | `https://www.equityapartments.com/new-york-city/jersey-city/70-greene-apartments` |

### Heritage Collection — hard SiteGround CAPTCHA

Each of these is HTTP 202, `Content-Type: text/html`, `Server: nginx`, body a meta refresh to `/.well-known/sgcaptcha/?r=<path>` plus a `y=` challenge parameter. `https://hericollny.com/.well-known/sgcaptcha/?r=%2Fapartments%2Ftwo-bedroom-w3%2F` is HTTP 200, `noindex`, and a `<noscript>` refresh to `/.well-known/captcha/?r=...`. That is an interactive SiteGround captcha. It was not solved. `www.hericollny.com` is the same HTTP 202. `https://hericollny.com/wp-json/wp/v2/pages?per_page=1`, `/feed/`, and `/sitemap.xml` are HTTP 202 to the same captcha. There is no unblocked feed.

| Building | URL | Status |
|---|---|---|
| Heritage 133 West 3rd | `https://hericollny.com/apartments/two-bedroom-w3/` | HTTP 202 → `/.well-known/sgcaptcha/?r=%2Fapartments%2Ftwo-bedroom-w3%2F` |
| Heritage 35 East 7th | `https://hericollny.com/apartments/two-bedroom-e7/` | HTTP 202 → `/.well-known/sgcaptcha/?r=%2Fapartments%2Ftwo-bedroom-e7%2F` |
| Heritage 111 East 39th | `https://hericollny.com/apartments/two-bedroom-e39/` | HTTP 202 → `/.well-known/sgcaptcha/?r=%2Fapartments%2Ftwo-bedroom-e39%2F` |

A box Chrome capture only helps if that Chrome is not shown the captcha. An interactive check stops the property.

### Journal Squared — origin HTTP 500, not a challenge

`https://journalsquared.com/availabilities/` is HTTP 301 to `https://www.journalsquared.com/availabilities/`. That URL is HTTP 500. The body is the WordPress critical-error page (`wp-die-message`, "There has been a critical error on this website"), title still "Availabilities - Journal Squared". The homepage is HTTP 200 with the same UA. `https://www.journalsquared.com/wp-json/` is HTTP 200 and has no unit route (`availability_category` only). Page id 127 (`slug` `availabilities`) returns id, slug, title, and excerpt; `content` is HTTP 500. `/availabilities/unit/` is HTTP 500. `/property/00j1/`, `/property/00j2/`, and `/property/00j3/` are HTTP 200 and contain no `$` prices. `journalsquared.securecafe.com` is already in `blocked_hosts.json` as a bot-check page and was not requested.

This is not a Cloudflare challenge and not a SiteGround captcha. A box Chrome capture has unit HTML only if that Chrome renders the unit list. If it shows the same WordPress critical error, there is nothing to capture. The pin stays on `text_rows` at `https://journalsquared.com/availabilities/`.

## Patterns

- **Jonah app JSON (`jonah_app_json`).** A Jonah redesign can keep a `/floorplans/` path and drop RealPage. If the listing HTML contains `id="jd-fp-data-script-app"` and a `units` array, read that document. One request, no 2-second hop per plan. Leave `jonah_detail_json` on sites whose prices exist only in `jd-fp-data-script-resource` on each plan page. When `pricingReflectFees` is true, store `rent_min` as `total_price_with_mandatory_fees` (`price_basis: total`) and `adjusted.low_no_fees` as `base_rent`.
- **Razz `$inventory` images.** `inventory_models` builds `https://ucarecdn.com/{uuid}/` unless the pin sets `params.image_base`. On a Razz page that is HTTP 404. The page's own JSON-LD `layoutImage` uses `https://images.myrazz.com/uc-image/{uuid}/`, which returns the PNG. Set `image_base` to `https://images.myrazz.com/uc-image/`. Do not change the user-agent.
- **Publisher `held`.** In `tools/rmr-building-publisher/publish_buildings.py`, `held` is the function that reads `publish_hold` from `out/buildings.json`. Do not give a local that name in a function that also calls it.
- **University Partners floor plans (`university_partners_plans`).** When `/wp-json/theme/entrata/v1/floor-plans` is `rest_no_route` but `/floor-plans/` is HTTP 200, read the server-rendered `<dialog class="floorplan-modal">` cards. One row per Options & Pricing tier (`Private` $1,055). `floorplan-modal--sold` with no dollar is Sold Out, not a guessed price. The card fine print "per person/per bed" goes in `params.note`, and `params.basis_bed_match` `\(Private\)` marks those rows per bed. JSON-LD on this theme lists the plan and the image and does not list the rent.
- **http that closes, https that answers.** When a refresh says `Remote end closed connection` on an `http://` pin, fetch the `https://` URL before changing the parser. Several Tempe sites 301 the cleartext URL and the canonical page is already what the old parser reads (West 6th, Howe, Hayden Lane, Red Sea Grove, Apache Rock). Pin the https URL so the run does not depend on the cleartext hop. This is the same pattern as Knights Landing and Lakeview (2026-12-18).
- **Airo app-builder shell.** A 2 KB page with `<div id="app">`, `airo-assets`, and `<script type="module" src="/assets/index-HASH.js">` has no rents in the HTML. The plan objects are `plans:[{id,name,tagline,price,lease,floorPlanImage}]` inside that hashed file. `hyphen_plan_lines` follows the module URL and does not open a browser. The hash changes; the shell names the current file.
- **Decron Floor Plans Plus vs a null-price SightMap.** Decron floor-plans pages embed SightMap and a G5 widget (`floor-plans-plus`, `inventoryHost: https://inventory.g5marketingcloud.com`, `locationUrn` in `#floor-plans-plus-config`). When the SightMap payload lists every unit and `price`, `display_price`, `display_full_price`, `total_price`, and `leasing_price_url` are all null, publishing those rows hits the `no_prices` guard (live plans have prices, the scrape has none). Read `g5_graphql_floorplans` with that `locationUrn`. `startingRate` is the public "From" price; a plan with no available units stays unpriced. This is not the DTN case below: DTN's priced page is RentCafe behind Cloudflare, and Decron's priced page is the G5 feed on the same URL.
- **Ion single-rate cards and SiteGround.** `ion_wp` (DOM) only reads `.floorplan-options .upgrade`. A card whose only price is `<h4 class="rate">` needs `ion_wp_rates`. The struck `<del class="rate-strikethrough">` is the old rate; the number in `.special-rates` is the current rate (Alight prints `<sup>$</sup>` and a nested `<span class="not-bold">`, so a match that stops at the first `</span>` keeps the struck price). `params.name_from: big_label` stores the short code (4B) and still takes beds and baths from the `<h2>`. Add-on dollars under the accordion are not rents. Plain HTTP to these hosts can be HTTP 202 `sg-captcha`. `params.render` waits for `.floorplan h4.rate`. If the rendered title is "Robot Challenge Screen" / "complete the captcha", stop. That is an interactive check. Save the page from box Chrome and pass it as `html_files` (or `rescue_from_page.py ... ion_wp_rates`). Do not solve it.
- **Harbor Group 503.** `harborgroupmanagement.com/apartments/...` and `/explore-apartments` return one static 535-byte "Technical Difficulties" file (nginx/varnish, not a challenge page). The corporate homepage still returns 200, and the sitemap index can still name the property. Headless Chrome gets the same file, so this is not a box Chrome capture. Leave the pin.
- **DTN SightMap with `show_pricing: false`.** A null `unit.price` is not a field move when `display_price`, `display_full_price`, `total_price`, `total_display_price`, and `leasing_price_url` are also null and the payload says `show_pricing: false`. The Wix homepage's Floor Plans button is the RentCafe page `<host>.securecafe.com/onlineleasing/<slug>/floorplans.aspx` (the same page `text_rows` with `fetch: render` already reads for Cedar Greens, Riverwalk, and Haslett Arms). Plain HTTP gets Cloudflare "Just a moment..." (HTTP 403). Headless Chrome on a cloud VM can stay on that interstitial. That is a box Chrome check, not a new pin and not a CAPTCHA solve. A homepage sentence such as "immediate move-in at $599 per person" or "$500 OFF" is not the floor-plan list. Leave the SightMap pin so the last-good rows stay. `dtnmgt.com` stays in `blocked_hosts.json`; do not request it.
- **LiveLease CSV (`livelease_csv`).** `livelease-*.web.app` returns HTTP 200 and an empty `#root`. The unit table is a CSV template literal in the `/assets/index-*.js` module the shell loads (`id,name,line,...,rent,...,available,features`). `rent` is the price the UI shows. Do not add `recurringCharges`. Skip `currentSubState` Occupied and a blank rent. The building id in The Dime's bundle is `thedime`. Do not POST the n8n favorites webhook.
- **SightMap with `show_pricing: true` and every price null (`sightmap_priced`).** Different from the DTN case above: the payload can say `show_pricing: true` and still leave `price`, `display_price`, `display_full_price`, `total_price`, `total_display_price`, and `leasing_price_url` null, with `available_on` null too. That is the whole unit stack, not a priced vacancy list. `sightmap_priced` returns priced units only, or one `(no active listings)` row. Do not emit one unpriced row per unit.
- **Icon search cards.** `to_text` now puts a markdown link between the street and the neighborhood: `222 East 12th Street](https://iconrealtymgmt.com/listing/...) East Village Studio $5,200/mo`. Allow an optional `](...)` after the address. A "Studio convertible One Bedroom" line must not also match the One Bedroom pattern (`(?<![Cc]onvertible )`).
- **Equity Residential from a cloud VM.** `www.equityapartments.com` property pages and `sitemap.xml` are Cloudflare `Just a moment` (HTTP 403, `cf-mitigated: challenge`). `robots.txt` is HTTP 200 and names no unit API. `api.eqr.com` rejects unauthenticated requests. There is no public JSON feed. Capture the rendered property page in box Chrome. Do not solve the challenge.
- **SiteGround `sgcaptcha`.** HTTP 202 with a meta refresh to `/.well-known/sgcaptcha/?r=<path>` is an interactive captcha (the captcha URL itself is HTTP 200 and points `<noscript>` at `/.well-known/captcha/`). WordPress `/wp-json/`, `/feed/`, and `/sitemap.xml` on the same host get the same 202. Stop. Do not solve it.
