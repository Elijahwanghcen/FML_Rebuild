# New campus runbook: from nothing to a campus fully on Rate My Rent

**Audience:** whoever brings a new university onto Rate My Rent (Elijah, Claude, a Grok Bot). For keeping an
existing campus fresh, use [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md). The rules for each step live in the playbooks;
this file is the order, the commands, and the checks between stages.

FML_rebuild stands alone (2026-11-30): every extractor, fingerprint, test and updater that FML_Data had is in this
repo (`reference/legacy_ut_scraper/`, `tools/rmr-discrepancy-updater/`). Nothing here needs an FML_Data checkout.

## What "fully captured" means

A campus is done when, on the live site, every building that passed the publish gate (PLAYBOOK_2 §6) has:

| Part | Where it comes from | How it reaches the site |
|---|---|---|
| Profile: name, aliases, address, pin, website, type, amenities | discovery + `enrich_site` / `enrich_amenities` / `build_json` | `create_building` / `update_building` (MCP, by hand, §5a) |
| Floor plans: label, beds, baths, sqft, rent, availability, plan image | `enrich_listings` → locked `listing_config.json` → `refresh_listings` | `tools/rmr-building-publisher` (§5b) |
| Photos: cover + 3 to 5 property photos, or a recorded reason | `building_photos.py` + a look by eye | `tools/rmr-building-publisher` (fills an empty gallery only) |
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

## Stage 1. Discovery (PLAYBOOK_1)

1. Write `campuses/<slug>.json` (PLAYBOOK_1 §1). Include `neighbor_cities` (Bryan for College Station).
2. Collect the hand sources (PLAYBOOK_1 §2: campus directory through Chrome → `recv_local.py`; Reddit with
   `reddit_fetch.js`). Directories and listing sites are lead lists only: never a source of rent, photos, amenities
   or the website (`common.is_ils`).
3. `aggregator/run_campus.sh <slug> [topN]` runs discovery → merge → roster → resolutions → enrichment → listings →
   `build_json`. Every response is cached, so a re-run after a usage-limit stop costs nothing.
4. Check (PLAYBOOK_1 §5): identities verified, rebrands merged, offices and locators dropped, no hijacked domains,
   the reference list compared (`campus_completeness.py`). Fix by editing `data/<slug>/resolutions.json` and re-running.

Exit check: `data/<slug>/out/buildings.json` holds only `publish` buildings you would defend one by one.

## Stage 2. Listing sources (PLAYBOOK_2 §4)

`enrich_listings.py` already tried every adapter and froze the winner per building in
`data/<slug>/listing_config.json`. Now make each one production-safe:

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

Exit check: `python3 -u refresh_listings.py <slug>` ends with no `WARNING ... skipped` line, and every failed building
in `out/refresh_<date>.md` has a reason you accept (site down, no public pricing, condo with no plans).

## Stage 3. Photos (PLAYBOOK_2 §5)

```bash
cd aggregator && python3 building_photos.py <slug>        # -> data/<slug>/out/photos.json
```

It reads the gallery, home and amenity pages the build saved (re-reading them live when the saved images are gone),
drops logos and plan drawings by name and by `plan_images.image_gate` (a flat border means a drawing), keeps 500×300
or larger, and picks up to 5 with an exterior as the cover. **Then look at every photo** (`reference/photo_pass/sheet.py`
makes contact sheets): stock people, other properties, the campus or a logo over the building are removed by hand
from `photos.json`. A building with fewer than 3 gets a reason (PLAYBOOK_2 §5e).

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

### 5a. Buildings

For each `publish` building: `search_buildings` by name and aliases. If it is missing, `create_building`; if it is
there, `update_building` for sourced facts (address, website, amenities, pin with `locationAccuracy`). Strip dirty
aliases first: `update_building` cannot remove an alias. Use `merge_buildings` for duplicates (preview, then apply one
at a time: another merge invalidates the token) and `hide_building` for closed or non-residential ones.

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

## Stage 6. Weekly

GROKBOT_HANDBOOK §2 and §6: refresh → `--retry-failed` → archive (`tools/scrape_archive`) → publisher `plan` →
review → approved applies. No new extractors or debugging inside a refresh; a building that keeps failing goes back to
Stage 2.

## Done checklist (report these numbers)

- [ ] Buildings: discovered / published / held / dropped (with reasons)
- [ ] Listing sources: live / locked / rescue (frozen) / no public pricing / failed; zero saved-page configs; no
      frozen rescue older than 14 days
- [ ] Rows: total, priced, with plan image; two refreshes agree
- [ ] Photos: buildings with 3+ checked photos, with fewer plus a reason, with none
- [ ] Site: buildings mapped (`rmr_ids.json`), created, merged, hidden; review.md approved and applied building by building
- [ ] Lessons written to `docs/lessons/<date>-<slug>-*.md` and the GROKBOT_HANDBOOK troubleshooting table
