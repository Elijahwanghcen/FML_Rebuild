# Grok Bot handbook — campus listing maintenance

**Audience:** a Grok Bot that maintains an already-built campus: re-scrape listings, add a building that uses an existing extractor or fingerprint, archive the run, and propose Rate My Rent updates. Bringing a new university on, start to finish: [NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md).

**FML_rebuild stands alone (2026-11-30).** Every extractor, fingerprint, test and updater FML_Data had is in this repo; no FML_Data checkout is needed to scrape or to update the site. A same-day UT run matched FML_Data's `run.py` on all 145 shared buildings (rows, prices, plan images) and adds 40 more: [lessons/2026-11-30-ut-standalone-parity.md](lessons/2026-11-30-ut-standalone-parity.md).

**Owner:** Elijah WangChen. Speak as him on his accounts. Report times in America/Chicago.

This is the operator runbook. It does not replace the playbooks.

| Doc | Use it for |
|---|---|
| [docs/PLAYBOOK.md](PLAYBOOK.md) Part 2 | Official websites, platform fingerprints, listings adapters, Cloudflare ladder, plan images |
| [tools/scrape_archive/README.md](../tools/scrape_archive/README.md) | Snapshot, change log, master list, Drive upload plan |
| [docs/NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) | A new university from nothing to fully on Rate My Rent |
| [tools/rmr-discrepancy-updater/README.md](../tools/rmr-discrepancy-updater/README.md) | UT (Find My Lease listing catalog): dry-run and guarded apply (v4, `discrepancy_updater.py`), copied from FML_Data 2026-11-30 |
| `tools/rmr-building-publisher/publish_buildings.py` | Every other campus (A&M, Michigan, new ones): floor plans and empty-gallery photos on building profiles, same dry-run / approve / apply policy |
| `tools/plan_labels/` | Every floor plan name the scrapes have seen, and the ones a refresh sees for the first time (section 2.5) |
| `reference/legacy_ut_scraper/` | FML_Data's scraper: extractors, `run.py`, `properties_config.json`, fingerprints (widget keys redacted), CLAUDE_WEEKLY, scripts, tests |

Live listing updates go only through the Rate My Rent MCP. Algolia is no longer pushed.

---

## 1. Rules

**Needs Elijah's explicit yes** (a previous yes on a different building or date does not count):

- Any write to live Rate My Rent (`update_listing`, `add_listing_record`, or `discrepancy_updater.py --apply`).
- Hiding, deleting, or merging listings.

A dry-run and a review markdown are always fine. Send the review and stop.

**Already standing (code and config only):** merge scraper, Rebuild, and updater *code and config* straight into `main` on FML_Rebuild and FML_Data, with no PR review. This is not approval to change live Rate My Rent data.

**Commit publisher work as one piece.** A publisher code change and the `publish/` files it wrote (`rmr_ids.json`,
`new_applied.jsonl`, `new_updates.jsonl`, `approval_new.json`, `review_new.md`) go in the same commit, made by the
session that ran them. A session committing other work leaves another session's uncommitted publisher files alone and
says so. If a big data push fails with "the remote end hung up", retry with
`git -c http.postBuffer=524288000 push`.

**Never:**

- Bypass a CAPTCHA or Cloudflare challenge (no solver, no cookie theft, no evasion). Log it, leave that property, and ask Elijah to clear it in a real browser if a rescue is needed.
- Drive box Chrome from Shell. Use headed-browser / desktop tools.
- Print or commit secrets, approval files, cookie jars, or `~/.claude.json`.
- Invent a price. Use `price_status = not_publicly_listed` or a placeholder row.
- Ingest a Rate My Rent export as if it were a scrape.

**Secrets — name the file, never the value:**

| Secret | Where it lives |
|---|---|
| Rate My Rent MCP Bearer token | `~/.claude.json` under `mcpServers.rmr`. Operator header: `X-RMR-Operator: elijah`. `tools/rmr-discrepancy-updater/mcp_client.py` reads it in-process and must never print it. |
| Google Drive upload creds (optional CLI uploader) | Environment at upload time only: `FML_DRIVE_ACCESS_TOKEN`, or `FML_DRIVE_REFRESH_TOKEN` + `FML_DRIVE_CLIENT_ID` + `FML_DRIVE_CLIENT_SECRET`, or `FML_DRIVE_SERVICE_ACCOUNT_FILE` / `GOOGLE_APPLICATION_CREDENTIALS`. Usual path is the Google Drive MCP, which does not need these. |
| Browser profile / clearance cookies | `~/.fml_dom_profile`, `~/.fml_dom_profile_manual`, and any cookie-handoff JSON. Never commit them. |

**Machines:**

