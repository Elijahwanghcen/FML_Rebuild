# New campus runbook: from nothing to a campus fully on Rate My Rent

**Audience:** whoever brings a new university onto Rate My Rent (Elijah, Claude, a Grok Bot). For keeping an
existing campus fresh, use [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md). The rules for each step live in the playbooks;
this file is the order, the commands, and the checks between stages.

FML_rebuild stands alone (2026-11-30): every extractor, fingerprint, test and updater that FML_Data had is in this
repo (`reference/legacy_ut_scraper/`, `tools/rmr-discrepancy-updater/`). Nothing here needs an FML_Data checkout.

## What "fully captured" means

A campus is done when, on the live site, every building that passed the publish gate (PLAYBOOK Part 2 §6) has:

| Part | Where it comes from | How it reaches the site |
|---|---|---|
| Profile: name, aliases, address, pin, website, type, amenities | discovery + `enrich_site` / `enrich_amenities` / `build_json` | `tools/rmr-building-publisher/new_profiles.py` build → approve → load (§5a) |
| Floor plans: label, beds, baths, sqft, rent, availability, plan image | `enrich_listings` → locked `listing_config.json` → `refresh_listings` | `tools/rmr-building-publisher` (§5b) |
| Photos: cover + 5 or more non-layout photos (PLAYBOOK Part 3 R2.1), or a recorded reason | `building_photos.py` + a look by eye | `tools/rmr-building-publisher` (fills an empty gallery only) |
| A weekly refresh that keeps the plans current | `refresh_listings.py` (no LLM, no crawling) | same publisher, dry run → approve → apply |
| Walk time to campus and Google rating | `places_enrich.py` (Routes API walk to the campus geofence + Place Details rating) | UT: `update_listing` + product tables; profile campuses: `shared/campus-places/<campus>.json` (Stage 3b) |

UT is the one exception: its plans live in the Find My Lease listing catalog, so they go through
`aggregator/emit_flat_units.py` → `tools/rmr-discrepancy-updater` instead (GROKBOT_HANDBOOK §6).

## Stage 0. Before you start

- Google Places key in the gitignored `.env` (`GOOGLE_PLACES_API_KEY`). Never commit Google pins or `cand_places*`.
- Playwright installed globally (`npm i -g playwright`, `npx playwright install chromium`), `NODE_PATH=$(npm root -g)`.
- The RMR MCP is configured in `~/.claude.json` (`mcpServers.rmr`). The campus must exist on the site: ask Elijah
  for its campus id and put it in `campuses/<slug>.json` as `"rmr_campus"` (default: the slug with dashes).
- **The site side is code, not MCP.** A campus whose listings are its building profiles (A&M today) needs an entry in
  rate-my-rent `worker/campus-catalog.ts` `PROFILE_CAMPUSES` (campus pin, label, city, area renames, cover colors) and
  the lease product built for it (`scripts/products.mjs`, as `products/tamu-rent.tsx`). That is a rate-my-rent PR;
  ask Elijah before Stage 5, since nothing shows on the site without it.
- **Walk geofence (research, before any walk time):** "walk to campus" is measured to the nearest edge of the MAIN
  campus, the dense core of classroom buildings, not the university's whole landholding (OSM's A&M outline is
  8.3 x 5.7 km of farms, West Campus and research park). Steps:
  1. `python3 aggregator/campus_geofence.py <slug> --suggest`: OSM's university outline and the named major roads around it, in OSM spelling.
  2. Compare with the campus map on the university's own site and pick the 3-6 streets that wrap the main campus.
  3. `python3 aggregator/campus_geofence.py <slug> --streets "<A>" "<B>" "<C>" "<D>" --write`, streets in order around
     the campus. Corners come from the OSM intersection nodes; a grade-separated crossing uses the midpoint of the
     closest approach. The report flags any edge where the real road bends more than 80 m: add that bend as a
     corner (one more street argument).

  It reproduces both existing campuses: A&M (University Dr, Texas Ave, George Bush Dr, Wellborn Rd) within 12 m of
  the hand-built corners, and UT's FML_Data box (MLK, San Jacinto, Dean Keeton, Guadalupe) within 40 m.
- Budget the hand steps: the campus directory and Reddit are collected in Elijah's Chrome, and about 40% of A&M's
  buildings needed a look at their site in Chrome before their listing source was right.
