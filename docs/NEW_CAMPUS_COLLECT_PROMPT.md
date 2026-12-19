# Prompt: collect a new campus (data only, nothing pushed)

Paste this into a fresh Claude Code session started in `~/FML_rebuild`, with the blanks filled.

One campus:

> Collect every building for **<University name>** (campus slug **<slug>**, e.g. `lsu`) by following
> `docs/NEW_CAMPUS_COLLECT_PROMPT.md`. Data collection only: push nothing anywhere.

Several campuses at once (ASU, UCF and Ohio State ran this way, 2026-12-14):

> Collect every building for **<University A>** (`<slug_a>`), **<University B>** (`<slug_b>`) and **<University C>**
> (`<slug_c>`) by following `docs/NEW_CAMPUS_COLLECT_PROMPT.md`, one sub-agent per campus, in parallel (see
> "Several campuses at once"). Before starting, open old.reddit.com in the Reddit Chrome so I can log in. Data
> collection only: push nothing anywhere.

---

## Goal

Build `data/<slug>/` to the same standard as Texas A&M (`data/texas_am/`) and ASU / UCF / Ohio State (2026-12-14):
every student-relevant apartment, student housing, co-op and rented-condo building near the main campus, with
verified identity, address, pin, official website, amenities, floor plans with rents and plan images, property
photos, walk time to the main campus edge and Google rating. Target 150+ buildings for a large campus; fewer only with
evidence the search was exhausted.

What the last three campuses reached, as a yardstick:

| Campus | Buildings kept | With rent | Layouts only | Held | Dropped as not rentals | Google spend |
|---|---|---|---|---|---|---|
| Arizona State | 210 | 173 | 12 | 25 | 10 (+1 merged) | $19.62 |
| UCF | 133 | 129 | 3 | 1 | 1 | $16.15 |
| Ohio State | 145 | 128 | 13 | 4 | 5 | $12.75 |

The first pass (adapters only) priced 378 of these 505; the unpriced passes (step 10) found most of the rest.

## Hard limits (no exceptions)

- **Nothing leaves this machine except reads.** No Rate My Rent MCP writes (`create_building`, `update_building`,
  `update_listing`, publisher `apply`, ...), no `git commit` / `git push`, no edits in `~/rate-my-rent` or any other
  repo, no PRs, no messages. Write only under `~/FML_rebuild/` (data, campus config, docs/lessons). Stop at Stage 4 of
  the runbook plus Stage 2b, photos, walks and ratings; skip Stage 3b's export and Stage 5.
- **Standing rules from the nine-campus run apply** (PLAYBOOK Part 3): AppFolio approved for rent (R1.1), condos in
  scope (R1.2), off-limits sites listed and photos-only local download (R1.3), photo target and listing-site photos (R2),
  nicknames and old names as aliases (R3), 404 navigation, query-string stripping and Reddit pacing (R4), resume after a
  usage-limit reset (R5).
- **Listing sites are never a source** of rent, photos, amenities or the website (Apartments.com, Zillow, Zumper,
  RentCollegePads, CoStar sites, campus off-campus directories, and the portals `is_ils` may miss: Realtor.com,
  Redfin, Trulia, HotPads, Rent.com, Apartment List, Craigslist, Facebook, Dwellsy, national franchise
  portals). They are lead lists for names, addresses and manager names only. **Local apartment locators** (e.g.
  407apartments, Orlando) are allowed, but only as the last fallback for a building that truly has no site of its own
  (no own website, manager page or portal); the pin says `source_type: "locator"` (Elijah, 2026-12-15). `common.is_ils()` enforces this; don't
  work around it. Local realtors and small local managers' own listings are allowed (runbook Stage 2b).
- **Google:** key in the gitignored `.env` (`GOOGLE_PLACES_API_KEY`). Never write the key, place ids or Google
  results into a tracked file. Every call is logged to `data/<slug>/places_call_log.csv`; stop and ask when the
  estimated total passes $30 per campus (A&M took $18, UT $25, ASU $19.62).