- Elijah's MacBook Air (`machineId` `5f889b5f-1d67-456e-a0e4-0581d3062cf8`): `~/fml-migration/FML_Rebuild` and the FML_Data clone beside it. `gh` is logged in. Every command on this machine needs his approval — batch them. Stage transfer files under `~/fml-migration/`, never `/tmp` (`CopyToBox` rejects `/tmp`).
- The shared box has no `gh` login. Do not assume a box clone is current. For Playwright DOM scrapes: `/workspace/pwdeps/node_modules/playwright` symlinked at `npm root -g` (`/home/box/.local/lib/node_modules/playwright`), Chromium in `~/.cache/ms-playwright/`, `DISPLAY=:4` when headed, `FML_SOLVE_WAIT_S=25` on batch runs, `NODE_PATH=/workspace/pwdeps/node_modules` if a Node extractor cannot resolve Playwright.

**Slugs:** scripts and `campuses/*.json` use `ut_austin` and `texas_am`. The scrape archive `--campus` flag uses `ut-austin` and `texas-am` (aliases such as `ut_austin` / `tamu` are accepted).

---

## 2. Run a campus scrape

A refresh is deterministic: read `data/<campus>/listing_config.json`, do not write new extractors mid-run, and do not re-detect backends. Failures get a rescue or a later enrichment pass.

`refresh_listings.py` writes `data/<campus>/out/`. Use a scratch checkout if you need a clean clone left untouched. Always `python3 -u` so logs stream line by line. Run aggregator scripts from `aggregator/` (they import sibling modules).

### 2.1 Before you start

1. Check weekly usage. If it is nearly gone, do not start a full scrape.
2. `git pull` on FML_Rebuild `main`. FML_Data is not needed.
3. Only if someone changed FML_Data's extractors since `reference/legacy_ut_scraper/SYNCED_FROM.json`: `python3 scripts/sync_fml_extractors.py --check "$FML_DATA_ROOT"`, then sync. Rebuild-owned DOM code goes in `aggregator/dom_*.js`, never into the synced `dom_extract.js`.
4. Confirm Playwright is resolvable before any DOM backend run. A missing install looks like every DOM building failing at once.

### 2.2 Scrape

```bash
cd aggregator
export FML_SOLVE_WAIT_S=25
python3 -u refresh_listings.py ut_austin
# or: python3 -u refresh_listings.py texas_am
# one building, merge into the day's files (units, 20-column sheet, run log):
python3 -u refresh_listings.py ut_austin --only <objectID_or_source_id> --patch
# after a network blip or a DNS outage: re-run only the buildings that failed, merged in
python3 -u refresh_listings.py ut_austin --retry-failed
```

A full UT refresh is about 7 minutes on the Mac (185 buildings, 2026-12-11): sources are fetched 4 servers at once
(`--workers`, default 4; `--workers 1` is the old one-at-a-time run), one request at a time per server IP with the
4-second pause, and Elle West reads its 156 plan pages 3 at a time (`jonah_paced`). Keep the lid open: on battery a
closed lid sleeps the Mac and the run stalls (12-06: 25 minutes of work took 85). The refresh holds a `caffeinate`
assertion and prints a warning when on battery. If many buildings fail at once
with `nodename nor servname`, `ERR_INTERNET_DISCONNECTED` or `Remote end closed connection`, the network dropped: run
`--retry-failed`, do not debug the sites. A patch or retry rewrites `refresh_<date>.md` for the re-run buildings only;
`units_<date>.json`, the 20-column files and `run_log_<date>.txt` keep everything.

Shared `source_id`s are fetched once. Same-host requests wait 4 seconds. A failure becomes an explicit `(extraction failed)` stub, never a silent omission.

**Outputs** (only locked properties get the 20-column emit):

- `data/<campus>/out/units_YYYY-MM-DD.json`
- `data/<campus>/out/refresh_YYYY-MM-DD.md` — failures and big moves (>15% median rent, or a large row-count swing)
- For `"locked": true` properties: `advertised_prices_YYYY-MM-DD.json`, `csv outputs/advertised_prices_YYYY-MM-DD.csv`, and `advertised_prices_YYYY-MM-DD.unit_ids.json`
- `run_log_YYYY-MM-DD.txt` — FML_Data `run_log.txt` format (`scraping X [`, `FAILED: X:`, `wrote N rows for X`); pass it to the UT updater as `--run-log`

**`WARNING N buildings skipped`** means one or more configs hit `saved_html_banned` (`backend` is `text_plan_list`, or `params.html_files` is set). Outputs are written and the exit code is 0 (`--strict` makes it 2). Fix the banned configs (see the troubleshooting table). Since 2026-11-30 neither UT nor A&M has any. A campus with zero locked properties will not emit the 20-column files.

Read `refresh_YYYY-MM-DD.md`. Verify big swings by hand. Do not "fix" a real price move in the refresh itself.

