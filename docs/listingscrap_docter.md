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
| Elmhurst Village (`elmhurst-village`, UCF) | `realpage_cms_proxy` on `https://www.elmhurstvillage-apts.com/Floor-plans.aspx`. The www host 301s to the apex, and `https://elmhurstvillage-apts.com/CmsSiteManager/callback.aspx?act=Proxy/GetFloorPlans` is HTTP 404 (Jonah `PHPSESSID`, not Cloudflare). The floor-plans page is `https://elmhurstvillage-apts.com/floorplans/` (HTTP 200, `generator` Jonah Systems). | `jonah_app_json` reads `<script id="jd-fp-data-script-app">` in that one response. 2026-12-18: 20 priced available units (Sterling 1/1 846 sqft, Lexington 2/2 1089, Cambridge 3/2 1306). `pricingReflectFees: true` means `rent_min` is the Total Monthly Leasing Price and `price_entity.adjusted.low_no_fees` is the labeled Base Rent. Floor-plan images are each unit's `thumbnail.src` SVG on `elmhurstvillage-apts.com`. Not a 403. |
| Knights Landing Apartments (`knights-landing-apartments`, UCF) | `inventory_models` on `http://knightslanding.pmiflorida.com/models/` failed in the refresh with `Remote end closed connection without response`. The site is Razz (`$inventory`, `x-razz-app: frontend-client`). `https://knightslanding.pmiflorida.com/models/` is HTTP 301 to `/models`, then HTTP 200. Default images are `https://ucarecdn.com/{uuid}/`, which is HTTP 404. | Pin the https URL and `params.image_base` = `https://images.myrazz.com/uc-image/` (the JSON-LD `layoutImage` host; same opt-in as Valencia at Doral). That URL is HTTP 200 `image/png`. 2026-12-18: 2x2D $1,516 and 2x2U $1,472, both 2 bd / 2 ba, 1000 sqft. The models JSON has no availability string. From this VM, Python followed the http 301 and got 200 once; the pin no longer depends on that cleartext hop. |
| `publish_buildings.py` `cmd_plan` | `UnboundLocalError: cannot access local variable 'held'`. `cmd_plan` calls `held()` (the `publish_hold` lookup) and also unpacks `building_ops` into a local named `held`, so Python treats every use of `held` in that function as the local. | The hold reason is `hold_reason` in `building_ops` and `cmd_plan`. `held()` is unchanged. `building_ops` was the only other function with a local of that name; it never called `held()`, and it uses `hold_reason` now so a later edit cannot trip the same shadow. Regression: `aggregator/test_listing_doctor.py` `test_cmd_plan_does_not_shadow_held`. |
| The Rise at Northgate (`the-rise-at-northgate`) | `entrata_pp` on `https://riseatnorthgateapts.prospectportal.com/college-station/the-rise-at-northgate/student/` is Cloudflare 403 (`Cf-Mitigated: challenge`, CF-RAY `a6bcc891296ffc18-IAD`, 5592 bytes, title "Just a moment..."). | Off-portal GMH feed. `wp_entrata_json`, `https://www.riseatnorthgate.com/floorplans/`, `api_url` `https://www.riseatnorthgate.com/wp-json/gmh-student/floorplans/categories` (HTTP 200). 15 priced plans. |
| The Jay College Station (`the-jay-college-station`) | Same wall on `https://thejaycollegestation.prospectportal.com/college-station/the-jay/student/` (403, CF-RAY `a6bcc8928821aa2d-IAD`, 5542 bytes). | `lv_fp_ajax` on `https://www.thejaycollegestation.com/floorplans/` (HTTP 200). The ajax cards are priced. Studios (Pecos, Pedernales) are `Studio \| 1 BA`. |
| The Lofts at Wolf Pen Creek (`the-lofts-at-wolf-pen-creek`) | Same wall on `https://loftsatwolfpencreekapts.prospectportal.com/college-station/lofts-at-wolf-pen-creek-new/student/` (403, CF-RAY `a6bcc89e0a7cd65d-IAD`, 5642 bytes). `https://entrata.loftsatwolfpen.com/` is 404. | `webflow_fs_floorplans` on `https://www.loftsatwolfpen.com/floor-plans` (HTTP 200). Classic and Renovated prices. B4's room field is `4 Beds \| 2 Bedroom` and the printed classic price is $499; stored as printed, beds 2. |
| Cherry Street (`cherry-street`) | `gogetter_wc_floorplans` returned 0 rows. | The rates URL is SiteGround `sgcaptcha`, not a markup change. Needs a box Chrome HTML capture of `https://cherrystreetapts.com/rates-floorplans/`. Parser unchanged. |
| Sierra Condos (`sierra-condos`) | `http://sierracondosbcs.com/floorplans/` — refresh error `Remote end closed connection`. | URL is `https://www.sierracondosbcs.com/floorplans/`. `jsonld_offers` still reads the offers. |
| Canyon Village Apartments (`canyon-village-apartments`) | `http://www.liveatcanyonvillage.com/floorplans/` — same cleartext failure. | URL is `https://www.liveatcanyonvillage.com/floorplans/`. |
| Eastmark Apartments (`eastmark-apartments`) | `entrata_pp` returned plan names and a special, no beds and no rents. PR #5's Total Monthly Leasing Price path does not match this page (zero `pp-tmlp` / "Total Monthly" nodes). The portal is HTTP 200 from this VM. | Variant A reads `.current-discounted-price` and `.fp-details` when the card has no option row. Option-row cards are unchanged. |
| Saddlewood Club (`saddlewood-club`) | `text_plan_live` returned 3 unpriced rows. The rents ($899, $999, $1,149) are still on the page. | Rent-pair reader inside `text_plan_live`. |
| Sterling College Station (`sterling-college-station`) | `jonah_detail_json` stored `rent_min` blank and "0 available" for every plan. The list page prints Starting at $1,209 and the other ten starts. | `jonah_app_json`. Card price fills a blank JSON rent only. |
| University Trails (`university-trails`) | Scrape has plans and no prices. | Confirmed removed. `data-price-max="0"` on every card. Detail pages say Call for Pricing. No dollar amount on the floor-plans page. Pin stays `villas_wp`. No rent invented. |

