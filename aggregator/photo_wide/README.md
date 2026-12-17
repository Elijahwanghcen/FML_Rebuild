# Wide photo pass (PLAYBOOK.md Part 2 §5f, identification rules §5g)

For buildings still under 5 non-layout photos after the own-site pass (`../building_photos.py`, `reference/photo_pass/`).
Run from `~/FML_rebuild`. Set `CAMPUSES="slug1 slug2"` and `PHOTO_WIDE_DIR=<work dir>` (default `data/_orchestration/photo_wide`).

| Step | File | What it does |
|---|---|---|
| 1 | `coverage.py` | Counts buildings with 5+ non-layout photos; writes `<work dir>/under5_now.json` (the queue source) |
| 2 | `google_sheet_tab.js` | Browser helpers (Claude in Chrome, google.com tabs): queue walk, numbered contact sheets, loose sheets, export. The person solves every captcha |
| 3 | picks file | Hand-written by the reviewer from the sheets: `i: n n n ~cert` (first = outside/cover), `# reason` for skips |
| 4 | `load_dump.py` | Reads the exported rows back from the session transcript into `<work dir>/export/*_rows.json` |
| 5 | `merge_picks.py` | Sorts picks into own/brokerage (keep, load-checked), listing pile (`data/<c>/private/photos_listing_pile.json`) and off-limits (local download only); writes `data/<c>/photos_wide.json` |
| 6 | `fold_listing.py` | Folds an approved listing pile into `photos_wide.json` with `listing_site: true` (only after Elijah's OK for that campus) |
| 7 | `../photo_wide_apply.py apply` | Folds `photos_wide.json` into `out/photos.json` (`wide: true`, no cap); safe to repeat |
| 8 | `coverage.py` | Recount |

`merge_picks.py` still reads the picks/rows file names used in the 2026-12-17 run (`sheet*.picks`, `export/sheet_*_rows.json`,
`official_O.json`, `google_A/B.json`); add a block for a new round the way the round-3 block does.
Back up `photos_wide.json`, the listing pile and `out/photos.json` to `data/<c>/cache/` before step 5.