- **Browser:** Claude in Chrome is the last fallback, after plain HTTP, headless Playwright and the cheap fixes. In
  Chrome: work in new tabs and close only your own, decline cookie banners, never solve a CAPTCHA, never type a
  password, never submit a form. If a login is needed (Reddit), ask Elijah to do it. Return long results through
  `window.name` + a localhost receiver (`reference/photo_pass/recv_window_name.py [file] [port]`,
  `aggregator/recv_local.py`): the browser tool cuts output at ~1k chars.
- **Two long-lived Chromes, never one per page** (runbook Stage 0): the scrape Chrome on CDP 9335 (every Playwright
  route attaches to it through `aggregator/shared_browser.js`) and the Reddit Chrome on CDP 9333. Never kill them,
  never clear their profiles, never start a separate Chromium to test a site.
- **Search engines:** Bing first. Google showed "unusual traffic" after ~30 searches. 5-10 s between searches.
- Keep `common.UA` a current Chrome version (read `navigator.userAgent` in Chrome if sites start resetting).

## Read first, in this order

1. `README.md`
2. `docs/NEW_CAMPUS_RUNBOOK.md`: the stage order, commands and exit checks. Follow Stages 0-4, **Stage 2b**,
   "Hold, don't drop" and "Changing the roster after the build".
3. `docs/PLAYBOOK.md (Part 1)`: campus config (§1), sources (§2, Reddit is Source 5), merge (§3), pins (§4),
   verification, identity and not-a-rental rules (§5a, §5a-2, §5a-3), run order (§6).
4. `docs/PLAYBOOK.md (Part 2)`: websites (§2), amenities (§3), listing adapters and the extractor catalog (§4),
   plan images (§4x), photos (§5, fetch ladder §5b), publish gate (§6).
5. `docs/POSTMORTEM_PRICING_2026-12-14.md`: why the first pass missed rent, and what is still not automated.
6. `docs/GROKBOT_HANDBOOK.md` §2.3 (the failure ladder: portal path, headed profile, cookie handoff) and §7 troubleshooting
   table: UA resets, Cloudflare, Reddit 429, slow apps, pin fields. The runbook's "Blocked sites" section turns §2.3 into
   commands (`block_check.py`): run it before any site is called blocked or listed for Elijah.
7. `docs/lessons/` (newest first: `2026-12-14-arizona_state-collect.md`, `2026-12-14-ucf-collect.md`,
   `2026-12-14-ohio_state-collect.md`, `2026-12-13-am-audit.md`, `2026-12-03-am-leases-fill.md`) and
   `campuses/texas_am.json` / `campuses/arizona_state.json` as templates.

## Steps

1. **Setup check.** `.env` has the Google key; `npm root -g` has Playwright and Chromium; Claude in Chrome is
   connected; the scrape Chrome answers on 9335 or starts on first use; nothing else holds
   `~/FML_rebuild/.cfg_edit.lock` or `~/.fml_reddit_profile.lock`. Report anything missing before going on.
2. **Campus research → `campuses/<slug>.json`** (PLAYBOOK Part 1 §1). From the university's own off-campus housing pages,
   the campus subreddit(s) and local realtor sites: the commonly named student neighbourhoods with centers and radii,
   `neighbor_cities`, `subreddits`, `city_words`, the campus directory URL (lead list), local property-manager sites
   (`extra_pm_sites`). Show the neighbourhood list with a source for each.
3. **Walk geofence: the main campus, not the landholding.**
   - `python3 aggregator/campus_geofence.py <slug> --suggest`
   - Open the campus map on the university's own site. Pick the 3-6 streets that wrap the dense core of classroom
     buildings. Leave out research parks, farms, athletics land across a highway and satellite campuses.
   - Write down which streets you picked and why (a short note for Elijah).
   - `python3 aggregator/campus_geofence.py <slug> --streets "<A>" "<B>" "<C>" "<D>" --write`
   - If an edge is flagged for bending more than 80 m, add that bend as a corner. If a corner fails, the streets are
     out of order or don't meet.
