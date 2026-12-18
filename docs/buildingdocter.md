# Buildings_Docter notebook

**Audience:** `Buildings_Docter`, and any new agent who picks up a building addition, edit, or merge.
This is the field notebook: who owns what, the rules that have already gone wrong, and two worked cases.
It does not replace the runbooks. Commands, stage order, and the publisher guards stay where they are.

| When you need | Open |
|---|---|
| A new university, start to finish | [NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) |
| One building on a campus that already scrapes | [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md) §3, then §6 |
| Photo bar, AppFolio, aliases, blocked-site ladder | [PLAYBOOK.md](PLAYBOOK.md) Part 2 §5 and Part 3 |
| UT catalog dry-run / apply | [tools/rmr-discrepancy-updater/README.md](../tools/rmr-discrepancy-updater/README.md) |
| Why a price or a photo went wrong | `docs/lessons/` and `docs/POSTMORTEM_*.md` |
| One building's extractor or pin came back empty | [listingscrap_docter.md](listingscrap_docter.md). That log is `@ListingScrape_Docter`'s. A parser fix is not a building-queue edit |

Two checkouts, two cloud agents. Do not do site-code work inside `FML_Rebuild`, and do not do scraper wiring inside `rate-my-rent`.

| Repo | What lives here |
|---|---|
| `Elijahwanghcen/FML_Rebuild` | Source-of-truth config, scraper wiring, pins, photos, the rebuild pipeline |
| `a1baseai/rate-my-rent` | Site code, D1 migrations, the `rmr` MCP server, community profiles, the Find My Lease catalog |

---

## 1. What you own, and who you hand to

`Buildings_Docter` works the building queue on live Rate My Rent:

| `kind` | The job |
|---|---|
| `add` | A building students can rent that the site does not yet have, on one layer or both |
| `change` | A name, pin, alias, profile, or a merge of two buildings into one |