### 2.3 Failures (cheap first)

Never solve a challenge. Order:

1. **Off-portal CMS or the real portal path.** Many Entrata buildings need `/<city>/<slug>/student/` (or `conventional/`), or `entrata.<site>`, not the marketing Floor Plans page. Quarters houses: `quartersoncampus.com/austin/{grayson,nueces,sterling}/student/`. GrandMarc: `entrata.grandmarcaustin.com`. Inspire: `entrata.inspire22nd.com`. Prefer a JSON/CMS feed when it exists.
2. **Headed browser** with a persistent profile (`~/.fml_dom_profile`). Only when `DOM_PROFILE`, `DOM_HEADED=1`, or `DOM_CHALLENGE_WAIT_S` is set does the extractor wait for a *non-interactive* "just a moment" page. Interactive checks still stop the property. For a visible, one-building hand-solve:
   ```bash
   cd aggregator
   python3 solve_blocked.py <campus> --only <objectID> --wait 300
   ```
   That writes `data/<campus>/rescues/<objectID>.json`. Point `params.file` at the **repo-relative** path `data/<campus>/rescues/<objectID>.json`, never `/Users/...`.
3. **Cookie handoff.** Ask Elijah to clear the challenge in his own Chrome, then reuse that clearance. Do not print cookies.
4. **Batch re-test** (2026-12-17): `aggregator/block_check.py` runs steps 0-2 over every host on `data/_orchestration/blocked_sites.json` (UA, curl, shared scrape Chrome; `--pms` for the platform readers). A site still at `needs_person` usually opens with no check in a person's own Chrome: capture it once with Claude in Chrome (`chrome_capture_merge.py`, `chrome_photos.py`), and give it a locked `headed_rescue` pin to a `rescues/<objectID>.json` file, or the next full refresh drops its rows. Only a real interactive check goes to Elijah (NEW_CAMPUS_RUNBOOK "Blocked sites" steps 5-6). After a site reopens, lift its bot-check `publish_hold` in `roster_enrich.json` / `holds.json`, not only in `out/`.
5. **Chronic failure.** Leave last-good rows in the archive master, keep a stub in this run, and report it. Do not wipe the building.

After a parser or URL fix, re-run only those sources with `--only` / `--patch`. Do not ingest the unfixed empty rows as a real scrape of those buildings.

### 2.4 Then archive, then a Rate My Rent review