4. **Hand sources** (PLAYBOOK Part 1 §2). Collect the campus directory in Chrome (→ `recv_local.py`). Start Reddit early:
   `aggregator/reddit_fetch.js` in the Reddit Chrome (Elijah logs in once), one tab per campus, all
   behind the shared quota gate (PLAYBOOK Part 1 Source 5; `data/_reddit_queue/lanes_2026-12-15.sh` is the template). Then
   `discover_reddit.py <slug> --batch`, and check `reddit_not_in_roster.json` by hand, single-thread names included.
5. **Discovery** (PLAYBOOK Part 1 §6 run order): `discover_rcp`/`discover_ocp` → `discover_places` →
   `discover_overture` → `discover_pm_sites` → `resolve_addresses` → `discover_reddit` → `merge_candidates` →
   `select_roster` → `apply_resolutions` → `include_pinned` → `campus_completeness`. Write the topN you pass to
   `include_pinned` / `run_campus.sh` into `campuses/<slug>.json` as `"roster_top_n"`.
6. **Verify the roster before enriching** (PLAYBOOK Part 1 §5a, §5a-2, §5a-3). Check identities, merge rebrands, and drop
   leasing offices, locators, hijacked domains and Greek houses. **Also drop non-rentals now**, not after pricing:
   HOA-only condo sites, for-sale or sold-out buildings, closures and redevelopments, university-hall conversions,
   subsidized housing, managers' offices, buildings outside the area on the parcel record, addresses with no parcel,
   small owner-sold townhomes/condos, plexes under ~5 units. Record each decision in `data/<slug>/resolutions.json`
   with a reason and re-run. Unknown or unverifiable buildings are dropped with a reason, not guessed.
   After the Reddit merge, run `reddit_aliases.py <slug>` so students' spellings are saved as aliases, and settle
   `reddit_aliases_review.json` (PLAYBOOK Part 1, Source 5).
7. **Enrichment:** `enrich_site` → `enrich_amenities` → `enrich_listings` → `build_json` (the rest of
   `aggregator/run_campus.sh`). Every response is cached, so re-runs are free.
8. **Listing sources** (runbook Stage 2):
   - Move every config off saved pages to a live adapter.
   - When detection fails, find the platform in Chrome (network panel: which request carries the plans), and check
     the extractor catalog in PLAYBOOK Part 2 §4 before writing a reader: most layouts already have one.
   - A site that shows named plans without rents still gets named rows with images and "Call for pricing"
     (`plan_gallery` or `params.unpriced_label`).
   - Lock each config you checked by hand. A hand-written pin needs all the fields in runbook Stage 2 step 4
     (`source_id` included). Look at every plan image (`params.no_page_images` where the page has only photos).
   - Use rescues only for sites that block every route, and list them as frozen.
9. **Refresh** (runbook Stage 4): `python3 -u refresh_listings.py <slug> --workers 4`, then `--retry-failed`,
   then the cheap fixes. Use Chrome (`chrome_rescue_patch.py`) last. Every failure in `out/refresh_<date>.md` needs
   a reason.
10. **Unpriced passes** (runbook Stage 2b) on every building with no priced row, in order, each as a read-only Sonnet
    sub-agent writing `data/<slug>/<pass>.json` + `.md`:
    1. second pass: `"<name>" <college>` / `"<name>" <city> apartments`, own site, renamed site, Apply / Floor plans
       links to the leasing portal, manager portfolio, university page → `pricing_second_pass.json`;
    2. local realtor pass on what is listing-site-only or not found: local brokerages with a page per building,
       their IDX rent feeds, small local managers' own listings → `realtor_pass.json`;
    3. manager-first pass on everything still empty: manager from the site, portal host or the county parcel record,
       then that manager's listings; real unit count, in area, market-rate → `third_pass.json`.

    Then build the finds as locked pins (an Opus builder, reusing the catalog) and merge only those buildings:
    `refresh_listings.py <slug> --only <ids> --patch`. An address near-miss (different house number, a different name
    at the same address) waits for Elijah's yes. Drop candidates from pass 3 go to Elijah as a list.