The queue arrived with rate-my-rent migration `0059` (PR #405). Read it with `list_building_requests`. Close a row with `resolve_building_request` and one of `add`, `duplicate`, `done`, or `reject`.

| Outcome | Use it when |
|---|---|
| `add` | The request was a missing building and the record now exists |
| `duplicate` | The name is already live under another id; say which id |
| `done` | A `change` (edit or merge) is finished |
| `reject` | The request should not be applied (not a rental, closed, out of area, not a separate building) |

Resolve only after both layers have been read back (section 3). A community page with no catalog record is not "already done," and a catalog hit with no community page is not "fully added."

**Teammates**

- **`@Listing_Manager`** dispatches the assignment and gets the completion report. Elijah's standing permission is to merge the PR once the required checks are green, then report back to `@Listing_Manager`. A red check is not green (section 6). This permission is for the pull request. It is not a yes to write the live site.
- **`@ListingScrape_Docter`** scrapes and uploads live listings, and moves floor plans onto the surviving catalog id. Leave unique floor plans in place until that move has happened (section 5). Do not delete a catalog record out from under plans that are still only on the retiring id. Extractor and pin repairs (a refresh that came back unpriced, empty, or blocked) are theirs: [listingscrap_docter.md](listingscrap_docter.md). Hand them the surviving catalog id. Do not edit an unrelated parser while you close a queue row.

How to add one building's scraper pin, without wiping unlocked rows, is [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md) §3. Follow that. This notebook does not repeat it.

---

## 2. Safety and repo rules

### Live Rate My Rent

Write to the live site only after Elijah's explicit yes for that building, that day. A yes on a different building or a different date does not carry ([GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md) §1). A dry run and a review markdown are always fine. Send those and stop.

Tools that write: `update_listing`, `add_listing_record`, `update_building`, `merge_buildings`, `remove_listing_record`, and either updater's `--apply` (`discrepancy_updater.py`, `publish_buildings.py`, `new_profiles.py load`). `merge_buildings` apply is irreversible. Preview first (section 5).

Merging scraper, rebuild, or updater *code and config* is a separate act from a live write. The handbook's standing merge of that code into `FML_Rebuild` `main` is not approval to change live data.

### Lock, then back up

Shared files are edited by more than one campus agent. Take the repo-root directory lock, re-read the file after you have it, edit, then release it ([NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) Stage 0; [NEW_CAMPUS_COLLECT_PROMPT.md](NEW_CAMPUS_COLLECT_PROMPT.md) "Several campuses at once"):

```bash
until mkdir ~/FML_rebuild/.cfg_edit.lock 2>/dev/null; do sleep 5; done
# re-read the file, then edit
rmdir ~/FML_rebuild/.cfg_edit.lock
```

On the shared box the checkout is `~/FML_rebuild`, and every agent locks that path. In another checkout the same directory is `<repo>/.cfg_edit.lock`. The files the runbook names as shared: `aggregator/listing_adapters*.py`, `aggregator/layout_only.py`, `aggregator/refresh_listings.py`, every `data/*/listing_config.json`, every `data/*/resolutions.json`. Give a campus-local source file the same lock when another agent might be on that campus.

Before the edit, copy the file you are about to change:

```bash
cp data/<campus>/<file> data/<campus>/cache/<file>.before_<step>.json
```

`data/<campus>/cache/` is gitignored. Before `build_json.py`, also copy `out/` (`cp -R data/<campus>/out data/<campus>/cache/before_build_<date>/`). Compare `buildings.json` and `units.json` afterwards. A building that lost priced rows, price status, amenities, photos, or aliases means put the copy back and report ([PLAYBOOK.md](PLAYBOOK.md) Part 2, "Copy and compare before every build"). `aggregator/no_pricing_evidence.py` and `aggregator/dtn_securecafe_pins.py` take this same lock; follow that pattern in new writers.

### Never commit local-only files

`.gitignore` already refuses these. Do not force-add them:

| Path | Why it stays local |
|---|---|
| `data/*/roster_*.json` | Working roster. `roster_final.csv` is the tracked export |
| `data/*/cache/` | Backups, including `*.before_<step>.json` |
| `data/*/raw/` | Saved pages |
| `data/*/private/` | Google place ids, pins, walk tables |
| `data/*/publish/new_profiles.json` | Carries Google pins (`new_profiles.py` writes it; commit `review_new.md` only when you mean to) |

Also leave untracked: `.env`, `~/.claude.json`, cookie jars, `tools/rmr-discrepancy-updater/runs/` and `live/`, `tools/rmr-building-publisher/runs/`, `data/*/local_photos/`. Never print the MCP bearer token. `tools/rmr-discrepancy-updater/mcp_client.py` reads `~/.claude.json` in-process.

### Edit source files

Facts live in the source files. `build_json.py` rebuilds `data/<campus>/out/` from them. A value written only into `out/buildings.json`, `out/photos.json`, or `out/amenities.json` disappears on the next build ([NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) Stage 3c, step 5).

| Source | Holds |
|---|---|
| `data/<campus>/resolutions.json` | KEEP / ALIAS_TO / REJECT / ADD, locked website, `publish_hold` |
| `data/<campus>/decisions_final.json` | Elijah's drops, merges, and releases. Present on florida, nyu, minnesota, purdue, washington, fiu, penn_state, uiuc |
| `data/<campus>/added_buildings.json` | Buildings the rank cut missed. UT's set is `data/ut_austin/added_buildings.json` |
| `data/<campus>/coord_overrides.json` | A pin a person verified (`web_verified` and the automatic rules) |
| `data/<campus>/listing_config.json` | The locked scrape pin. `properties` is a **list** |
| `data/<campus>/photos_wide.json` | Eye-checked wide-pass photos. `aggregator/photo_wide_apply.py apply` folds them into `out/photos.json` |

UT renames that must keep the existing catalog id also go in `data/ut_austin/publish/catalog_object_ids.json`. `emit_flat_units.py` uses that map instead of `slugify(canonical_name)`. A new slug is a new building. UT has no `publish/rmr_ids.json`.

Profile campuses map objectID to the site id in `data/<campus>/publish/rmr_ids.json` via `publish_buildings.py map`.

### Rebuild order

From `aggregator/`, after the lock and the backup:

```bash
python3 apply_resolutions.py <campus>
python3 include_pinned.py <campus> <roster_top_n>
python3 build_json.py <campus> roster_enrich.json
python3 apply_decisions.py <campus>          # only when decisions_final.json exists
```

Then diff `out/buildings.json` against the backup, and set `verifiedAt` back.

What each step actually does:

1. **`apply_resolutions.py`** rewrites `roster_final.json` and `roster_enrich.json` from `resolutions.json` (pass a roster filename to touch only that file). `ADD` rows are inserted by `include_pinned.py`; this step still copies an `ADD`'s `publish_hold`. Matching is by `original_name` = the roster's canonical name. Several rows for one building: the last one wins.
2. **`include_pinned.py <campus> <roster_top_n>`** unions `added_buildings.json` and `ADD` resolutions back into the roster, then rewrites `roster_enrich.json` as the top N plus every pinned name. The second argument is required on a finished campus. The default is 170. Read `roster_top_n` from `campuses/<slug>.json` (400 or 700 on the campuses that have it). ASU and UCF had to be patched by hand after a re-run used the wrong cut. UT and Texas A&M have no `roster_top_n` key: do not re-cut those rosters for a one-building edit.
3. **`build_json.py <campus> roster_enrich.json`** is offline (no network, no Google). The default roster file is `roster_final.json`; pass `roster_enrich.json` so the enrich slice is what gets built. It stamps `verifiedAt` with today on every row.
4. **`apply_decisions.py`** runs last. A rebuild can put a dropped building back. The script reads `decisions_final.json` and raises if that file is missing, so skip it on campuses that have none (UT and Texas A&M among them). Safe to run twice. Removed rows are kept in `decisions_removed.json`. Each campus `STATUS.md` that says "AFTER ANY REBUILD" means this step.

**Narrow edit** (a field change on buildings already in `roster_enrich.json`, no new `ADD`, no re-cut) — [NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) "Changing the roster after the build":

```bash
cd aggregator
python3 apply_resolutions.py <campus> roster_enrich.json
python3 build_json.py <campus> roster_enrich.json
python3 apply_decisions.py <campus>          # when decisions_final.json exists
```

**After the build**

- Diff against the copy. Only the intended objectIDs move.
- `build_json.py` sets `verifiedAt` to today on every row even when nothing was re-checked. Copy the previous `verifiedAt` back from `cache/before_build_<date>/buildings.json` onto every row you did not newly verify. That restores a stamp; it is not a new fact. The next `build_json.py` will stamp today again.
- A dropped building's pin still in `listing_config.json` keeps getting scraped. Remove the pin and its rows from the day's `units_<date>.json`.
- An `ADD` you are dropping has to change in `resolutions.json` too. `apply_resolutions.py` does not delete `ADD` rows by itself.

### A building is complete when all of these are true

[PLAYBOOK.md](PLAYBOOK.md) Part 3 **R2.1** is the photo bar: **5 or more eye-checked non-layout photos, no upper cap.** Count with `aggregator/photo_wide/coverage.py`. That supersedes the older "cover + 3 to 5" line in the runbook's "What fully captured means" table. Part 2 §5e still applies underneath: fewer than 3 needs a written reason (`no_site_found`, `site_has_no_photos`, `site_blocked`, `only_layouts`, `only_stock`, `not_yet_built`, `wrong_entity`). Look at every photo. Floor-plan drawings do not count. The wide pass is [PLAYBOOK.md](PLAYBOOK.md) Part 2 §5f and [NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) Stage 3.

The rest of the bar, from the runbook's "fully captured" table:

| Piece | Done means |
|---|---|
| Name and aliases | Canonical name, plus every old name and student nickname ([PLAYBOOK.md](PLAYBOOK.md) Part 3 R3) |
| Address | The building's own address, not the manager's office |
| Distinct pin | This building's point, not a centroid shared with a neighbor. A `coord_review` pin is left off the map |
| Website | The building's own site or its local PM page. An ILS (Apartments.com, Zillow, Rentable, RentCollegePads) is a lead list only |
| Amenities | From that site or the manager page, written where a rebuild keeps them (`raw/<id>/amenities.json` and the roster) |
| Plans | Named rows from a locked live adapter, or an honest `no_public_pricing` with the quote |
| Walk time and rating | `aggregator/places_enrich.py`. UT pushes with `update_listing` and the product tables. Profile campuses read `shared/campus-places/<campus>.json` (runbook Stage 3b) |

Report the holes that are still open. A catalog row that exists so the scraper can attach listings is not a complete building.

### Which publisher

| Campus | Plans live in | Tool in this repo | MCP |
|---|---|---|---|
| UT Austin | Find My Lease catalog | `tools/rmr-discrepancy-updater/discrepancy_updater.py` | `search_listings`, `get_listing`, `update_listing`, `add_listing_record` |
| Every other campus (profiles) | The community building's `floorPlans` | `tools/rmr-building-publisher/new_profiles.py` for a campus the site has never had; `publish_buildings.py` to keep plans and an empty gallery fresh | `search_buildings`, `get_building`, `update_building` |

Both publishers: dry run, then Elijah approves one building, then apply with `RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN`. Guards (8 plans / 40% flip hold, 45% price hold, $300 floor, no blanking a price or an image) are in the handbook §6 and the updater README. Do not weaken them.

`new_profiles.py` writes `data/<campus>/publish/new_profiles.json` (gitignored) and `review_new.md`. `publish_buildings.py plan` writes `runs/<campus>/<date>/review.md`. UT's review is `tools/rmr-discrepancy-updater/runs/<date>/review.md`.

### Blocked sites and captures

Claude CLI and Claude in Chrome are the last step of the blocked-site ladder, after plain Chrome UA, curl, the leasing platform's own feed, and the shared scrape Chrome. The ladder is [NEW_CAMPUS_RUNBOOK.md](NEW_CAMPUS_RUNBOOK.md) "Blocked sites" and [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md) §2.3. Agents record the host; they do not solve a check. A capture is frozen: the weekly refresh still cannot read that site. The ordinary `rmr` MCP session in section 3 is how live reads and approved writes happen. It is not a capture tool.

---

## 3. Live `rmr` MCP and deploys

On the shared box the client is `/home/box/.local/bin/claude`. The server is configured in `/home/box/.claude.json` under `mcpServers.rmr` (the handbook's `~/.claude.json` is that file when home is `/home/box`):

`https://rate-my-rent.a1base.workers.dev/api/mcp`

When auth expires, reconnect with `/mcp` in that Claude session (`start-claude-code-and-reconnect-rmr-mcp`). Do not paste the bearer token into a commit, a log, or a chat. The operator header the client sends is `X-RMR-Operator: elijah`.

**`a1baseai/rate-my-rent`:** merging to `main` with the required checks green starts the `Deploy to Cloudflare` workflow, and that deploy applies new D1 migrations. Wait until `Deploy to Cloudflare` has succeeded before any live MCP call that depends on the new migration. A tool from migration `0059` or `0061` called against the previous schema fails or, worse, half-applies.

### Always read both layers

A property can have a live community page and still have no Find My Lease catalog record. `get_listing` then returns not found, and the site shows "Listing details coming soon." The opposite happens too: a catalog row with no community profile.

| Layer | Read | What it is |
|---|---|---|
| Community building | `search_buildings`, then `get_building` | The profile students open: name, pin, photos, facts, reviews, rent reports |
| Find My Lease catalog | `search_listings`, then `get_listing` | The listing record, floor plans, features, amenity score, heat-map pin |

Do this before you call a building missing, and again before you call it present. `merge_buildings` moves the community profile. It does not update the catalog. Catalog edits are their own calls (section 5).

After every write, read it back with `get_building` and `get_listing`. A call that returned success and a page that still shows the old name are not the same fact.

---

## 4. Adding a missing building — Tower View Apartments

**Request shape:** `kind = add`. Address `926 E Dean Keeton`, area `north_campus`. PLAYBOOK Part 1 §5c lists it under `layouts_only`: "Tower View until EQ's AppFolio listed 926 E Dean Keeton (2026-12-18)."

**What was already there.** `search_buildings` found the community building: id **36**, slug `tower-view-apartments`, two student rents, bundled pin `30.28854, -97.72706`. `get_listing` / `search_listings` found no catalog record, which is why the page said listing details were coming soon. The building was not missing. The catalog row was.

**What was actually required.** One `add_listing_record`:

- `catalog: "buildings"`
- `objectID: "tower-view-apartments"`
- no cover image

That is the id `@ListingScrape_Docter` and the UT scraper attach listings to. The catalog row is what those three listings hang on. The locked pin's public price is still the one vacant AppFolio unit (1 bd / 1 ba, 550 sqft, $1,495, available 2027-01-01). Do not invent the other two rents onto the pin. Creating a second community building would have split the two student rents onto a duplicate page.

**Scraper pin** (already locked in `data/ut_austin/listing_config.json`, objectID `tower-view-apartments`, `source_id` `src_63`):

| Field | Value |
|---|---|
| backend | `appfolio_listings` |
| url | `https://eqre.appfolio.com/listings` |
| portal | `https://eqre.appfolio.com` |
| address_match | `926 e. dean keeton` |
| manager | EQ Real Estate, LLC |

`appfolio_listings` (`reference/legacy_ut_scraper/extractors/http_extractors.py`) keeps a marker when any `address_match` string is a substring of the address. A short string pulls in every other building on that portal. EQ's feed also lists **924 E Dean Keeton (Red River Place Apartments)**. `926 e. dean keeton` keeps that neighbor off this pin. `rentable.co` is not a website and not a rent source (PLAYBOOK Part 1 §5c: Rentable is a lead list; `common.is_ils`). Rented units that showed up only there were not stored. AppFolio is an approved rent source (PLAYBOOK Part 3 R1.1). The marker payload has no floor-plan image.

The looser sibling is `appfolio_smart` (name, 150 m, or same street). Use it only when you mean that radius. A shared PM feed needs the strict `address_match`.

**Gaps still open after the catalog add.** Say them in the report. The locked pin's own note says property photos are still missing, so the R2.1 bar (5+ eye-checked non-layout photos) is not met. The live pin `30.28854, -97.72706` is a bundled point, not a distinct pin for 926. Those two are unfinished. Do not resolve the queue row as if the building were complete, and do not invent a rent or a photo to close them.

---

## 5. Merging two buildings — 1883 at Cameron House and 1883 at Montgomery House

**Request shape:** `kind = change`. The two communities are one building, **1883 at Cameron & Montgomery House**, at 2707 Rio Grande. The Montgomery page 404s: `https://www.1883atx.com/austin/1883-at-montgomery/student/`. The surviving page is `https://www.1883atx.com/austin/1883-at-cameron/student/`.

This pair used to be the example of two pins that share a leasing office and must stay separate (the four Quarters houses still are). They stopped being that example on 2026-12-18, because one of the URLs is dead and the operator merged them. [GROKBOT_HANDBOOK.md](GROKBOT_HANDBOOK.md) §3 and the troubleshooting table, and [PLAYBOOK.md](PLAYBOOK.md) Part 1 §5c `name_collision`, both say so. Do not generalize this merge into "same manager means same building."

Surviving id, on both layers: **`1883-at-cameron-house`**. Retiring catalog id: **`1883-at-montgomery-house`**.

### In FML_Rebuild

The locked pin stays `objectID: "1883-at-cameron-house"`. `property_name` stays `1883 at Cameron House` so a rebuild does not mint a new objectID. The official name and both old names are aliases on that pin (`1883 at Cameron & Montgomery House`, `1883 at Montgomery House`, plus the short forms). The note in `data/ut_austin/listing_config.json` records the retired `source_id` `b4_18` and says not to add a second building. Listing rows are combined by the scrape, not by a second pin.

`data/ut_austin/publish/catalog_object_ids.json` pins the new canonical name to the surviving id:

```json
"1883 at Cameron & Montgomery House": "1883-at-cameron-house"
```

`data/ut_austin/publish/properties.csv` carries the same name and the surviving URL. The roster row uses the merged name and keeps both old names as aliases.

Drop the dead Montgomery pin. Re-key photos and amenities onto `1883-at-cameron-house` in the source files (`photos_wide.json`, `raw/<id>/amenities.json`, the roster), then rebuild. Editing only `out/photos.json` or `out/amenities.json` loses the move on the next `build_json.py`.

The Cameron student page prices plans as Total Monthly Leasing Price. `entrata_pp` keeps that on `total_price_with_mandatory_fees` (`price_basis: total`), and a plain curl of the student URL still gets Cloudflare. That parser note is [listingscrap_docter.md](listingscrap_docter.md). Leave it there.

### On live rate-my-rent, in this order

`merge_buildings` does not touch the catalog. Do the community merge first, then the catalog, then read both back.

1. **`search_buildings` and `get_building` on both buildings.** Write down ids, names, pins, photos, facts, floor plans, website, and aliases before you change anything. You will need the non-empty fields from the building you are about to retire.

2. **`update_building` on the survivor** (`1883-at-cameron-house`). Copy every non-empty profile field the retiring building has and the survivor does not (photos, facts, floor plans, website, and the rest). Set the one canonical pin, `30.2925, -97.7438`. Rename to `1883 at Cameron & Montgomery House`. The previous name stays on as an alias by itself; still check the alias list after the read-back.

3. **`merge_buildings` preview, then apply with the `previewToken`.** Apply is irreversible, and another merge invalidates the token, so preview and apply are a pair for this one building. Rate-my-rent PR #421 / migration `0061` is what makes this merge do the following. Wait for `Deploy to Cloudflare` on that migration before calling it.
   - Moves reviews, rent reports, surveys, chat, and facts onto the survivor.
   - Stamps `origin_name`, so the page can say "From when this building was named …".
   - Unions profile amenities, up to 60.
   - Adds the retiring building's names as aliases.
   - Ratings and surveys follow those aliases. So does "Touring or signing at …", which the browser keeps in `localStorage` under the name.

4. **A single review** can be corrected with the `rmr` MCP directly when the change is the review's own text or fields. That needs no rate-my-rent PR. A schema change or a UI change still does.

5. **Catalog, as its own step.**
   - `get_listing` on `1883-at-cameron-house` and on `1883-at-montgomery-house`.
   - `update_listing` on the survivor. `features` is replaced by the list you send, so send the full union, not the survivor's old list plus a hope that the other list remains. `aliases` must include both old names. `update_listing` refuses a rename of an imported `canonical_name`. Leave `canonical_name` alone. The community rename already happened in step 2; the catalog id stays `1883-at-cameron-house` because `catalog_object_ids.json` says so.
   - **Floor plans before any delete.** Look at the retiring id's live floor plans. If any plan is only on `1883-at-montgomery-house` and `@ListingScrape_Docter` has not moved it onto `1883-at-cameron-house`, stop. `remove_listing_record` on the retiring building, its floor plans, and its amenity-score record also drops the duplicate heat-map pin. Call it only once no unique unmoved floor plan remains.

6. **Read back.** `get_building` and `get_listing` on the survivor, and `get_listing` on the retiring id if you removed it. Check the name, both old names in aliases, the single pin, the union of features, and that the Montgomery catalog row is gone only if step 5 said it could go. Then tell `@Listing_Manager`, including any floor plan that was left in place on purpose.

---

## 6. CI and GitHub

`rate-my-rent` CI is `npm run check` plus full Playwright on `chromium` and `webkit`. Budget 15–25 minutes. Do not merge because the run has been quiet for a few minutes.

**Known flake.** WebKit sometimes fails `tests/browser/rent-share.spec.mjs` with `Target page, context or browser has been closed` while closing the "Keep the community safe and trusted" dialog. The twin Check run on that exact commit can be green. Treat a match to that signature as a flake you can describe, not as a failure you can merge through.

**You cannot re-run the job.** `cursor-github` and the cloud-agent GitHub integration both get `Resource not accessible by integration` on a workflow re-run. Do not keep retrying the API.

**A red check stops the merge.** Elijah's standing permission covers a PR whose required checks passed. It does not cover merging over red. Ask Elijah whether to accept a verified flake or to push an empty commit for a fresh run. Then merge, and send `@Listing_Manager` the report: request id, outcome (`add` / `duplicate` / `done` / `reject`), community id, catalog id, what was written, what is still missing (photos, pin, plans), and the PR link. Say plainly whether any live write happened, and quote the yes that covered it.