- **Two long-lived browsers, never one per page** (2026-12-14). Both are plain Chrome windows that stay open between
  runs and agents; never kill them and never clear their profiles:

  | Browser | Port / profile | Used by |
  |---|---|---|
  | Scrape Chrome | CDP 9335, `~/.fml_scrape_profile` | every Playwright route (`render.js`, `fingerprint.js`, `dom_*.js`) through `aggregator/shared_browser.js`, loaded by `common.py` via `NODE_OPTIONS`; started on first use (spawn lock), `FML_SHARED_BROWSER=0` turns it off |
  | Reddit Chrome | CDP 9333, `~/.fml_reddit_profile` | `reddit_fetch.js` only; Elijah logs in once; one tab per campus, all sharing Reddit's quota (PLAYBOOK Part 1 Source 5) |

  Every browser read failing with "Assertion error ... service_worker" means a site's service worker outlived its tab. Don't restart
  Chrome: `aggregator/orphan_worker.js` (loaded by `shared_browser.js` and `render_clean.js`) makes the readers ignore it. Re-read the
  pages crawled while it failed. With several campuses at once, 4 browser workers per campus at most: each attach waits on all open tabs.

  A fresh Chromium per site looked like a bot and lost every cookie and Cloudflare clearance. The scrape Chrome also
  passes DataDome interstitials on its own (The Deco's RealPage page, OSU): a site is "blocked" only after it fails
  there too.
- **Several campuses at once** (ASU, UCF and OSU ran in parallel, 2026-12-14):
  - one agent per campus; Reddit runs from the main session, one tab per campus behind the shared quota gate
    (`data/_reddit_queue/lanes_2026-12-15.sh`, PLAYBOOK Part 1 Source 5); campus agents never start it themselves;
  - every write to a shared file (`aggregator/listing_adapters*.py`, `layout_only.py`, `refresh_listings.py`,
    `data/*/listing_config.json`, `data/*/resolutions.json`) under the lock:
    `until mkdir ~/FML_rebuild/.cfg_edit.lock 2>/dev/null; do sleep 5; done` … `rmdir ~/FML_rebuild/.cfg_edit.lock`,
    re-reading the file after taking it. New backends are opt-in by pin; `detect()` changes only with a UT + A&M
    row check (3 locked buildings each give identical rows);
  - models: the orchestrator and builders (new readers, locking, identity calls) on Opus; search and recording passes
    (Stage 2b) on Sonnet, read-only, writing one JSON + one `.md` per campus. Claude in Chrome agents share the
    window: each opens and closes only its own tabs.

## Blocked sites: run UT's ladder before anything is called blocked (2026-12-17)

A 403 or a bot-check page on one plain request is a lead, not a verdict. On the first 12 campuses research agents
logged 182 hosts as blocked that way, and 155 of them opened with UT's ladder (GROKBOT_HANDBOOK §2.3; PLAYBOOK Part 2
§2d, §4 catalog). Agents still never get past a check themselves: they record the host in their `blocked_*.json`, and
the main session runs the ladder:

```bash
cd aggregator
python3 blocked_sites.py            # merge every campus's refusals -> data/_orchestration/blocked_sites.{json,md}
python3 block_check.py              # UA -> curl -> shared scrape Chrome, one request per step -> block_check.json
python3 block_check.py --pms        # still blocked: the building's pin, or the PMS reader detect() finds
python3 block_check.py --probe      # robots/terms-ban hosts in data/site_permissions.json: can it be read? (nothing stored)
python3 reopened_refill.py          # buildings on hosts that now open: re-read pages, fill amenities, photo picks for the eye check
```

1. **Plain HTTP with the full Chrome UA** (`common.UA`). A short or old UA was the "403" more often than a real block.
2. **curl.** Some hosts refuse Python's TLS but serve curl.
3. **The leasing platform's own page or feed** (PLAYBOOK Part 2 §4 catalog): a marketing site with no prices usually
   links to one, and those pages are public.
   - RentCafe: `<x>.securecafe.com/onlineleasing/<slug>/floorplans.aspx`. DTN's 35 MSU buildings were priced this way.
   - Entrata: `/<city>/<slug>/student/` or `entrata.<site>`.
   - SightMap, Knock, Repli360, AppFolio `/listings`, RealPage OLL.
   - Look for an XHR to another host in Chrome's network panel. That host is usually not behind the property's Cloudflare.
4. **The shared scrape Chrome** (CDP 9335, `~/.fml_scrape_profile`). It passes non-interactive "just a moment" and
   DataDome pages the way any visitor's browser does.
5. **Elijah's own Chrome.** A host still at `needs_person` usually shows no check at all to a person's browser. Try
   step 6 first. Only a site that shows a real check in Claude in Chrome goes to Elijah, who clears it himself. For a
   refreshable route, he clears it in the **scrape Chrome window**; the clearance stays in that profile. A check cleared
   in his everyday Chrome does not carry over, because Cloudflare ties the clearance to the browser fingerprint. The
   other route is for the owner to allowlist our UA.
6. **Frozen rescue with Claude in Chrome**, last. On 2026-12-17 all 12 "interactive check" sites opened with no check
   at all in Elijah's own Chrome. Their check fires only on automated visits. So step 5 is rarely needed: read each site
   once in Claude in Chrome. One in-page script gathers the plan cards, the amenity list and the photo URLs (RentCafe
   sites: from the plan cards, the `/amenities` page and the full-size images on resource.rentcafe.com). Save one JSON per
   building in `data/_orchestration/chrome_capture_<date>/`, then:
   - `aggregator/chrome_capture_merge.py` puts in rents, amenities and clears holds;
   - `aggregator/chrome_photos.py sheets` → eye check → `drops.txt` → `chrome_photos.py apply` handles the photos.

   **The rents also need a pin, or the next full refresh drops them.** `refresh_listings.py` writes the new units file
   only for buildings with a `listing_config.json` pin. `chrome_capture_merge.py` (12-17 version) only appends rows to
   the latest units file. For each captured building with no working pin:
   - write `data/<campus>/rescues/<objectID>.json` (`source_url`, `backend`, `captured_at`, `how`, `rows`, the shape
     of `data/ut_austin/rescues/*.json`);
   - add a locked `headed_rescue` pin whose `params.file` is that **repo-relative** path.

   The refresh then replays the rows every week and lists any older than 14 days under "Frozen rescues". On 2026-12-17,
   9 of the 10 captured buildings had no pin (all except The Howell).

   Captured numbers are frozen: the weekly refresh still can't read these sites. Before adding captured rents, check
   that the building has none already (two were already priced by another pin). Lazy-load galleries can give 42-pixel
   placeholder links; take the URLs from the network log instead.

Hosts that ban automated reads by robots.txt or terms go in `data/site_permissions.json` with `enabled: false`. Every
fetch and extractor refuses them until Elijah records the owner's OK and flips the flag (PLAYBOOK Part 3 R1.3).
Hosts that open after the ladder get `status: "reopened"` in `off_limits_sites.json`, so the scans use them again.