11. **Hold what is left.** A real building with no rent and no layouts after step 10 gets `"publish_hold": "<why>"` in
    `resolutions.json` (runbook "Hold, don't drop"), then `apply_resolutions.py <slug> roster_enrich.json` +
    `build_json.py <slug> roster_enrich.json`, diffing `buildings.json` before and after.
12. **Plan images:** they are attached by the refresh (`plan_images.py`). Eye-check a contact sheet for every
    building; photos posing as layouts have happened (a bathroom as a 2BR plan, 2026-12-14).
13. **Photos:** `python3 aggregator/building_photos.py <slug>`, then the PLAYBOOK Part 2 §5b ladder for buildings still
    short (live re-read, headless, Chrome last: URLs only, downloaded by script).
    - Make contact sheets (`reference/photo_pass/sheet.py`) and look at every photo.
    - Remove stock people, other properties, the campus, logos and blog images.
    - Give a §5e reason for each building with fewer than 3 photos.
    - Target 5+ non-layout photos, no cap (PLAYBOOK Part 3 R2.1). Count with `aggregator/photo_wide/coverage.py`.
    - Still under 5: the Google Images wide pass (PLAYBOOK Part 2 §5f, tools in `aggregator/photo_wide/`), every pick
      checked against the same-building rules in §5g. Listing-site images only as R2.2 allows, flagged, and folded in
      only after Elijah approves that campus's listing pile.
13b. **Gap fill** (runbook Stage 3c): websites for portfolio-feed buildings, `management_fill.py` then the condo
    agents (condo clusters are usually run by one company, as G&B is at UT), condo amenities from a brokerage's
    building pages, `enrich_amenities` re-run on empty rentals. Write fills to raw/ and the roster, not only out/.
14. **Walks and ratings:** `python3 aggregator/places_enrich.py <slug> --buildings data/<slug>/out/buildings.json`
    → `data/<slug>/private/places_enrich.json` (gitignored). A building whose pin is wrong gets its pin fixed in the
    roster first.
15. **Second refresh on another day** (runbook Stage 4): the same buildings should succeed and row counts should not
    swing without a reason.

## Several campuses at once

- The orchestrator (Opus) runs one sub-agent per campus. Each may start its own helpers; search and recording passes
  run on Sonnet, builds of new readers and locking on Opus.
- Shared files are written only under `~/FML_rebuild/.cfg_edit.lock`, re-reading the file after taking the lock:
  `aggregator/listing_adapters*.py`, `layout_only.py`, `refresh_listings.py`, every `data/*/listing_config.json` and
  `data/*/resolutions.json`. New backends are opt-in by pin; never change `detect()` without checking 3 locked UT and
  3 locked A&M buildings give identical rows. Never edit the byte copies in `reference/legacy_ut_scraper/`.
- Reddit for all campuses runs from the main session in the one Reddit Chrome, one tab per campus on one shared quota.
  Start it as soon as Elijah has logged in.
- When an account usage limit stops the agents, resume each one with SendMessage after the reset: every step is
  cached or writes its file every few buildings.
- How many helpers: about 8, split by kind of gap and campus group, plus 2 for condo managers. Chrome runs last, as one
  agent. Each writes only its own JSON (PLAYBOOK Part 3 R5.2).
- Layout and extractor findings go into PLAYBOOK Part 2 §4 (catalog rows, "Layouts seen, no adapter yet"), not into
  Claude's memory.

## Last stage: double check every building without a site or rent

Required for every campus (Elijah, 2026-12-15). `python3 double_check_list.py <slug>` lists them in order; the steps each one needs before it
may be called "not found" are in `data/_orchestration/2026-12-15-double-check-brief.md`. A building that was not fully searched is `not_searched`.