## Patterns

- **Jonah app JSON (`jonah_app_json`).** A Jonah redesign can keep a `/floorplans/` path and drop RealPage. If the listing HTML contains `id="jd-fp-data-script-app"` and a `units` array, read that document. One request, no 2-second hop per plan. Leave `jonah_detail_json` on sites whose prices exist only in `jd-fp-data-script-resource` on each plan page. When `pricingReflectFees` is true, store `rent_min` as `total_price_with_mandatory_fees` (`price_basis: total`) and `adjusted.low_no_fees` as `base_rent`.
- **Razz `$inventory` images.** `inventory_models` builds `https://ucarecdn.com/{uuid}/` unless the pin sets `params.image_base`. On a Razz page that is HTTP 404. The page's own JSON-LD `layoutImage` uses `https://images.myrazz.com/uc-image/{uuid}/`, which returns the PNG. Set `image_base` to `https://images.myrazz.com/uc-image/`. Do not change the user-agent.
- **Publisher `held`.** In `tools/rmr-building-publisher/publish_buildings.py`, `held` is the function that reads `publish_hold` from `out/buildings.json`. Do not give a local that name in a function that also calls it.
- **Prospect portal 403, marketing feed still open (Texas A&M, 2026-12-18).** `riseatnorthgateapts.prospectportal.com`, `thejaycollegestation.prospectportal.com`, and `loftsatwolfpencreekapts.prospectportal.com` return Cloudflare 403 `Cf-Mitigated: challenge` (`Just a moment...`) to plain HTTP from this VM. Do not capture those in Chrome when the marketing site already publishes the rents. Rise at Northgate: `https://www.riseatnorthgate.com/wp-json/gmh-student/floorplans/categories` (`wp_entrata_json`; `drop_generic_rate_label` drops a rate label that is only "Starting at"). The Jay: `lv_fp_ajax` on `https://www.thejaycollegestation.com/floorplans/` (`action=fp_submit_search`). Studios there read `Studio | 1 BA` with no `BR`. The Lofts at Wolf Pen Creek: `webflow_fs_floorplans` on `https://www.loftsatwolfpen.com/floor-plans`. Each `w-dyn-item` has Classic $ and Renovated $ beside numeric Room fields. `entrata.loftsatwolfpen.com` is 404. These are plan rows, not the old portal's unit rows.
- **Entrata `.fp-card` with no option table.** Eastmark's conventional page is HTTP 200 and is not the Total Monthly Leasing Price card. Variant A used to emit the title with an empty rent when `.fp-options-table .option-row` was missing. The rent is `.current-discounted-price`, beds/sqft are `.fp-details .dynamic-text-before` / `.dynamic-text-after`. A card that still has option rows keeps that table's rent.
- **Vanilla rent pairs.** Saddlewood prints `Bedrooms` / `Bathrooms` / `Sq. Ft.*` / `Rent` with the value in `<p align="right">`. The line reader matches `1 Bedroom / 1 Bath` and looks only three lines ahead, so the rent (the fourth line) was dropped. `text_plan_live` reads the pairs when a `<p>Rent</p>` group is present. A page without that group stays on the line reader.
- **Jonah card "Starting at" when `rent_min` is blank.** Sterling's `jd-fp-data-script-app` has an empty `units` array and 11 floor plans with `rent_min` blank and `availability_count` 0. The same HTML prints `Starting at $X` on `jd-fp-card-info__text`. `jonah_app_json` uses that figure only when the JSON has no rent. A plan that already has `rent_min` (Elmhurst) is unchanged. One request; no per-plan hop.
- **apts247 http reset.** Sierra Condos and Canyon Village answer on `https://www.<host>/floorplans/` (JSON-LD offers, HTTP 200). The cleartext URL is what the refresh reported as `Remote end closed connection`. Pin the https URL the host redirects to. From this VM, Python followed the http 301 and got 200 once; the pins no longer depend on that hop.
- **SiteGround `sgcaptcha` is not an empty floor-plan page.** Cherry Street `https://cherrystreetapts.com/rates-floorplans/` and `https://www.cherrystreetapts.com/rates-floorplans/` are HTTP 202, about 185 bytes, a meta refresh to `/.well-known/sgcaptcha/?r=%2Frates-floorplans%2F`. There is no `.floorplan-cards` in that body, so `gogetter_wc_floorplans` returns 0 rows. Do not solve it. Capture the rendered page in box Chrome and run the same backend on that file.
- **LeaseLeads `data-price-max="0"` plus "Call for Pricing".** University Trails' floor-plan cards and the 1x1 / 2x2 / 3x3 / 4x4 detail pages have no dollar amount. The rents were taken off the public page. Leave the pin on `villas_wp` and do not invent a price.
