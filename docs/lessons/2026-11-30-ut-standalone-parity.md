# UT: FML_rebuild standalone, same-day parity with FML_Data (2026-11-30)

Goal: Rebuild runs a full UT scrape and a Rate My Rent update with no FML_Data checkout, and does at least as well.

## What was copied in

FML_Data @ `a953774` (private repo) → FML_rebuild (public), recorded in `reference/legacy_ut_scraper/SYNCED_FROM.json`:

- `reference/legacy_ut_scraper/`: `CLAUDE_WEEKLY.md`, `ingest_headed_rescues.py`, `scripts/`, `test/`,
  `master/concessions_sidecar.py`, and the 90 `fingerprints/*.json`. In those, every `key=` / `token=` /
  `api_key=` value, Google `AIza…` key, `Bearer` token and email address was replaced with `REDACTED` (28 files).
  The extractors, `run.py` and `properties_config.json` were already byte copies (`sync_fml_extractors.py --check` passes).
- `data/ut_austin/publish/{properties.csv, price_name_aliases.json}`: the live UT canonical names.
- `tools/rmr-discrepancy-updater/`: v4 updater + MCP client (reads `~/.claude.json` in-process, never prints it).

New in Rebuild:

| File | Replaces / adds |
|---|---|
| `aggregator/emit_flat_units.py` | FML_Data's `austin_leases_algolia_push.py` transform (format only, no Algolia) |
| `refresh_listings.py` → `out/run_log_<date>.txt` | FML_Data's `run_log.txt` format, for the updater's `--run-log` |
| `refresh_listings.py --retry-failed`, safe `--patch` | re-run failed buildings and merge into the day's files (the old `--patch` overwrote the 20-column file with the subset) |
| `aggregator/compare_runs.py` | building-by-building comparison of two runs (rows, priced, imaged, distinct images) |
| `aggregator/building_photos.py` | automatic photo candidates (PLAYBOOK Part 2 §5) |
| `tools/rmr-building-publisher/` | the updater for every campus whose plans live on building profiles |

## Results (same day, this Mac)

| | FML_Data `run.py` | Rebuild `refresh_listings.py` |
|---|---|---|
| Buildings | 145 | 185 (145 locked to FML_Data's sources + 40 Rebuild found) |
| Rows / priced / with plan image (the 145) | 2,624 / 2,221 / 2,317 | **2,624 / 2,221 / 2,317** (145 of 145 identical) |
| Distinct plan images (the 145) | 1,329 | 1,329 |
| Extra buildings | — | 40: 436 rows, 242 priced, 319 with plan image |
| Failed | Villas on 26th (403), 1883 Montgomery (no rows) | the same two, plus North 40 (RentCafe wall) and 3 condos whose realtor pages are gone |
| Time | ~13 min | ~40 min (polite delay per host, Elle West 8 min) |
| Flat units for the updater | 2,623 | 2,623, identical ids; 1 value differs (Haus 535 lease term changed between runs) |
| Updater dry run | — | ran from Rebuild alone: 64 buildings, 518 updates, 23 adds, 28 no-longer-advertised |

Building photos: FML_Data's live UT set has 143 buildings / 414 photos, 342 of them Google Places photos.
Rebuild takes photos from the property's own site only: see the photo section below for counts.

## What went wrong on the way (and the fix)

- **The network dropped near the end of the first run**: 34 buildings failed with DNS / `ERR_INTERNET_DISCONNECTED`,
  which looked like 29 "FML_Data better" buildings. `--retry-failed` re-ran only those and merged them in. Lesson: when
  many unrelated buildings fail in the same minute, it is the network, not the sites.
- **Nine UT configs still read saved pages** (Rebuild-only buildings): Hive Red River → `text_plan_live`; Volume,
  Avana, North 40 → `rentcafe_ysi`; Barranca Square, Melroy → `westside_prose` (FML_Data's Westside parser; plain
  HTTP gets 403 from westsidegroup.com, the AppFolio feed has no rows); Wedgewood, Lenox, West Ridge condos →
  `no_public_pricing` (the realtyprosaustin condo-guide pages are 404 and the saved rows were blurbs like "Nice").
- **User-Agent**: `Chrome/130.0` (two-part version) gets 403 from some WordPress hosts, and the Ion / Lark Austin
  hosts drop any Chrome 130 UA; `Chrome/126.0.0.0` works. All Rebuild UAs are now four-part 126; `image_gate` retries
  once with curl.
- **Stale saved pages break photos**: Signature 1909 and Villas on Guadalupe changed every image since the 11-17 crawl
  (404). The photo step re-reads the live gallery when three saved links are dead.

## Building photos

`building_photos.py` (property's own pages only, filters from PLAYBOOK Part 2 §5c, up to 5, exterior cover):

| | Buildings with 3+ | 1–2 | none | Photos |
|---|---|---|---|---|
| UT (150) | 101 | 15 | 34 (17 have no site or saved pages; 17 are condo / blocked sites) | 520 |
| A&M (156) | 115 | 21 | 20 | 589 |
| FML_Data live UT (143) | — | — | 0 | 414 (342 Google Places) |

A random 16-photo UT sample checked by eye: 13 property photos, 2 lifestyle shots of people (now also filtered by
file name: Instagram/Facebook files), 1 rendering without a "Rendering:" caption. The look by eye stays mandatory.
On the site, only 4 A&M profiles still have an empty gallery; the publisher's dry run fills those and nothing else.

## Still open

- North 40: RentCafe bot wall headless; needs a Chrome rescue (one 2-bed plan).
- The 40 Rebuild-only UT buildings are not in FML_Data's roster, so `emit_flat_units.py` does not carry them. Check
  each against the live catalog (`search_listings`) and add the missing ones by hand (`docs/NEW_BUILDINGS_FOR_RMR.md`)
  plus a line in `data/ut_austin/publish/properties.csv`, then lock their configs, before their rows can publish.
- Amenity scoring (`phase7_score.py`), walk times and Google ratings still come from FML_Data's data on the live UT
  site; Rebuild does not recompute them.
