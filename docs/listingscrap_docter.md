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

## FIU error batch (2026-12-18)

Shared extractor and the nine named pins. Nothing here is a live Rate My Rent write. `w2_holds.json` was not edited.

| Building | What was wrong | Fix |
|---|---|---|
| `realvista_rentals` (every FIU condo pin with `params.history_file`) | Past rents are read from gitignored `data/fiu/cache/platinum/area.json`, written by `aggregator/showcaseidx_area.js` against contactplatinum.com's public ShowcaseIDX sold search. A fresh clone has no file. Buildings with nothing for rent today raised `FileNotFoundError` (copy-and-compare then kept the previous rows, or a hard failure when there was no previous run). | `load_past_history` rebuilds that file on a miss. The sold search of one box stops after about nine pages (page 10 was empty while total was still 7,473), so a box over 400 is split in four, same as `showcaseidx_area.js`. Box: south 25.7064, west -80.4323, north 25.8019, east -80.3080. 10 seconds between pages (showcaseidx.com robots.txt crawl-delay). The guest token is read from `https://contactplatinum.com/florida-search/` and is not stored. Kept fields match `showcaseidx_area.js` (no agent, office, phone, email, or remarks). The cache is written only after every box finishes. Later buildings in the same process reuse it. A 403 or 429 is not retried. A 502, 503, or 504 is retried three times at the same crawl-delay (one run hit a 502 mid-walk). |
| Red Road Apartments (`red-road-apartments`) | ResMan portal returned 0 rows. | Not a moved URL. `https://www.pmiflorida.com/properties/red-road-apartments/` still links `a=1536&p=49ece7de-efec-4135-82eb-b03d6d83486d`. On 2026-12-18 the portal says there are no available units. 0 rows is an empty list. The name stays in `w2_holds.json`; that file was not changed. |
| Valencia at Doral (`valencia-at-doral`) | Pin URL was `http://`. | `https://www.valenciaatdoral.com/models`. `params.image_base` was already `https://images.myrazz.com/uc-image/`. Live: 19 rows, 18 priced, $2,115–$3,420. ucarecdn.com 404s for these uuids; myrazz returns the PNG. |
| The Landmark South (`the-landmark-south`) | Pin URL was `http://`. Images were built as `https://ucarecdn.com/<uuid>/`, which 404s. The same uuid on `https://images.myrazz.com/uc-image/<uuid>/` is a 200 PNG (same host Valencia already uses). | `https://www.thelandmarksouth.com/models` and `params.image_base` `https://images.myrazz.com/uc-image/`. Live: 31/31 priced, $2,196–$3,614. |
| 800 Capri (`800-capri`) | Pin URL was `http://`. | `https://800capri.com/apartments/`. Live `text_plan_live`: 4/4 priced, $2,145–$2,675. |
| Imperial At Kendall (`imperial-at-kendall`) | Pin URL was `http://`. | `https://www.imperialatkendall.com/`. Live `text_plan_live`: 3/3 priced, $1,850–$2,450. |
| The Upland at Hialeah (`the-upland-at-hialeah-luxury-apartments`) | Pin URL was `http://www.theuplandliving.com/residences/`. `https://www.…` answers 301 to `http://theuplandliving.com/residences/`, and that HTTP hop is what closes. | `https://theuplandliving.com/residences/` (no www) is HTTP 200 and does not redirect. Live `fp_units_modal_v2`: 12/12 priced, $2,000–$3,500. |
| Legacy Palm Isle (`legacy-palm-isle`) | Pin URL was `http://`. The existing text pattern still matches the page. | `https://legacypalmisle.com/`. Live: 6/6 priced, $2,325–$2,675. |
| Sunset Way Apartments (`sunset-way-apartments`) | `range_fallback` on the Harbor Group home page. Not the Suncadia-style upstream 503 on this read (the home page returned 200). The home page's Knock `dniId` is `2511eb5ec587ccd9`, which is property `2011847`, "(SNS) Sunset Way", the same doorway lookup as 275 Fontaine Parc. | Backend `knock_doorway`, URL the floor-plans page, `params.property_id` 2011847. Live: 31 rows, 26 priced, $1,150–$1,625. Five layouts have no unit listed. |
| Residences at Grove Station (`residences-at-grove-station`) | Publisher hold `no_prices`. | The Repli360 feed is the price source. Live 2026-12-18: 15 plans, 5 priced $2,498–$3,419 (C, D, F, B, A). The other 10 are "Call for Pricing" with `data-min-price="0"`. No second endpoint publishes those rents. A scrape that includes the 5 priced plans does not meet the publisher's no-prices hold (that hold is zero priced rows while the site has 3+). Pin left on `repli360_feed`. |
| `publish_buildings.py` plan | `get_building` raises `RuntimeError` when a building id was merged into another, and that aborted the whole plan. | `fetch_profile` returns the message and the plan records `skipped, merged building: <objectID> (id <bid>): …` and continues. Any other `RuntimeError` still raises. Apply exits with that message instead of applying. |
| 17 stale `rmr_ids.json` entries | Sibling `realvista_rentals` pins were published as their own buildings (`new_applied.jsonl` status done) and later merged into five survivors. | Removed the 17. Survivors kept: fox-chase-condominium-2 **6748**, international-princess-condominium-1615-sw-122nd-ave **6397**, the-pinebark-subdivision-840-nw-87th-ave **6720**, royale-green-condominium-12850-sw-43rd-dr **6682**, the-fountains-at-fontainebleau-no-4 **6573**. This VM has no Rate My Rent credentials, so the merge was not re-read with `get_building`. The 17 are the complete other published realvista ids in those five communities. |

The 17 removed ids: fox-chase-condominium-1 (6746), fox-chase-condominium-3 (6740), international-princess 11765 (6355), 11789 (6368), 11841 (6374), 12015 (6403), 1405 (6391), pinebark (6709), pinebark-condominium (6723), royale-green 12800 (6670), 12810 (6679), 12811 (6663), 12820 (6685), 12860 (6697), fountains no-1 (6592), no-2 (6589), park 9350 (6579).

Plain `http://` on Valencia, Landmark, 800 Capri, Imperial, and Legacy Palm Isle also returned 200 from this VM on 2026-12-18. Those pins are https anyway, because a closed HTTP connection was the reported failure and https returned the same rows. Upland is the exception: `https://www.theuplandliving.com` 301s back to `http://theuplandliving.com`, so the pin is the non-www https URL that answers 200.

No building in this batch needed a `data/fiu/chrome_pages/` capture. None of these hosts stopped on a non-interactive Cloudflare, SiteGround, or Akamai interstitial.