Before that, run `python3 missed_rent_scan.py <slug>`: rents on pages already saved that no reader picked up (NYU found 3 this way). Leads only:
check each on the live page, because banners, sister buildings, hidden HTML comments and old locator pages look the same.

After the photo step, run `python3 photo_page_audit.py <slug>`: it opens each manager ad a photo came from and checks that the ad's address is the
building's (Washington and UIUC had a neighbour's photos). Other numbers of the same condo complex are fine.

## From Elijah, 2026-12-16: 404 pages and condos
- **404:** do not stop. Open the site's base address with Claude in Chrome and go through its menus normally to find where the page is now. Missing
  pages only: at a bot check or CAPTCHA still stop, decline cookie banners, submit no forms.
- **Condos students live in are wanted**, as at UT (priced from local realtors such as Uptown Realty). One row per community. Price from local
  realtors', brokerages' and managers' own rental pages, after reading robots.txt and the notice. A real community without a usable rent is held, not dropped.
- **Distance:** at a commuter campus (FIU) do not require a tie to the college past 5 km; go out to about 16 km for managed communities.

After pins change, run `python3 feed_name_audit.py <slug>`: it compares the community name inside each SightMap feed with ours (FIU's Windsor Ludlam
Trail had an Ohio building's rents). A renamed building also shows up, so look before changing anything.

After the double check, run `python3 own_site_rent_scan.py <slug>`: it opens the home page and floor plan pages of every unpriced building
with its own website and lists rents we missed (leads: pin them with a proper reader). Opening only the home page is not step 4: at FIU
"manager known, no rent" was wrong for 5 buildings whose floor plan page printed rents.

## CAPTCHA session (end of the campus)

After `block_check.py`, try each host still at `needs_person` in Claude in Chrome (Elijah's own Chrome) first. These
checks usually fire only on automated visits, so the site just opens. Capture it once (runbook "Blocked sites" step 6).
Only a site that shows a real check there goes to Elijah, who clears it himself. Never solve a check yourself. Only one
agent drives Chrome.

## When to stop and ask Elijah

**Keep QUESTIONS.md current.** When a question in `data/<slug>/QUESTIONS.md` is settled, mark it in place: prefix its
heading with `ANSWERED <date>`, and add one line saying what was decided and where it was applied. Do this whether
Elijah answered it or a later pass made it moot, for example a blocked site read later in Claude in Chrome. Never
delete the question.

- Spend passes $30 for a campus.
- A login, CAPTCHA or interactive challenge blocks something (Elijah may know the page that works, as with The Deco's
  RealPage leasing page).
- A building's identity is unclear after the §5a checks, or a source's address or name differs from ours.
- A drop that is not clearly in the PLAYBOOK Part 1 §5a-3 table.
- The main-campus boundary is ambiguous.
- Anything would write outside `~/FML_rebuild/` or to a live system.

## Final report (to Elijah, and as `docs/lessons/<date>-<slug>-collect.md`)

The runbook's done checklist, as numbers:
- buildings discovered / kept / held (with reasons) / dropped (with reasons);
- buildings with a live listing config, locked, rescue (frozen) or no public pricing;
- what each unpriced pass searched and found (counts per verdict), and the identity calls Elijah made;
- plans, priced plans and plan images; buildings priced / layouts only / held;
- buildings with 3+ checked photos, with fewer (with reasons), with none;
- buildings without a website, without a manager (condos: association / leasing manager), without amenities, and why;
- walks and ratings found;
- the geofence streets and why;
- Google spend by endpoint;
- the hand steps left for Elijah, and any new reader added to the PLAYBOOK Part 2 §4 catalog.

Nothing is published: say what the publish step will need later (rate-my-rent campus code, map-team pins,
publisher review; held buildings are skipped by the publisher until their `publish_hold` is removed).
