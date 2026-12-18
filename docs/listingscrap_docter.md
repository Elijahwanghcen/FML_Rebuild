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
| Ohio State campus id | `campuses/ohio_state.json` had no `rmr_campus`. `publish_buildings.py` then asks Rate My Rent for `ohio-state`. The live campus id is `osu` (`new_profiles.py` already maps it that way). No other `campuses/*.json` has the key yet; it is a top-level string. | `"rmr_campus": "osu"`. |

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