Follow [section 5](#5-save-the-scrape-archive-and-drive) and [section 6](#6-rate-my-rent-mcp-only). Nothing goes live until he approves a named building.

### 2.5 Plan names (label QC)

The site shows plan names cleaned for students ("25th W: 2 Bed - 2 Bath C Premium w/Loft Private Bedroom
[Per Installment/Person]" reads "2 bed / 2 bath C, loft, private bedroom"; the feed's name stays in the page's
`data-raw-name`). Rate My Rent does that at render time (`shared/plan-names.ts`), so **never rename a plan to clean it**:
the stored name is what the updaters match and what per-person and shared-room pricing read. Nothing here is a
live write.

After each refresh, list the names this campus has never had and check how they read:

```bash
python3 -m tools.plan_labels new <campus> --json data/plan_labels/new_<campus>.json   # paste its output into the run report
cd ../rate-my-rent && node scripts/plan-names-report.mjs ../FML_rebuild/data/plan_labels/new_<campus>.json
```

The report's checks must pass (exit 0). Put any name that reads badly in the run report for Elijah; the fix is a
rule in rate-my-rent `shared/plan-names.ts` plus a test, never a data edit. Then accept the new names:
`python3 -m tools.plan_labels export` (rewrites `data/plan_labels/labels.json` for every campus) and commit it.

---

## 3. Add a building to an existing campus

This is for one (or a few) buildings on a campus that already has extractors and fingerprints. It is not new-campus discovery.

1. **Confirm it is actually new.** Search `data/<campus>/listing_config.json` and `roster_final.csv` by name, address, and website. Do not alias two distinct pins just because they share a leasing office (UT example: the four Quarters houses). 1883 at Cameron House and 1883 at Montgomery House were that example until 2026-12-18, when the operator merged them: the Montgomery URL 404s and the community is `1883 at Cameron & Montgomery House`. The live listing id stays `1883-at-cameron-house`.
2. **Official website only.** The building's own site or its local PM / realtor page. Never Apartments.com, Zillow, RentCollegePads, or a campus directory. If the site is unknown:
   ```bash
   cd aggregator
   python3 resolve_website.py "<Name>" "<City>" "<ST>" "<street address>"
   ```
3. **Reuse an existing backend.** If a sibling building already scrapes the same platform, copy that `listing_config.json` row and change `objectID`, `property_name`, `address`, `url`, and params. Share `source_id` only when it is truly the same feed. Known patterns: `acc_lightning`, `entrata_pp` / `wp_entrata_json`, `rentcafe_ysi` (Playwright DOM — not `rentcafe_inline` over plain HTTP), `yugo` with `params.gtm_name`, `villas_wp` (LeaseLeads), `jonah_detail_json`, `g5_sniff`, `realpage_sniff`, `jsonld_offers`, `university_rates`, `gogetter_wc_floorplans`.
4. **If the platform is not obvious,** detect it without rewriting the campus config. Write a **one-building** roster JSON (keys at least `canonical_name`, `aliases`, `building_type`, `address`, `website`; add `floorplans_url` and `"website_locked": true` when the URL is confirmed) and crawl only that file:
   ```bash
   cd aggregator
   python3 enrich_site.py <campus> /path/to/one_building.json
   python3 enrich_listings.py <campus> /path/to/one_building.json
   ```
   **Do not run `enrich_listings.py` against the live `listing_config.json` on a partial roster.** `merge_detected` keeps locked rows but **drops every unlocked row the run did not see**. That will wipe unlocked buildings (and the entire A&M config today, which has zero locked pins). Run detection in a scratch checkout, or append the new property dict to `listing_config.json` by hand. Never freeze `text_plan_list`, `llm_page_read`, or `params.html_files`.
5. **Lock only after a live scrape works.** `"locked": true` is what includes the building in the 20-column emit. Set it after `--only` returns real rows (or a deliberate `not_publicly_listed` placeholder). Merge the config change to `main`.
6. Refresh with `--only` / `--patch`, ingest the run **without** `--full`, and include the new building in the Rate My Rent review. Do not add it live until he says yes.

Listings come from first-party pages. LLM reads are last resort, one building at a time, only with `enrich_listings.py --llm`.

---

## 4. Checklist

A scrape or a building add is not done until the items that apply are true:

- [ ] `main` was pulled; extractors `--check` clean if both repos were used.
- [ ] The run finished, or a partial run is clearly labeled (never ingested with `--full`).
- [ ] `refresh_YYYY-MM-DD.md` was read; failures and big swings are in the report, with the rescue used or still needed.
- [ ] The scrape was ingested into the archive; untouched properties were carried forward; Drive was updated.
- [ ] New plan names were listed (`tools.plan_labels new`), read through the rate-my-rent report, and `labels.json` re-exported.
- [ ] Review markdown was sent; **nothing was written to live Rate My Rent** unless he already approved a named building.
- [ ] New or changed listing-config / extractor code was merged to `main`.

---

## 5. Save the scrape (archive and Drive)

From the FML_Rebuild repo root. Details: [tools/scrape_archive/README.md](../tools/scrape_archive/README.md). Output is gitignored under `tools/scrape_archive/output/`.

```bash
python3 -m tools.scrape_archive ingest --campus ut-austin \
  --input "data/ut_austin/out/csv outputs/advertised_prices_YYYY-MM-DD.csv"
# also accepts the nested advertised_prices_YYYY-MM-DD.json or units_YYYY-MM-DD.json
python3 -m tools.scrape_archive upload-plan
python3 -m tools.scrape_archive upload --dry-run
```

The stable listing key is `{property}__{label}` (`property` is the Rebuild `property_objectID`, or the legacy property name slugified the same way).

Rules:

- A property is updated only when the file has **real rows** for it. `(extraction failed)` stubs do not wipe that property.
- Listings of every other property stay in the master with the same `last_seen` (carry-forward).
- Pass `--full` only when the file is a complete roster snapshot and a property that is simply absent should be marked no longer advertised. Do not use `--full` on a `--only` / `--patch` run or a scrape that died mid-way.
- The same file (sha256) is skipped if it is already in a snapshot.
- Never ingest a Rate My Rent export as a scrape.

Optional backfill of older dated files (not part of a normal refresh):

```bash
python3 -m tools.scrape_archive rebuild-history --campus ut-austin --fml-data /path/to/FML_Data
```

**Drive:** [FML Scrape Archive](https://drive.google.com/drive/folders/1WYFc1tCirxxC0MiwhkIxk5c6fNLmlIu8). After `upload-plan`, upload the files listed in `tools/scrape_archive/output/upload_plan.json` into that folder with the Google Drive MCP, keeping the plan's `drive_path` layout and leaving CSVs as plain CSVs. Do not commit `tools/scrape_archive/output/`. If `FML_DRIVE_*` credentials are present, `python3 -m tools.scrape_archive upload` can do the same job; without them, that command exits and leaves the plan for the MCP upload.

---

## 6. Rate My Rent (MCP only)

Two write paths, one policy:

| Campus | Where its plans live | Tool (in this repo) | MCP tools |
|---|---|---|---|
| UT Austin | Find My Lease listing catalog | `tools/rmr-discrepancy-updater/discrepancy_updater.py` (v4) | `search_listings`, `get_listing` / `update_listing`, `add_listing_record` |
| Every other campus | building profile `floorPlans` | `tools/rmr-building-publisher/publish_buildings.py` | `search_buildings`, `get_building` / `update_building` |
| A new profile campus (first load, later profile fills) | the whole building profile | `tools/rmr-building-publisher/new_profiles.py` `build` / `approve` / `load`, then `diff` / `update` (NEW_CAMPUS_RUNBOOK Stage 5a, 5c) | `create_building`, `get_building` / `update_building` |

**Policy:**

- Plans no longer advertised stay on Rate My Rent with availability **"No longer advertised"** — never deleted. If a plan comes back, bring it back.
- Fall 2027 (next-year leasing) counts as **Available**.
- Availability wording-only rewrites belong in the proposed changes. Normalize to Available / Limited / Sold Out / Waitlist / No longer advertised; unclear site text keeps the live value.
- Layout images that differ from the scrape are refreshed; prices and images are never blanked. `--no-refresh-images` only fills blanks.
- Placeholder scrape rows are never turned into adds or hides. A scrape with rows but no prices while live has 3+ priced plans is degraded — leave the live building as-is.
- Failed or empty buildings are left untouched.
- Approved changes are applied **one building at a time**. He reviews each building.

**Guards (do not weaken):**

- Hold a building if more than 8 plans or more than 40% would flip to "No longer advertised".
- Hold price jumps over **45%** and rents under **$300**.
- Re-read each building before writing; skip the call if live values drifted from the plan.
- No retries. Stop at the first write error. Pause 3 seconds between writes. Cap at 400 writes.
- `--apply` requires `--plan`, `--only <one building id>`, an approval file (`approved_by`, `approved_at`, matching `batch_sha256`), and the exact env value `RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN`.
- Held batches refuse `--apply` unless the approval file has `override_held: true`.
- MCP writes are refused unless the guarded apply path sets `allow_write=True`.

**UT dry run.** Convert the day's 20-column emit into the updater's flat per-unit file (port of FML_Data's
`austin_leases_algolia_push.py` transform; same ids, same drops; checked identical on 2,623 units 2026-11-30), then plan:

```bash
cd aggregator && python3 emit_flat_units.py ut_austin          # -> data/ut_austin/out/flat_units_YYYY-MM-DD.json
python3 emit_unlocked_flat_units.py ut_austin                   # -> flat_units_new_YYYY-MM-DD.json (the 30 added 12-03 / 12-06)
python3 -c "import json,sys; a=sum((json.load(open(f)) for f in sys.argv[2:]),[]); json.dump(a,open(sys.argv[1],'w'))" \
  ../data/ut_austin/out/flat_units_all_YYYY-MM-DD.json ../data/ut_austin/out/flat_units_YYYY-MM-DD.json ../data/ut_austin/out/flat_units_new_YYYY-MM-DD.json
cd ../tools/rmr-discrepancy-updater                             # then --scrape the flat_units_all file below
python3 discrepancy_updater.py --refresh-live \
  --scrape ../../data/ut_austin/out/flat_units_YYYY-MM-DD.json --scrape-date YYYY-MM-DD \
  --run-log ../../data/ut_austin/out/run_log_YYYY-MM-DD.txt
```

The 30 buildings Rebuild found and added to the UT catalog on 2026-12-03 (26) and 2026-12-06 (4 far out) have Rebuild-only sources (unlocked
configs with `rmr_listing_id`), so `emit_flat_units.py` (locked buildings only) does not carry them:
`emit_unlocked_flat_units.py` does, from the units file. Configs with `duplicate_of` are the same building as a locked
one and are never published on their own.

Names resolve through `data/ut_austin/publish/properties.csv` and `price_name_aliases.json` (copied from FML_Data):
a name that does not resolve stops the conversion, so add the building or an alias there first. UT has no
`rmr_ids.json`. The live listing id is the slug of the canonical name unless `catalog_object_ids.json` pins that
name to an existing id (a rename must not show up as a new building). Send Elijah
`runs/<date>/review.md`. Stop. Do not apply.

**Apply one building** (only after he approved that building):

```bash
# copy approvals/<building>.TEMPLATE.json -> approvals/<building>.json
# and fill approved_by / approved_at
RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 discrepancy_updater.py --apply \
  --plan runs/<date>/plan.json --only <building> \
  --approval runs/<date>/approvals/<building>.json --out runs/<date>
```

**Every other campus** (A&M, Michigan, new ones). `map` once per campus (fills `data/<campus>/publish/rmr_ids.json`;
UNCLEAR names are filled by hand, `null` skips), then each week:

```bash
cd tools/rmr-building-publisher
python3 publish_buildings.py plan texas_am       # dry run: runs/texas_am/<date>/review.md, plan.json, approvals/*.TEMPLATE.json
# only after Elijah approved that building:
RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 publish_buildings.py apply texas_am \
  --plan runs/texas_am/<date>/plan.json --only <objectID> --approval runs/texas_am/<date>/approvals/<objectID>.json
```

Same guards as the UT updater (8 / 40% flip hold, 45% price hold, $300 floor, failed or price-less scrapes left as is,
re-read before write, one building per call, no retries). Photos from `data/<campus>/out/photos.json` only fill an
empty gallery or cover, and each one must be looked at before approval (PLAYBOOK Part 2 §5d). First A&M dry run
(2026-11-30, from the 11-25 units): 110 mapped, 78 buildings with changes (4 of them empty galleries), 25 held for a person (duplicate plans on
the site, renamed plans, unit-level AppFolio rows, failed scrapes).

---

### Walk times and Google ratings (replaces FML_Data `rentright_buildings/places/`)

`aggregator/places_enrich.py` with Rebuild's own key (`GOOGLE_PLACES_API_KEY` in `.env`; the Routes API must be on
for that key). Run it after the updater's `--refresh-live`, which saves every live building to
`tools/rmr-discrepancy-updater/live/`:

```bash
cd aggregator
python3 -u places_enrich.py ut_austin --buildings ../tools/rmr-discrepancy-updater/live --fresh-ratings   # ~$4 for 175
python3 -u places_enrich.py ut_austin --buildings ../tools/rmr-discrepancy-updater/live --site-tables --only <ids>
```

- **Rating:** Place Details by the record's `place_id`, else a text search accepted only within 150 m of the pin and
  with the name (similarity 55+) or street number agreeing. Push with `update_listing` (`google_rating`,
  `google_rating_count`); never blank a rating Google no longer returns.
- **Walk:** the site does not read `walk_minutes_to_ut` from the catalog (and the MCP refuses it). Building pages and
  listing cards use the product's static tables `Wg` (miles by pin) and `Wgm` (route by name) in rate-my-rent
  `products/ut-leases.tsx`, measured to Guadalupe St (`site_walk_segment` in `campuses/ut_austin.json`).
  `--site-tables` writes `data/ut_austin/private/site_walk_tables.json` in that shape; merge only missing keys into
  the product, rerun `scripts/reference/lease-static.mjs`, and ship it as a rate-my-rent PR.
- Outputs live in `data/<campus>/private/` (gitignored: Google content and place ids never go in this public repo).
  Every billed call is logged in `data/<campus>/places_call_log.csv`.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| `WARNING N buildings skipped` at the end of `refresh_listings.py` | `saved_html_banned`: `text_plan_list` or `params.html_files`. Outputs are written and the exit code is 0 (pass `--strict` to exit `2`). Move those configs to a live HTTP/DOM adapter or a checked-in rescue. |
| Rescue / `headed_rescue` fails with `[Errno 2]` on `/Users/...` | Store `params.file` as `data/<campus>/rescues/<slug>.json` (repo-relative; `listing_adapters._abs_params` resolves it). The build now writes relative paths. Never commit absolute paths. |
| No `advertised_prices_*.csv` / `.json` | `write_legacy()` runs only for `"locked": true`. Lock verified configs (A&M: 69 locked 2026-11-25, `locked_from: texas_am_live_verified_2026-11-25`). |
| Stdout pauses 5–8+ minutes on `jonah_detail_json` (e.g. Elle West Ave) | The extractor sleeps 2s after every floorplan slug (156 plans ≈ 8 min, no per-slug log). Do not kill it. On the box, `/proc/<pid>/io` `rchar` should keep climbing. A full UT refresh is about 20–25 minutes. |
| Batch DOM run stalls ~5 minutes per blocked site | `FML_SOLVE_WAIT_S` defaults to 300. Export `FML_SOLVE_WAIT_S=25`. Never bypass the challenge. |
| DOM extractors fail or silently fall back on the box | Symlink `/workspace/pwdeps` Playwright to `npm root -g`; Chromium in `~/.cache/ms-playwright/`; `DISPLAY=:4` for headed; set `NODE_PATH` if Node cannot resolve Playwright. |
| Entrata / RentCafe `blocked_bot_wall` or Cloudflare | Off-portal CMS or portal path → headed profile → Elijah clears the check → repo-relative rescue. RentCafe that 403s to plain HTTP needs `rentcafe_ysi` (Playwright), not `rentcafe_inline` over urllib. |
| Interactive CAPTCHA mid-run | Log it, stop touching that property, ask Elijah if a rescue is needed. |
| Villas on Guadalupe, 21 Pearl, Axis West Campus, Signature 1909 are thin or empty | Use the synced `villas_wp` LeaseLeads parser (`[data-ll-floor-plan-card]` / `data-ll-floor-plan-lease-terms`). Re-run those four with `--only` / `--patch`. |
| Yugo (Rio, Corner, Nueces, Waterloo) missing plans or plan images | Pin backend `yugo` and `params.gtm_name`. Plans and images often live on per-room-type pages, not one list page. |
| Entrata "fit-in" layout image URLs look odd | They can be valid. Do not discard them just because the URL shape looks unusual. |
| Quarters / GrandMarc / Inspire suddenly empty | Stale marketing URL. Pin the student / `entrata.*` portal and re-scrape with `--only` / `--patch`. |
| Icon-style duplicate labels ("A1 1 Bed, Call for Pricing" plus a clean "A1") | `params.clean_labels` / `clean_dedupe_rows`. Keep the merged clean label. A later `no_rows` can be a temporary empty, not a standing skip. |
| Joining emit files to `listing_config.json` by `objectID` drops ~17 UT properties | Legacy emit keeps FML_Data slugs; Rebuild config uses roster slugs. Join on `property_name` or `source_id`. |
| `g5_sniff` looks like a mismatch against an identical baseline | Compare as a multiset, or sort by label, rent, and availability. Do not require the same array order. |
| `ModuleNotFoundError: rapidfuzz` | A refresh does not need it. Install `rapidfuzz` only before name-matching / discovery scripts. |
| Box cannot `git push` / `gh` not logged in | Commit from the Mac clone (`git pull --rebase`, commit, `git push origin main`) or hand files to a cloud agent. Stage transfers under `~/fml-migration/`, not `/tmp`. Include `HEAD` when making a git bundle. |
| Villas on 26th HTTP 403; Texan 26 placeholder; A&M Sierra Condos / Canyon Village HTTP 500 | Known live failures. Leave last-good archive rows; do not invent rents; do not "fix" them inside a refresh. 1883 at Montgomery House is not a separate pin as of 2026-12-18 (page 404, merged into Cameron; live id stays `1883-at-cameron-house`). |
| Many buildings fail at once with `nodename nor servname`, `ERR_INTERNET_DISCONNECTED` or `Remote end closed connection` | The network dropped mid-run (2026-11-30: 34 UT buildings). `refresh_listings.py <campus> --retry-failed`. Do not touch the configs. |
| A host drops Python but curl gets a 200 | User-Agent. Use a full 4-part Chrome version (`Chrome/126.0.0.0`): `Chrome/130.0` is refused by some WordPress hosts (403) and Chrome 130 is dropped by the Ion / Lark Austin hosts. `plan_images.image_gate` also retries once with curl. |
| `emit_flat_units.py` stops with unresolved names | Add the building to `data/<campus>/publish/properties.csv` or an alias to `price_name_aliases.json`. Never publish an unresolved name. |
| Several sites on one server fail together with `ERR_HTTP2_PROTOCOL_ERROR` / reset, but load in Chrome | **Check the user-agent first.** 2026-12-13: SiteGround (35.209.150.94, 8 A&M + 4 UT sites) reset every request whose UA said Chrome/126 and served Chrome/143+; it was never an IP ban. `curl -s -o /dev/null -w '%{http_code}' -A '<UA>' <url>` with the old and a current UA tells which. Keep `common.UA` a current Chrome (read `navigator.userAgent` in Chrome); every Rebuild fetch, Playwright context (`ua_preload.js` for the byte-copied dom_extract.js) and curl reads it, or set `FML_UA`. The refresh still queues by server IP. |
| Many buildings show "0 changes" week after week | Frozen rescues (`headed_rescue`) replay the same rows. The refresh report lists those older than 14 days; try the live adapter again (A&M 12-13: 11 Entrata portals and a RentCafe site worked headless again) before re-capturing in Chrome. |
| A building on the site has plans but never changes | It has no `listing_config.json` entry (A&M 12-13: Grove at Southwood, Northgate Proper). Compare the site's buildings with plans against the config and add one. |
| A site works in Chrome but the extractor gets 0 rows | Usually a redesign (12-11: Yugo -> `yugo_rsc`, reads the embedded JSON over plain HTTP). Fix the adapter; use Chrome only to look. |
| A plan name reads badly on the site ("2 River, terrace, ct #103") | Display only. Add a rule and a test case to rate-my-rent `shared/plan-names.ts`, run `scripts/plan-names-report.mjs` over all of `data/plan_labels/labels.json` (must exit 0). Never rename the stored plan. |
| Last fallback for any failure | After `--retry-failed` and the cheap fixes: capture in Claude in Chrome, run it through the extractor's own parser (`chrome_rescue_patch.py ... --raw-backend <backend>` uses dom_extract.js `normalize`), patch one day. The config stays on the live adapter. |
| `publish_buildings.py` holds a building for flips | Usually duplicate plans already on the site (the same plans pushed twice), renamed plans, or unit-level rows. Read the notes in review.md; fix the site by hand or approve with care. |
| A held building still has flips after the 12-03 matcher | The matcher already folds rate tiers ("A1 (Private)", "(Signature)"), drops exact duplicate plans, pairs the one renamed plan per bed count, and skips flips for vacancy lists. What is left is a real rename: add `"scraped label": "live plan id"` to `data/<campus>/publish/plan_matches.json` (Woodlands "r2flat", Campus Village "1x1 Lg") and plan again. |
| A site passes Cloudflare in one run and not the next | Try `FML_ALLOW_HEADED=0` (Global College Station passed headless when the headed retry was blocked). If every route is blocked, capture it in Chrome as `data/<campus>/rescues/<objectID>.json` (backend `headed_rescue`) and say it is frozen. |
| Plan step hangs on one building | A site call can stall; `plan --only id1,id2` re-plans just those buildings. |
| Live images or prices would go blank, or a >45% jump / sub-$300 rent appears | Never blank a price or an image. The updater holds those rents. Re-read the building before any write. |
| Apply would write two buildings, or retry a failed write | One building at a time. Approval file + `RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN`. No retries. Held buildings need `override_held: true`. |
| `refresh_listings.py --only` stops with `KeyError: 'source_id'` or `'property_name'` | A hand-written pin is missing fields. Add `objectID`, `property_name`, `address`, `building_type`, `extractor_type` and `source_id` (`"src_" + sha1(json.dumps([backend, url, params], sort_keys=True))[:8]`, as `enrich_listings.py`). `listing_config.json` `properties` is a list (NEW_CAMPUS_RUNBOOK Stage 2 step 4). |
| Reddit page loads as `chrome-error://chromewebdata/` with "HTTP ERROR 429" | Rate-limited. `reddit_fetch.js` detects it and backs off; it waits for Reddit's own reset time (10-minute windows, 100 points per account) and resumes; every tab shares one gate (PLAYBOOK Part 1 Source 5). |
| A page renders only "Loading..." (RealPage OLL, Razz, other slow apps) | Not necessarily blocked: `render.js` waits 3.5 s. Wait for the content in the shared scrape Chrome (`dom_realpage_oll.js` waits up to 90 s; `waitUntil: networkidle` for Razz). That Chrome passes DataDome interstitials on its own; never solve a CAPTCHA. |
| A plan image is a room photo | The saved-page image step grabbed a photo next to a price card. Set `params.no_page_images` on that pin and look at every image again (Tempe Palms, 2026-12-14). |
| A dropped building is still scraped and still in the day's units | Its pin is still in `listing_config.json`. Remove the pin and its rows; see NEW_CAMPUS_RUNBOOK "Changing the roster after the build". |
| A building should stay in the data but not go on the site | `"publish_hold": "<why>"` on its `resolutions.json` row, then `apply_resolutions.py <c> roster_enrich.json` + `build_json.py <c> roster_enrich.json`. The publisher skips it. |
| Refresh report "Range fallback: stated rent read from the live page" | An unlocked pin had no priced row, so the stated range / "from" price on its own pages was added (`advertised_range` / `advertised_from`). Fine for a week; a real adapter is better. Locked pins never get this unless `params.range_fallback: true` (PLAYBOOK Part 2 §4r). |
| Refresh report "No public pricing: evidence", "Recheck", "Unverified" | Each `no_public_pricing` pin with its quote and age; older than 30 days = recheck; no quote or a portal link = unverified. `python3 aggregator/no_pricing_evidence.py <campus> --live` shows why; `--write` stores evidence only on valid pins. Never relabel a pin inside a refresh. |
| Refresh report "The live page states a rent" | A `no_public_pricing` pin's own page prints a rent. The label is wrong: rebuild that pin (range or a real adapter) in the build phase. |
| Refresh report "Layout QC" | The saved page shows plan images or named plans but the rows have no plan names (or there are no rows). Report only: give the pin named rows, `plan_gallery` or `params.unpriced_label`. |
| Refresh report "Locator sources" | A pin reads a local apartment locator. Allowed only when the building has no site, manager page or portal; if the line says the building has its own site, replace the pin in the build phase. |

---

## 8. What to tell Elijah after a run

- Counts: properties, rows, failures, no-public-pricing, exit code (and whether outputs were written if it was 2).
- Buildings that need a human Cloudflare / CAPTCHA clear.
- Path to the review markdown and the archive / Drive update.
- Any building you want him to approve for a Rate My Rent write — named, one at a time. Nothing was pushed unless he already approved that building.
