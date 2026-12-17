# Brief for the second set of campus agents (2026-12-15, from 3:40 pm)

You own one campus, start to finish. Read `data/_orchestration/2026-12-15-campus-agent-brief.md` first: all of it applies, with
these changes. Then follow `docs/NEW_CAMPUS_COLLECT_PROMPT.md` (its limits, "Read first" list, steps, final report).

- Running now: `washington`, `nyu`, `penn_state`, `michigan_state`, plus florida, uiuc, purdue and fiu finishing small fixes.
- Localhost receiver ports: washington 8776, nyu 8777, penn_state 8778, michigan_state 8779.
- Reddit: do not touch port 9333. The main session runs it (`data/_reddit_queue/lanes_2026-12-15b.sh`) and messages you when
  your corpus and the name extraction are ready.
- At most ONE helper at a time. Usage limits stopped the first set twice: save work every few buildings, keep STATUS.md current.

## Searching (replaces "Bing first" in the prompt)
- WebSearch has a limit of 200 per session shared by every agent, refilling about 100 an hour, and it is nearly used up. Spend it
  only on buildings that nothing else settles.
- When it says the budget is used up, do NOT query Bing, Google or any search engine in a browser, with curl, through a
  pipeline script or a third-party reader. Its notice forbids that. Mark the building `not_searched` and go on. Those get their
  search in a later session. Never write "not found" for a building that was not searched by name and by address.
- What works without a search engine: the campus directory and listing sites as lead lists, the university's housing pages, Overture,
  Google Places (within the $30), city rental-licence and county parcel data, and manager portfolios and their AppFolio /
  Buildium / Entrata / RentCafe portals. Read whole manager lists, and match every row to all your buildings.

## Reading sites
- A site that answers scripts with a 403 may be read through the shared scrape browser at normal speed (Elijah, 2026-12-15). At any
  CAPTCHA, "just a moment" page or other bot check, stop and hold that building. Do not solve, wait out, retry past or disguise.
- Before using a brokerage or MLS/IDX page, read its robots.txt and its notice. "Personal, non-commercial use" or a block on AI
  crawlers means: do not use it. National or statewide portals are not local realtors.
- Locator pages: last fallback, `source_type: locator`, and the building stays held until Elijah says yes.

## Mistakes the first five made (check for these)
- Ratings and photos attached to the wrong building: `places_enrich.py` accepts a matching street number or a loose name within
  150 m. Compare every match's name by eye and reject wrong ones.
- Feeds read only to page 1. Addresses with a building name in front ("Rally Apts, 303 E. Clark St.") missed by the matcher.
- `select_roster` credits Reddit threads on partial names. Count whole names or aliases only.
- A locator's search-filter list read as amenities.
- Per person or per unit: only as the page says, or when the prices prove it (a 2-bed cheaper than a 1-bed).
- A "leased" unit, an archived page or a sale brochure is not an available unit. Undated prices need a live feed to back them.
- One apartment given to two buildings. Give each unit to one building, by address.
- Certified private dorms and co-ops open to students count as housing. Greek and faith houses do not.
- Google place ids in a script or other file outside `data/<slug>/private/`.
- "Ready" buildings with neither a rent nor a current layout: these must have `publish_hold`.

## Aliases (Elijah asked for this)
After the Reddit merge run `python3 reddit_aliases.py <slug>`, settle `reddit_aliases_review.json`, and read the applied list by eye.
No manager or brand names, districts, or names that fit two buildings (`reddit_aliases_skip.json` blocks them). Search on the site
uses these, and an alias cannot be removed once it is live.

## Decisions Elijah already made for other campuses: use them as defaults
Income-restricted, senior and member-only housing stays out. Co-op houses follow PLAYBOOK Part 1 §5a-3. Buildings with no current
source are held, not dropped. Do not widen the area much past 5-6 km unless students name the building.

## Bot checks: use the strict switch (added 15:55)
The standard readers wait on a "just a moment" page and then retry with a saved profile and a visible window. Elijah's rule is to stop
at any bot check, so run EVERY step that opens websites with the switch on: `export FML_STOP_AT_CHALLENGE=1 FML_ALLOW_HEADED=0`
(enrich_site, enrich_listings, refresh_listings, building_photos, your own scripts and helpers). Do not run `solve_blocked.py`.
`render.js` does not test for a check itself: treat any saved page with "just a moment" / "attention required" as blocked.
For a site that 403s scripts and is not covered by a reader, `aggregator/render_clean.js` is one plain load that stops at any refusal.
A blocked site is held and listed in QUESTIONS.md.

## Google cap is $30 per campus (Elijah, 2026-12-15 9:40 pm)
This replaces every "$25" in this brief and the first one. $30 is a hard stop on the campus running total, not a target. Cached reads are never repeated.

## Required last stage: the double check (Elijah, 2026-12-15 night)
After the Reddit names are merged and the first full build is done, run the double check on YOUR campus: read
`data/_orchestration/2026-12-15-double-check-brief.md`, run `double_check_list.py <slug>`, and work through every building on it. As the campus
agent you also build the pins for what you find. Your final report gives, for buildings without rent: how many had all steps done, how many
are `not_searched`, and how many are truly not found. Do not send the final report before this stage.