**Then lift the holds.** A building held only because its site was blocked keeps that `publish_hold` until someone
removes it. Nothing lifts it on its own: Washington's `auto_hold.py` only warns. The hold lives in
`roster_enrich.json`, plus `holds.json` on campuses built with `gen_holds.py`. `out/buildings.json` is rebuilt from
those, so clearing it there alone is undone. Once the building has rent or layouts again:
- move the reason to `publish_hold_before`;
- add a `hold_cleared` note.

`chrome_capture_merge.py` does this itself.

On 2026-12-17, 39 held buildings (MSU 10, UW 29) still carried a bot-check hold although their sites had reopened.

## Stage 1. Discovery (PLAYBOOK Part 1)

1. Write `campuses/<slug>.json` (PLAYBOOK Part 1 §1). Include `neighbor_cities` (Bryan for College Station).
2. Collect the hand sources (PLAYBOOK Part 1 §2: campus directory through Chrome → `recv_local.py`; Reddit with
   `reddit_fetch.js`). Directories and listing sites are lead lists only: never a source of rent, photos, amenities
   or the website (`common.is_ils`). Reddit is slow on purpose (varied 6-40 s pauses, rests, 429 backoff; PLAYBOOK Part 1
   Source 5): the 3-campus queue (OSU, ASU, UCF: ~400 threads) took about 2 h 20 min, after a 4 h 429 cooldown caused by parallel runs. Start it early and let the rest of Stage 1 run beside it.
3. `aggregator/run_campus.sh <slug> [topN]` runs discovery → merge → roster → resolutions → enrichment → listings →
   `build_json`. Every response is cached, so a re-run after a usage-limit stop costs nothing. **Write the topN you
   used into `campuses/<slug>.json` as `"roster_top_n"`**: without it a later roster re-run can pull in buildings that
   were cut (ASU and UCF, 2026-12-15, had to be patched by hand; see "Changing the roster after the build").
4. Check (PLAYBOOK Part 1 §5): identities verified, rebrands merged, offices and locators dropped, no hijacked domains,
   the reference list compared (`campus_completeness.py`). Fix by editing `data/<slug>/resolutions.json` and re-running.
5. **Not-a-rental and too-small checks, before any pricing work** (PLAYBOOK Part 1 §5a-3). 16 of ~505 ASU/UCF/OSU buildings
   were priced for nothing and dropped later: HOA-only condo sites, for-sale towers, closures, a university-hall
   conversion, subsidized housing, a manager's office, a building outside the area, an address with no parcel,
   townhomes or condos with no manager, plexes under ~5 units. Each goes to `REJECT_PROPERTY_ROW` with its reason.

6. **Settle every flagged pin** (PLAYBOOK Part 1, coordinates): `python3 aggregator/pin_check.py <slug> --apply`, then
   the `needs_web` list in `data/<slug>/pin_check.md` by hand (web search the address, look at the point on
   openstreetmap.org in Claude in Chrome, add a `web_verified` entry to `coord_overrides.json`, re-run `--apply`).
   A flagged pin is left off the site's map, so skipping this ships buildings with no pin (245 of 2,877 on the
   first 12 campuses).

Exit check: `data/<slug>/out/buildings.json` holds only `publish` buildings you would defend one by one, and none
of them has `coord_review: true`.

## Stage 2. Listing sources (PLAYBOOK Part 2 §4)

`enrich_listings.py` already tried every adapter and froze the winner per building in
`data/<slug>/listing_config.json`. Since 2026-12-15 it also does, by itself, for every building still unpriced after
the adapters (PLAYBOOK Part 2 §4r): follows one link to Apply / Availability / portal hosts / brochure PDFs and runs
detection there, reads a stated range or "from" rent off the building's own pages (`range_fallback`), records evidence
for `no_public_pricing` (a quoted phrase and no portal link), flags layout pages whose rows have no plan names, and
crawls the building's own domain before a corporate parent page. Read `coverage_flags` (`layout_qc:*`) and the tried
list's `no_public_pricing_check` (valid / unverified) in `listings.json`. Now make each one production-safe:

1. **No saved pages.** A config whose backend is `text_plan_list` or that has `params.html_files` is refused by the
   refresh (`saved_html_banned`). Move it to a live adapter. `detect()` spots these site types on its own:

   | Site type | Adapter |
   |---|---|
   | Plans printed in the page | `text_plan_live` |
   | RentCafe (403 to plain HTTP) | `rentcafe_ysi`; the "oculus" theme needs `rentcafe_cards` |
   | Entrata portal | `entrata_pp` |
   | Landmark lv-master WordPress | `lv_fp_ajax` |
   | LeaseLeads iframe | `leaseleads_embed` |
   | beSwifty WordPress | `swifty_fp_ajax` |
   | `$inventory` models JSON | `inventory_models` |
   | Duda + AppFolio | `duda_appfolio_feed` (+ `address_match` for a manager's feed) |
   | Westside Group | `westside_prose` |

   The A&M and UT write-ups have the details: `docs/lessons/2026-11-25-am-saved-html-rescue.md`,
   `docs/lessons/2026-11-30-ut-standalone-parity.md`.
2. **Find the platform in Chrome when detection fails** (network panel: which XHR carries the plans). Write the
   adapter in `aggregator/listing_adapters.py` (HTTP) or `aggregator/dom_*.js` (browser). Never edit
   `reference/legacy_ut_scraper/extractors/dom_extract.js`: it must stay a byte copy (`scripts/sync_fml_extractors.py --check`).
3. **Rescue files** only for a site that blocks every route: `data/<slug>/rescues/<objectID>.json`, repo-relative
   path, and say it is frozen: a rescue never updates by itself. Count rescues in the report. A frozen rescue reports
   `ok` every week with the same rows, so the publisher shows "0 changes" and the site keeps old prices (A&M, 12-13:
   13 rescues from 11-17 were still the live prices). Prefer, in order: a live adapter (most Entrata portals work
   headless with `entrata_pp`), then a weekly one-day patch from Claude in Chrome
   (`aggregator/chrome_rescue_patch.py`: the config stays on the live adapter). The refresh report lists rescues older
   than 14 days under "Frozen rescues"; that list should be empty.
4. **Lock** each building you checked by hand: `"locked": true`, `extractor_type`, `source_type`,
   `locked_from: "<slug>_live_verified_<date>"`. Locked buildings also produce the 20-column FML sheet.
   `listing_config.json` `properties` is a **list**. A pin written by hand needs every field the refresh reads:
   `objectID`, `property_name`, `address`, `building_type`, `backend`, `url`, `params`, `extractor_type`, and
   `source_id` = `"src_" + sha1(json.dumps([backend, url, params minus location_filter], sort_keys=True))[:8]`
   (`enrich_listings.py`). Without them `refresh_listings --only` stops with a KeyError. Verify a pin live with
   `locked_scrape.scrape_property`, then merge it into the day's files with `--only <ids> --patch`.
5. **Layouts even without rents.** A site that shows named plans ends with named rows, image and "Call for pricing"
   (`plan_gallery`, or the backend with `params.unpriced_label`). `no_public_pricing` is only for a site with no
   layouts at all, with the quote that says so.
6. **Images next to price cards can be photos.** On Wix-style price cards the refresh's saved-page image step picked a
   bathroom photo as a 2BR plan (Tempe Palms). Look at every plan image; set `params.no_page_images` on pins whose page
   has no plan drawings.

Exit check: `python3 -u refresh_listings.py <slug>` ends with no `WARNING ... skipped` line, and every failed building
in `out/refresh_<date>.md` has a reason you accept (site down, no public pricing, condo with no plans).

## Stage 2b. Unpriced passes (find rent the adapters missed)

Stage 2's automatic hop and range fallback would have priced 16 of the 33 buildings these passes found on ASU/UCF/OSU
(measured 2026-12-15, POSTMORTEM_PRICING_2026-12-14 "Measured"). The passes still run, on whatever is left unpriced:
manager portfolios, local realtors, renamed buildings and sites with no link to their portal are not automatic.

After Stage 2, ASU/UCF/OSU still had 127 buildings with no rent. Three search passes plus builds took them to 30, all
of which are real but have nothing to show (2026-12-14/15). Run them in this order, each on what the previous one left.
Every pass is **read-only research** by a Sonnet agent with Claude in Chrome, in its own tabs. It writes
`data/<slug>/<pass>.json` (one object per building: verdict, url, how the page shows prices, platform, price samples,
notes) plus a short `.md`. An Opus builder then turns the finds into locked pins (reusing the catalog in PLAYBOOK Part 2
§4) and patches them in with `--only --patch`.

| Pass | Input | What it searches | ASU/UCF/OSU yield |
|---|---|---|---|
| 1. Second pass (`pricing_second_pass.json`) | every building with no priced row | Bing `"<name>" <college>`, `"<name>" <city> apartments`; the building's own site, a renamed site, its portal (securecafe, rentcafe, entrata, appfolio, sightmap, ...), the manager's portfolio page, the university's page | 127 searched → 32 priced sources, 40 "site, no prices" (24 of them got layouts), 35 listing-site-only, 11 not found, 9 not rentals |
| 2. Local realtor pass (`realtor_pass.json`) | listing-site-only + not found | Local brokerages with a page per building or community (like uptownrealtyaustin.com/communities/...), their IDX rent feeds, small local managers' own listings (AppFolio, Buildium, Propertyware, Rentvine, Wix landlord pages). Rename leads too | 46 searched → 12 priced (Kenneth James Realty feed, Gerson AppFolio, Nexus Propertyware, 7rent, Sono Tempe, Camden Tempe, East at Innovation's SightMap) |
| 3. Manager-first pass (`third_pass.json`) | everything still empty | Who manages it: site footer, resident-portal host, "managed by" on listing sites (as a lead only), the **county assessor / auditor parcel record** (owner LLC, mailing address, unit count; Maricopa's public ArcGIS parcel layer works when the assessor site is behind Cloudflare). Then that manager's own listings. Also: real unit count, in the area or not, market-rate or not | 47 searched → 6 priced, 5 layouts, 7 drop candidates |

Rules for every pass:
- A 403 or bot check on a source is recorded, with its URL, in the pass's `blocked_*.json`, not given up on: the main
  session runs the blocked-site ladder ("Blocked sites" above) before the building is called blocked.
- Search with **Bing first**; Google flagged "unusual traffic" after ~30 searches. Pause 5-10 s between searches.
  Never solve a CAPTCHA, never log in, never submit a form.
- A source must pass `common.is_ils(url) == False` and must not be a listing site that `is_ils` misses: national
  portals (Realtor.com, Redfin, Trulia, HotPads, Rent.com, Apartment List, Zumper, Craigslist, Facebook, Dwellsy,
  RentalSource), national franchise portals (a local office's own page can count; say it is borderline). A local
  apartment locator is allowed only as the last fallback, when the building has no site, manager page or portal of
  its own (`source_type: "locator"`; Elijah, 2026-12-15).
- **Identity:** the address on the source must match ours. A near miss (1921 vs 1923/1925 E Hayden Ln, 600 vs 800 E
  Curry, 12518 vs 12530 Innovation East Dr, 121 vs 123 E Broadway, a different name at the same address) goes to
  Elijah. Once approved, the pin note and `resolutions.json` `listing_note` say "identity approved by Elijah <date>"
  and the roster address stays unchanged.
- A renamed building is found by its **address**, then searched under the new name (Hudson at East = East at
  Innovation, Tides at South = Sono Tempe, Camden Hayden folded into Camden Tempe).
- Unit listings from realtors and managers are `listed_unit` rows; an empty feed gives one "(no active listings)" row,
  so the building picks up rent by itself when a unit lists. A feed shared by many buildings (Kenneth James' 17 pages)
  is read once per refresh and split by street address (`sierra_idx_feed`).
- Outliers are checked, not averaged: a $5,500 condo card was a furnished seasonal rental, dropped by `max_rent`.
- Hand the agent the earlier passes' notes; the first pass's "listing sites only" often meant "never followed the
  Apply / Floor plans link" (Razz, SightMap, RealPage OLL, MRI ProspectConnect embeds).

What is left after pass 3 is held, not dropped: see "Hold, don't drop" below.

## Hold, don't drop (real buildings with nothing to show yet)

A real building with no rent and no layouts after Stage 2b stays in the data with a reason and is **not published**:
`"publish_hold": "<why>"` on its row in `resolutions.json` (any KEEP / REVIEW / ADD row). `apply_resolutions` and
`include_pinned` carry it into the roster, `build_json` writes it into `buildings.json` and counts it in
`qc_report.md`, and `tools/rmr-building-publisher` skips held buildings in `map` and `plan` (listed in review.md).
The refresh keeps scraping them, so a manager feed that lists a unit shows up in the next run. Remove the field to
publish the building.

Typical holds (30 at ASU/UCF/OSU, 2026-12-15): individually owned condos with no manager (rent only on owners'
listing-site posts), a known manager with nothing listed today, small buildings where only the owner LLC is known,
a manager whose site shows no rent and only a resident login (Coastal Ridge), a sold building whose old site is
gone. Put the fixes you would make later in the note (a rename, a missing address, a wrong city).

## Changing the roster after the build (drops, holds, renames)

Edit `resolutions.json` under the config lock, then, without re-running discovery:

```bash
cd aggregator
python3 apply_resolutions.py <slug> roster_enrich.json     # REJECT / ALIAS_TO / KEEP fields / publish_hold
python3 build_json.py <slug> roster_enrich.json            # offline: no network, no Google
```

Then diff `out/buildings.json` against a copy taken first: only the intended objectIDs should leave, and
`verifiedAt` should be set back (build_json stamps today although nothing was re-verified). Remove dropped
buildings' pins from `listing_config.json` and their rows from the day's `units_<date>.json`, or the refresh keeps
scraping them. `apply_resolutions` inserts any `ADD` row the roster does not have yet (as does `include_pinned`
during the roster stage). So a dropped building that came from an `ADD` row needs its `ADD` row changed too, or the
next run puts it back. Matching is by `original_name` = the roster's canonical name; a
building with several resolution rows uses the last one.

**Generated resolutions get overwritten.** On most campuses `resolutions.json` is written by a script, and the
campus's roster run regenerates it:
- `gen_resolutions.py`: MSU, UMN, OSU, PSU, Purdue, UIUC, FIU.
- `build_roster.py`: UW.
- `make_resolutions.py` / `holds.py`: UF.
- `run_merge.py` + `holds.py`: NYU.
- `gen_holds.py` → `holds.json`: MSU.

A hand edit to the generated file is lost on the next roster run. On those campuses, put the change in the
generator's input. Alternatively, put it in `decisions_final.json`.

**`decisions_final.json` is the one place a decision survives every rebuild.** `aggregator/apply_decisions.py` runs it
last, and running it twice is safe. Create the file if the campus has none (ASU, MSU, OSU and UCF had none on
2026-12-17).

```json
{"drop":    {"<objectID>": "why"},
 "merge":   {"<duplicate objectID>": "<kept objectID>"},
 "website": {"<objectID>": {"url": "...", "type": "first_party_site", "release": false}},
 "release": ["<objectID>"]}
```

- `drop` removes the building from `roster_final`, `roster_enrich`, `listing_config` and `out/`.
- `merge` does the same, and the duplicate's name, aliases and address become aliases of the kept building.
- `release` lifts a hold, only while the building has a rent.
- Everything removed is kept in `decisions_removed.json`.

**Rebuild order after any roster edit, once the campus is built** (offline, no Google):

```bash
cd aggregator
cp ../data/<slug>/out/buildings.json ../data/<slug>/cache/buildings.before_rebuild.json
python3 apply_resolutions.py <slug> roster_enrich.json   # also inserts new ADD rows
python3 build_json.py <slug> roster_enrich.json
python3 pin_check.py <slug> --apply                      # puts coord_overrides.json pins back into out/ (cached lookups)
python3 apply_decisions.py <slug>                        # always last
```

**`build_json.py` rewrites `out/buildings.json`, `out/amenities.json` and `out/units.json`** from `roster_enrich.json`
and `raw/<id>/`. A field that exists only in `out/` is lost:
- pins from `pin_check.py --apply`, which the step above puts back;
- `management_role` (50 condo rows on 2026-12-17; nothing writes it to the roster);
- `publish_hold_before` / `hold_cleared` notes.

Diff the new `out/buildings.json` against the backup, and copy those fields back by objectID.

**Do not run `include_pinned.py` after the build.** It rewrites `roster_enrich.json` from `roster_final.json`, cut to
its top-N. The default is 170 unless N is passed: give `"roster_top_n"` from `campuses/<slug>.json`. That rewrite
throws away every later fill (manager, website, holds). After the build, add a building with an `ADD` row in
`resolutions.json`, not with `added_buildings.json`. `added_buildings.json` is read only by `include_pinned`, which
runs during the roster stage.

**A rename changes the objectID.** `objectID = enrich_site.slugify(canonical_name)`, so a new `canonical_name` is a
new key. Re-key the building everywhere it appears, or it loses its rents and photos and goes to the site a second time:
- `publish/rmr_ids.json` (first);
- `listing_config.json`;
- the newest `units_<date>.json` (`property_objectID`);
- `photos_wide.json`;
- `raw/<oid>/`;
- `private/loaded_profiles.json`.

On a live building, prefer renaming it on the site (`update_building`, where the old name stays as an alias) and keep
the FML key.

### Where a building lives (per campus, `data/<slug>/`)

| Change | Edit | Then | Live (MCP) |
|---|---|---|---|
| Add | `ADD` row in `resolutions.json` (`added_buildings.json` only before the build: it needs `include_pinned`); pin in `coord_overrides.json`; a one-building roster through `enrich_site` / `enrich_listings` (GROKBOT §3), then the `listing_config.json` row, locked after a real `--only` scrape | Rebuild order; amenities, photos, manager, walk (Stages 3-3c) | `new_profiles.py` load, or `create_building` + `update_building`; id into `publish/rmr_ids.json` |
| Drop | `decisions_final.json` `drop` (or `REJECT_PROPERTY_ROW`); its rows out of the newest units file | `apply_decisions.py` | `hide_building` (`restore_building` undoes it) |
| Merge | `decisions_final.json` `merge` (or `ALIAS_TO`) | `apply_decisions.py` | `merge_buildings` preview → apply, one at a time; remove the duplicate from `rmr_ids.json` |
| Alias | `aliases_add` / `aliases_remove` on the `KEEP` row; Reddit nicknames in `reddit_aliases.json` | Rebuild order | `update_building` `aliases` (add only: it cannot remove one) |
| Rename | `canonical_name` on the `KEEP` row (old name becomes an alias) | Re-key, see above | `update_building` name |
| Website | `decisions_final.json` `website`. `build_json` takes the crawl's `seed` (`raw/<id>/meta.json`) before the roster's `website`, so a `website_url` on the `KEEP` row only wins once the page is crawled again | Rebuild order (`apply_decisions` sets it last) | `new_profiles.py diff` → `update` |
| Address / manager | `property_address`, `manager` on the `KEEP` row (or `roster_enrich.json` `manager`) | Rebuild order | `new_profiles.py diff` → `update` |
| Pin | `coord_overrides.json` (a `web_verified` hand entry is never overwritten) | `pin_check.py <slug> --apply` | `new_profiles.py diff` → `update` |
| Rent source | the `listing_config.json` row | `refresh_listings.py --only <oid>` | `publish_buildings.py` plan → apply |
| Amenities | pages in `raw/<oid>/`, then `enrich_amenities` | `out/amenities.json` | `new_profiles.py diff` → `update` |
| Photos | `photos_wide.json` (eye-checked) | `photo_wide_apply.py apply` (`out/photos.json` is not touched by `build_json`) | `new_profiles.py diff` → `update` |
| Hold / release | `publish_hold` on the resolution row (MSU: `holds.json` too); release with `decisions_final.json` `release` | Rebuild order | none (a held building is skipped) |

Rebuilt files, never the only place to edit:
- `roster_final.json` is rebuilt by the roster stage.
- `out/buildings.json`, `out/amenities.json` and `out/units.json` are rebuilt by `build_json`.

`roster_enrich.json` is the working roster after the build. Fills written to it are kept (Stage 3c item 5), until
the roster stage or `include_pinned` runs again.

## Stage 3. Photos (PLAYBOOK Part 2 §5)

```bash
cd aggregator && python3 building_photos.py <slug>        # -> data/<slug>/out/photos.json
```

It reads the gallery, home and amenity pages the build saved (re-reading them live when the saved images are gone),
drops logos and plan drawings by name and by `plan_images.image_gate` (a flat border means a drawing), keeps 500×300
or larger, and picks up to 5 with an exterior as the cover. **Then look at every photo** (`reference/photo_pass/sheet.py`
makes contact sheets): stock people, other properties, the campus or a logo over the building are removed by hand
from `photos.json`. A building with fewer than 3 gets a reason (PLAYBOOK Part 2 §5e).

Buildings still short after the automatic run follow the PLAYBOOK Part 2 §5b ladder: live re-read, headless render, then
**Claude in Chrome as the last fallback** for sites that block every headless route (`reference/photo_pass/
browser_collect_images.js` + `recv_window_name.py`: Chrome collects the image URLs only; the image hosts download by
script).

**Target 5+ non-layout photos per building, no cap** (PLAYBOOK Part 3 R2.1). Buildings still short go through the Google
Images wide pass (PLAYBOOK Part 2 §5f; same-building rules §5g; tools and step order in `aggregator/photo_wide/README.md`):

```bash
CAMPUSES="<slug>" python3 aggregator/photo_wide/coverage.py          # under-5 queue
# browser: aggregator/photo_wide/google_sheet_tab.js, picks by eye, export, then
python3 aggregator/photo_wide/load_dump.py <session.jsonl> <MARKER> <END> <work>/export/<round>_rows.json
CAMPUSES="<slug>" PHOTO_WIDE_DIR=<work> python3 aggregator/photo_wide/merge_picks.py --dry   # then without --dry
python3 aggregator/photo_wide_apply.py apply
```

Before the Google Images round, run the scripted crawl and one search agent on the short buildings: kit
`data/_orchestration/photo_wide/sv5/`, budget and merge checks in PLAYBOOK Part 2 §5f.

## Stage 3c. Fill the profile gaps (websites, management, amenities)

The first 12 campuses went live with 114 profiles without a website, 1,727 without a manager and 390 without amenities.
Almost every one of these was a gap in the source data, not a publisher bug. Close them before Stage 5:

```bash
cd aggregator
python3 profile_gaps.py <slug>                     # after a new_profiles build; before one, count from out/*.json
python3 management_fill.py <slug>                  # proposals + evidence -> data/_orchestration/management_finds_<date>.json
python3 management_fill.py <slug> --apply          # empty fields only; writes out/buildings.json and the roster's manager
python3 realvista_amenities.py <slug> --dry        # South Florida condos; elsewhere the campus's brokerage equivalent
```

1. **Websites:** run the cheap checks first. `profile_gaps.py` splits missing websites by `site_status`:
   - `ok` with no URL is a data fix (PLAYBOOK Part 2 §2), not a search.
     - On 2026-12-17 this was 40 buildings, all UF condos.
     - For 24 of them, the page the crawl read (`seed` in `raw/<id>/meta.json`) was a brokerage page: condosingainesville,
       savvygainesville. A brokerage page is a source, not the building's website. 16 have no page saved.
     - Set `site_status` to `no_website`, unless the seed is the building's own site, in which case it becomes
       `website_url`.
   - `not_crawled` was never searched (32 on 2026-12-17).

   Then run the PLAYBOOK Part 2 §2b ladder on every building whose rent came from a manager's portfolio feed, since
   those never had a website search. Reset `site_status` wherever an ILS URL was stripped.
2. **Management:** the script's tiers, then the condo agents (PLAYBOOK Part 2 §2f). Condos are usually run by one
   company per cluster (G&B at UT): find one complex's manager, then work through that company's community list.
3. **Amenities:** condos and no-site buildings from a brokerage's building pages (PLAYBOOK Part 2 §3a). Re-run
   `enrich_amenities` on rentals that have a website but got no amenities.
4. **Photos still under 5:** Stage 3 above.
5. **Make fills survive a rebuild:** values written only to `out/*.json` are lost when `build_json` runs again. Write
   them to `raw/<id>/amenities.json` and to the roster file's `website` / `manager` too. Roster rows are keyed by
   `enrich_site.slugify(canonical_name)`, not by objectID. Back up first (`data/<slug>/cache/<file>.before_<step>.json`).

Run it as parallel agents, split by kind of gap and campus group (about 8, plus 2 for condo managers). Chrome runs
last, as one agent. Each agent writes only its own JSON; the main session merges (PLAYBOOK Part 3 R5.2).

## Stage 4. Refresh twice

```bash
cd aggregator
FML_SOLVE_WAIT_S=25 python3 -u refresh_listings.py <slug>
python3 -u refresh_listings.py <slug> --retry-failed     # after a network blip: re-runs only the failed ones, merged in
```

The refresh scrapes up to 4 servers at once (`--workers`), one request at a time per server IP with the polite
delay, and keeps the Mac awake with `caffeinate`; a closed lid on battery still sleeps it (GROKBOT_HANDBOOK §2).
Failures: `--retry-failed`, then the cheap fixes, then Claude in Chrome as the last fallback (`chrome_rescue_patch.py`).

Run it on two different days. Compare `out/refresh_<date>.md` between them: the same buildings should succeed, and
row counts should not swing without a reason. `--only <objectID> --patch` re-runs one building and merges it into the
day's files (units and the 20-column sheet).

## Stage 3b. Walk times and Google ratings

After Stage 5a (the buildings exist on the site), with the geofence from Stage 0:

```bash
# save the MCP's search_buildings(campus=<rmr id>, limit=200) result to a file, then:
cd aggregator && python3 site_buildings.py <slug> /path/to/search_buildings.json   # -> data/<slug>/private/site_buildings.json
python3 -u places_enrich.py <slug> --buildings ../data/<slug>/private/site_buildings.json --site-tables   # ~$0.035 a building
python3 campus_places_export.py <slug> <rate-my-rent checkout>   # -> shared/campus-places/<rmr id>.json; then a rate-my-rent PR
```

Check the places_enrich output: a building "inside" the geofence that is not on campus means a wrong site pin (give it
`walk_from` in site_buildings.json and fix the pin with update_building); "no match" ratings are left blank.

Writes `data/<slug>/private/places_enrich.json` (gitignored: Google data never goes in the repo). UT pushes ratings
with `update_listing` and walk routes as rate-my-rent static tables (GROKBOT_HANDBOOK "Walk times and Google ratings").
**Profile campuses** (A&M and new ones) read both from rate-my-rent `shared/campus-places/<campus>.json`
({walkMiles, walkRoutes, ratings}; branch `elijah/walk-time-edits`, 2026-12-13): build it from
`--buildings data/<slug>/private/site_buildings.json` (the site's own buildings, from `search_buildings`, so names
and pins match what the site looks up) with `--site-tables`, then import it in `worker/campus-catalog.ts`
`PROFILE_CAMPUSES[<campus>].places`. A building whose site pin is wrong gets `walk_from` (real point) in
site_buildings.json: the table stays keyed by the site's pin.

## Stage 5. Put it on the site (MCP; every write needs Elijah's yes)

### 5a. Buildings: the first load (`tools/rmr-building-publisher/new_profiles.py`)

All 12 campuses of 2026-12-17 went live this way. Each building gets `create_building` (name, type, neighbourhood,
pin), then one `update_building` with the whole profile:
- address and website;
- amenities;
- cover and gallery;
- floor plans;
- management;
- aliases and sources.

```bash
cd tools/rmr-building-publisher
python3 new_profiles.py build <slug>              # -> data/<slug>/publish/new_profiles.json + review_new.md
# Elijah reads review_new.md, then:
python3 new_profiles.py approve <slug> --by "Elijah (chat <date>)"   # approval_new.json = sha256 of new_profiles.json
RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 new_profiles.py load <slug> [--limit 3]   # --limit = smoke test
```

- **What gets loaded.** Only buildings without `publish_hold`. Reddit is never a source.
- **Pins.**
  - Google pins are included; `--no-google-pins` leaves them out.
  - `coord_review` pins are always left out, so the building is listed without a pin.
  - `new_profiles.json` holds the pins, which is why it is git-ignored.
- **`review_new.md`.** It starts with counts (pins, addresses, websites, covers, amenities, plans, priced, aliases,
  held), then a Notes line for each building whose data the build changed or doubts:
  - "CHECK: a bigger layout advertises less than a smaller one": per-person and whole-unit rent probably mixed. Look
    at these (82 on the first 12 campuses).
  - "rent falls at every step up in beds": tagged per person.
  - "layout image(s) shown for different bed counts": images dropped.
  - "duplicate plan(s) dropped".
  - "kept the 100 priced first": over 100 plans.
  - An alias that is another building's name: left out.
- **Changes after approval.** Any rebuild after `approve` changes the sha256, so `load` refuses until it is approved
  again.
- **Loading.** The load runs one building at a time, because the site's writes share one revision.
  - It can be resumed: `publish/rmr_ids.json` (objectID → site id) and `publish/new_applied.jsonl` (done, held,
    error).
  - A name `create_building` finds on another building is held, never overwritten.
  - Rerun `load` to retry errors.

By hand, for a single building: `search_buildings` by name and aliases, then `create_building` if it is missing or
`update_building` for sourced facts. Write the id into `rmr_ids.json`.
- Strip dirty aliases before the first write: `update_building` cannot remove an alias.
- Use `merge_buildings` for duplicates: preview, then apply one at a time, because another merge invalidates the token.
- Use `hide_building` for closed or non-residential buildings.

### 5b. Floor plans and photos

```bash
cd tools/rmr-building-publisher
python3 publish_buildings.py map <slug>      # objectID -> site id by exact name/alias; fill UNCLEAR ones by hand
python3 publish_buildings.py plan <slug>     # dry run -> runs/<slug>/<date>/review.md, plan.json, approval templates
# Elijah reads review.md and approves buildings one by one:
cp runs/<slug>/<date>/approvals/<id>.TEMPLATE.json runs/<slug>/<date>/approvals/<id>.json   # fill approved_by/at
RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 publish_buildings.py apply <slug> \
  --plan runs/<slug>/<date>/plan.json --only <id> --approval runs/<slug>/<date>/approvals/<id>.json
```

Same policy as the UT updater: plans that vanish become "No longer advertised" (never deleted), images are refreshed
but never blanked, a building is held when more than 8 plans or 40% would flip, a price jump over 45% is held, rents
under $300 are dropped, and a building whose scrape failed or lost all prices is left as is. Photos only fill an empty
gallery or cover. The apply re-reads the profile and refuses if anything changed since the plan.

Matching live plans to scraped ones: plan id, then the label without tags, then the plan code (A1, B2), then
beds + sqft. Unit-level rows ("A1 — Unit 1123") are rolled up into their plan. Plans get `[Per Installment/Person]`
when the row is per bed or most live plans already carry it; review.md flags buildings where rent falls as beds rise
but nothing is tagged.

### 5c. Updating buildings already live (`new_profiles.py diff` / `update`)

After a gap fill or any rebuild, send only what changed:
- `load` and `update` keep `data/<slug>/private/loaded_profiles.json`, which is what each building last received
  (git-ignored: it holds pins).
- `diff` compares that with a fresh `build`.
- `update` sends the difference as `update_building` patches:
  - for `facts` and `floorPlans`, only the changed keys, with null for removed ones;
  - aliases are only ever added;
  - a field the rebuild no longer has is left as it is on the site;
  - each building is read again first, with a retry on a revision conflict.

```bash
python3 new_profiles.py build <slug>
python3 new_profiles.py diff <slug>               # -> publish/update_review.md: per building, the fields that change
python3 new_profiles.py approve <slug> --by "..." # after Elijah reads update_review.md
RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 new_profiles.py update <slug>   # log: publish/new_updates.jsonl
```

- **"The housing service is unavailable".** This is a passing outage on the site (5 of 898 on 2026-12-17). Run
  `update` again: buildings already sent no longer differ, so only the failed ones go.
- **`update_review.md`.** It is regenerated by every `diff` and git-ignored.
- **Plans and rents of live buildings.** The weekly route is `publish_buildings.py` (5b), with its guards.

## Stage 6. Weekly

GROKBOT_HANDBOOK §2 and §6: refresh → `--retry-failed` → archive (`tools/scrape_archive`) → publisher `plan` →
review → approved applies. No new extractors or debugging inside a refresh; a building that keeps failing goes back to
Stage 2.

**Re-capture frozen buildings.** Buildings read once in Claude in Chrome ("Blocked sites" step 6) are not refreshed. Their
`headed_rescue` pins replay the same rows. Each week, the refresh report lists those older than 14 days under "Frozen
rescues". Capture them again about monthly, and whenever a leasing season opens:
- new files in `data/_orchestration/chrome_capture_<date>/`;
- `chrome_capture_merge.py`;
- update the rescue file and its `captured_at`.

## Done checklist (report these numbers)

- [ ] Buildings: discovered / published / held (`publish_hold`, with reasons) / dropped (with reasons)
- [ ] Stage 2b passes run on every unpriced building; each pass's JSON and `.md` saved; identity near-misses
      approved by Elijah before locking
- [ ] Listing sources: live / locked / rescue (frozen) / no public pricing / failed; zero saved-page configs; no
      frozen rescue older than 14 days
- [ ] Rows: total, priced, with plan image; two refreshes agree
- [ ] Photos: buildings with 5+ checked non-layout photos (share of live), 3 to 4, fewer plus a reason, with none
- [ ] Stage 3c: `profile_gaps.py` table. Counts without a website, without a manager (condos included, with role) and
      without amenities, each with the reason the rest are legitimately empty
- [ ] Site: `review_new.md` approved and `new_profiles.py load` done (`rmr_ids.json`, `new_applied.jsonl` with 0 errors left); merged, hidden; later fills sent with `diff` → `update`
- [ ] Lessons written to `docs/lessons/<date>-<slug>-*.md` and the GROKBOT_HANDBOOK troubleshooting table
