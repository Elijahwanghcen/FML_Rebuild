# FML Rebuild playbook

One playbook for standing up a campus. It was two files until 2026-12-17; section numbers are kept inside each part, so
cite them as "Part 1 §5a-2", "Part 2 §4x", "Part 3 §R4".

| Part | Covers | Was |
|---|---|---|
| [Part 1. Discovery](#part-1-discovery) | Finding every student-relevant building: sources, merge, aliases, roster, stop condition | `PLAYBOOK.md (Part 1)` |
| [Part 2. Enrichment](#part-2-enrichment) | Location, website, amenities, floor plans and rent, plan images, photos, final build | `PLAYBOOK.md (Part 2)` |
| [Part 3. Standing rules](#part-3-standing-rules) | Decisions from the nine-campus run (2026-12-16/17) that apply to every new campus | new |

Step-by-step commands: `NEW_CAMPUS_RUNBOOK.md`. The prompt a collecting session runs: `NEW_CAMPUS_COLLECT_PROMPT.md`.

---

# Part 1. Discovery

_Playbook 1: Find every student-relevant building around a campus_

Audience: an AI agent (or engineer) standing up the listing aggregator at a new campus.
Goal: a deduplicated roster of **150+ buildings** (purpose-built student housing first, then
conventional apartments students rent, co-ops and private dorms, then condo buildings), each
with a canonical name, aliases, address and an owned coordinate. No Greek houses, no single
houses, nothing more than a 30-minute drive away.

Everything here was tested by rebuilding UT Austin blind (without looking at the existing
143-building roster) and then scoring against it. Code lives in `aggregator/`. Measured
results are in `docs/RESULTS.md`.

## Known gaps / open questions

- Reddit cannot be read unattended (see Source 5). It needs the user to log in once per machine.
- Listing aggregators (ILS) are not scraped for anything: not apartments.com / CoStar, Zillow,
  Redfin, Zumper, not RentCollegePads, not CoStar-run campus directories (aggiesearch.tamu.edu).
  `common.is_ils()` lists them. Rent, floor plans, amenities, photos and a building's website
  come only from the building's own site or from a local realtor / property-manager firm
  (Uptown Realty in Austin, Westside Group, a College Station PM). The one remaining use of a
  campus directory is a lead list in Source 4 (name, address, coordinates).
- The student-relevance ranking is a heuristic tuned on one campus (UT). Treat the tier cut-offs
  as a starting point.
- Buildings far outside the named neighborhoods (UT had ~12 at 5–40 km, added by student rent
  submissions) are not discoverable by area search. They only arrive through Reddit mentions
  or later user submissions.
- Discovery produces names. It does not prove each name is a real, separate, residential
  building. The verification rules in section 5a are specified and are not yet enforced by
  `select_roster.py`; a second-campus check found duplicates of rebranded buildings, a
  locator service, an office centre and names with nothing behind them in the roster.

<!-- VERBAL NUANCE: -->

## 0. How the UT roster was really built (and why that can't be repeated)

The UT list of 143 grew from student-submitted rents over time. Each new name was then looked
up by hand. A new campus has no submissions, so discovery has to be done from area sources.
The blind test below shows which sources replace the student signal.

<!-- VERBAL NUANCE: -->

## 1. Write the campus config (`campuses/<slug>.json`)

Fields: `name`, `short` names, `city`, `state`, `center` (lat, lng of the academic core),
`core_radius_m`, `max_radius_m` (30-minute drive cap; 15 km for a college town, 30 km for a
metro), `neighborhoods` (name, center, radius), `subreddits`, `city_words` (stripped when
comparing names), `neighbor_cities` (every other city or town inside `max_radius_m`),
`rcp_urls` / `ocp_base` (campus directory), `extra_pm_sites`.

`neighbor_cities` matters more than it looks. Student housing routinely sits across a city
line. Any search, site check or address match that uses only the campus city fails for
those buildings: the query returns listing sites only, and the building's own page (which
names the other city) is rejected as "wrong town". Always take the city from the
building's address first and fall back to this list.

How to choose neighborhoods:

1. Run Source 1 (Google Places) once over the whole `max_radius_m` and bucket the residential
   results on a 0.01° grid. The dense cells are the student neighborhoods (A&M: Northgate,
   Holleman/Jones Butler, Wolf Pen Creek, the Barracks area). The directory lead list in
   Source 4 shows the same clusters if you already have it.
2. Cross-check names with the campus subreddit wiki/FAQ ("where should I live") and the
   university's off-campus housing page.
3. Give each neighborhood a center and a radius that covers its cluster. Overlap is fine.

Dense urban campus (UT): `core_radius_m` 2,600. Spread-out college town (A&M): 3,500 plus
several outlying neighborhoods.

<!-- VERBAL NUANCE: -->

## 2. Sources, in the order to run them

| # | Source | Script | UT roster found alone | What it is good for |
|---|---|---|---|---|
| 1 | Google Places (New) grid + text search | `discover_places.py` | 86% | The backbone. Finds almost everything that has a Google listing |
| 2 | Overture Maps places + buildings + addresses | `discover_overture.py` | 26% | Weak for discovery; essential for free coordinates and for finding realtor offices |
| 3 | Local realtor / property-manager sites | `discover_pm_sites.py`, `resolve_addresses.py` | adds condos | The only way condos without a Google listing appear |
| 4 | Campus off-campus directory (LEAD LIST ONLY) | `discover_rcp.py`, `discover_ocp.py` | strong student signal | Names, addresses, coordinates. Never rent, floor plans, features, photos or a website |
| 5 | Reddit | `reddit_fetch.js`, `discover_reddit.py` | student signal + nicknames | Which buildings students actually talk about, slang names |

Combined UT result: **128 of 143 (90%)**. Of the 15 misses, 12 are 4–40 km from campus and
outside every named neighborhood, and 3 are in range (see section 5).

### Source 1: Google Places

- **Nearby Search returns at most 20 results and has no paging.** A fixed grid silently
  truncates dense blocks. Use a quadtree: search a square; if it returns 20, split into four
  and recurse until a cell is not full or is under 70 m. Types:
  `apartment_building, apartment_complex, condominium_complex, housing_complex`.
- Run the quadtree over the core square and over each neighborhood.
- Then Text Search (3 pages = 60 results) per neighborhood for: student apartments,
  apartments, student housing, condominiums, condos for rent, housing co-op, private
  dormitory, apartment complex. This catches places Google types as something else. Dobie
  Twenty21 (a private dorm) is typed `shopping_mall`.
- Cache every response and log every call (`places_call_log.csv`). UT cost about $18 at list
  price for ~525 calls.
- Store only `place_id` long-term. Google's terms allow lat/lng for 30 days and nothing else.
  Use the pin to pick a building outline, then store the outline's center (Playbook 2).

Filters applied to Places results (`merge_candidates.py`):

- Drop hotels, lodging, hostels, schools.
- Drop names that are companies, not buildings (realty, management, locators, LLC, group).
- Drop listing titles posing as places ("Massive 1,670 sqf West Campus Condo - 11min Walk to UT").
- A non-residential type is kept only if a student-housing text query returned it and it is
  inside the core; it is flagged `needs_review`.

<!-- VERBAL NUANCE: -->

### Source 2: Overture Maps (free, storable)

`overturemaps download --bbox … -t place|building|address`.

- `place`: residential categories become weak candidates. Realtor / property-management
  places within `pm_radius_m` of campus become the site list for Source 3. Uptown Realty
  (the source of 32 UT condo buildings) was found this way, not through Places types.
- `building`: footprint polygons with height. Used for coordinates and size.
- `address`: US National Address Database points. This is a free rooftop geocoder (Playbook 2).

The Overture schema changes between releases. In late 2026 the category lives in
`basic_category` and `taxonomy.primary`, not `categories.primary`.

<!-- VERBAL NUANCE: -->

### Source 3: Local realtor and property-manager sites (where condos hide)

Condos are individually owned. They have no leasing office, often no Google listing, and no
website. They do appear on the "communities" or "properties" page of the two or three local
firms that lease them (UT: uptownrealtyaustin.com, gbatx.com, westsidegroup.com,
condojoe.com, realtyprosaustin.com).

Site selection rule (campus-agnostic):

1. Any Places or Overture candidate near campus typed real-estate agency / property
   management, or whose name contains realty, properties, management, leasing, locator.
2. Any website domain shared by two or more residential candidates (portfolio operators such
   as American Campus, Yugo, a local co-op network).
3. A few web searches per campus: "<neighborhood> condos for rent <city> property management",
   "<campus> pre-lease condos". Add what turns up to `extra_pm_sites`. AppFolio portals
   (`<firm>.appfolio.com/listings`) show up here and parse well.
4. Deny list: national brokerages, short-term rental brands, social media, commercial real estate.

Then for each site, two passes:

1. **Sitemap pass (no LLM).** Read `/sitemap.xml`, keep sub-sitemaps whose name says
   communities / properties / buildings / condos (skip posts, agents, per-unit rentals and homes
   for sale), and take every page in them as one building: name from the page's `<h1>`, url kept.
   This is how a firm with 30+ condo pages is covered completely. UT: uptownrealtyaustin.com has
   a `communities-sitemap.xml`; the home page plus four portfolio pages through an LLM found only
   12 of its communities and mislabelled others.
2. **Portfolio-page read.** The home page plus up to four links that look like portfolio pages
   (communities, properties, listings, condos, availability), text handed to an LLM for
   `{name, address, type, url}` of multi-unit buildings in the city. Read liberally: some firms
   have no sitemap.

Local realtor / PM firms are read like a first-party site later on: their per-building page is
the website seed when the building has no site of its own, and the firm's page parser
(`uptown_realty`, `westside_prose`, AppFolio portals) supplies rent. They are not aggregators.

Follow-ups that mattered:

- Many pages give a name with no address. `resolve_addresses.py` opens the building's own
  page on that site and takes the first street address that exists in the NAD index. An
  address that appears on more than three building pages of one site is the firm's office
  and is ignored. UT: 67 of 267 name-only candidates recovered.
- A listing titled "ADDRESS Unit 203" is a unit, not a building. Strip the unit and use the
  street address as the name. It will merge with the building later by address.

UT numbers: 243 sites picked, 116 returned buildings, 776 raw candidates.

<!-- VERBAL NUANCE: -->

### Source 4: Campus off-campus directory (lead list only)

The university's off-campus housing directory (RentCollegePads or its white-labels such as
housing.offcampus.utexas.edu, or a CoStar / Off Campus Partners site such as aggiesearch.tamu.edu)
is a listing aggregator. It is **not a scraping destination** for anything about a building.

What it may be used for: knowing that a building exists. `discover_rcp.py` / `discover_ocp.py`
keep only name, street address, coordinates and the per-bed flag, and `merge_candidates.py`
uses them as one more source family for dedupe and for the student-relevance score.

What it may not be used for, anywhere in the pipeline:

- Rent, floor plans, availability. There is no directory fallback in `enrich_listings.py`. A building
  whose own site or local realtor shows nothing is `not_publicly_listed`.
- Amenities / feature checklists, photos, management company.
- The building's website. A directory URL is never a seed: `merge_candidates.py` drops any
  aggregator URL from `website`, and `enrich_site.py` refuses one as a crawl seed.

How the real data is found instead (this is what the original FML scraper did): follow the
building to wherever it actually leases. Two cases.

1. Purpose-built and conventional communities: the community's own website, then its leasing
   platform's feed (Playbook 2 section 4).
2. Condos and small buildings with no site: the **local realtor / property-manager firm** that
   leases them. UT: uptownrealtyaustin.com has one page per condo (`/communities/<slug>/`) and
   the original scraper read each one directly. Source 3 finds those pages (see below).

If a directory is the only place a building appears, keep the row as a lead (`REVIEW`) and look
for its owner or realtor by address. Do not copy the directory's numbers.

Dropping Source 4 entirely costs discovery recall, not data quality. To run a campus without it,
leave `rcp_urls` / `ocp_base` out of the campus config.

<!-- VERBAL NUANCE: -->

### Source 5: Reddit

Students name the buildings they live in, including nicknames ("Callaway", "26 West",
"Villas on St Gabe").

Access: script requests get 403, headless and automated Chrome get a human check, the
`.json` endpoints return 403 even when logged in, and both the Claude Chrome extension and
web search refuse reddit.com. What works: `reddit_fetch.js` opens a normal Chrome window
with its own profile, the user logs in once, and the script reads old.reddit.com search
pages and threads as rendered HTML at a slow rate.

Queries per subreddit: apartment recommendations, best apartments, where to live,
"<neighborhood> apartment", condo, co-op, apartments to avoid, worst apartment, housing
advice, cheap apartment, quiet apartment, private dorm, apartment review, which apartment.
Read the 120 most-commented threads.

`discover_reddit.py` then asks an LLM for building names per thread, counts threads per
name, and looks up names no other source has with one Places Text Search each (only names
in two or more threads). UT: 120 threads, 187 distinct names, 88 in two or more threads,
23 lookups, 16 located.

Thread counts are the best available stand-in for "students live here". They feed the ranking.

**Running it without getting blocked (ASU / UCF / OSU, 2026-12-14).** Parallel runs from three agents got the account
HTTP 429 for about four hours. What works:
- One plain Chrome (CDP 9333, `~/.fml_reddit_profile`) that stays open. `reddit_fetch.js` attaches to it (or starts
  it detached), works in its own tab and closes only that tab. Elijah logs in there once. The Claude in Chrome
  extension cannot open reddit.com at all.
- **The limit is Reddit's own quota: 100 points per account in fixed 10-minute windows.** Every page says what is left
  (`x-ratelimit-used`, `-remaining`, `-reset`). A search page costs 2 points, a thread 1. A person browsing on the same
  account spends from it too.
- **One tab per campus, all at once, sharing that quota** (2026-12-15; `data/_reddit_queue/lanes_2026-12-15.sh <slug>`
  is the template). `reddit_fetch.js` takes every load from one shared gate (`~/.fml_reddit_gate.json`): it spreads the
  points left over the time left, keeps 10 in reserve, and holds every tab until the reset when they run out. More tabs
  don't make it faster. Measured: UF, UIUC, UMN, Purdue and FIU, 677 threads read, 12:50-14:20, no 429. Five tabs without
  the shared gate were blocked after about four minutes.
- Budget about 1 minute per 9 threads over all campuses. The lock `~/.fml_reddit_profile.lock` belongs to the session
  running the tabs.
- A 429 shows as Chrome's own error page (`chrome-error://chromewebdata/`, "HTTP ERROR 429", `goto` returns null). Chrome can
  replay a stored 429 for one URL after the window has reset, so our tabs run with the cache off. Don't freeze a fetch
  process (`kill -STOP`): its attached Chrome then blocks every new tab.
- Re-runs resume: finished searches and opened threads are skipped.

**Reading names:** `discover_reddit.py <slug> --batch`. It puts many threads in one LLM call (Purdue: 64 calls for 1,188
posts; one call per thread, each with ~27k tokens of overhead, uses up the usage limit). It also reads the title and text
of posts that were found but not opened, and writes `reddit_not_in_roster.json`: every name we don't have, **including
names in only one thread**. Check those by hand with free sources; a "which of these apartments?" post often names a
building once. `--max-usd` caps the paid Places lookups (names in 2+ threads only).

<!-- VERBAL NUANCE: -->

- **Second pass without an LLM (2026-12-15):** `python3 reddit_text_scan.py <slug>` after `discover_reddit.py --batch`. The batched read found
  about half of the threads that name a building (StuyTown 7 of 46), so thread counts from it are too low and a one-time name can be missed.
  The scan reads every saved post in full and writes `reddit_text_scan.json`: `known` (candidate and roster names with real thread counts)
  and `phrases` (capitalised names that match nothing yet; mostly neighbourhoods and dorms, check each).
**Student spellings become aliases (last step of the Reddit merge).** The site's search and autocorrect match typed names
against each building's aliases, so nicknames and misspellings must be stored, not only used for matching. When the roster is
final run `python3 reddit_aliases.py <slug>` (offline, free). It adds each spelling that fits exactly one building to
`out/buildings.json`, and `build_json.py` repeats it on every later run. Then read `reddit_aliases_review.json`: confirmed
nicknames go in the resolutions' `aliases_add`, then run the step again. Never add a district, a street or a name two
buildings share. Rate My Rent ignores shared aliases and allows 60 per building.

### Sources tested and rejected

- apartments.com, apartmentfinder.com, forrent.com: Akamai "Access Denied" for scripts.
- zumper, rent.com, apartmentguide, uloop, collegerentals: listing aggregators. Not used for
  discovery, rent, amenities, photos or websites. A building with no site of its own is
  found through its local realtor (Source 3), not through an aggregator.
- homes.com / redfin neighborhood condo pages surface condo building names in web search
  results. A manual hint only. Nothing from them is stored.

<!-- VERBAL NUANCE: -->

## 3. Merge, dedupe and aliases (`merge_candidates.py`)

Dedupe is the core of the system. Buildings get renamed when they change owners, one Google
listing can stand for several buildings, and one building has many names.

Rules:

- Compare only candidates within 200 m of each other.
- Merge when: same Google place_id; or same street-number address; or within 60 m and name
  similarity ≥ 85; or within 200 m and similarity ≥ 92.
- Never merge on distance alone. 1883 at Cameron House and 1883 at Montgomery House are 30 m apart and were separate buildings. The operator combined them in December 2026 (Montgomery's page 404s); that later fact is what merged the catalog row, not the 30 m.
- Name similarity: strip filler words (apartments, condos, the, at, student, living, city
  name) but keep identity words (house, place, square). Compare with spaces removed too
  ("Windtree" = "Wind Tree", "Treehouse" = "Tree House"). **Do not trust token-subset
  matching for one-word names**: "Salado Place", "Casa De Salado" and "The Salado
  Apartments" are three buildings and a subset score rates them 100.
- Every surviving name becomes an alias. Keep every source for provenance.
- Canonical name preference: campus directory, then the Google listing with the most
  ratings, then realtor sites, Reddit, Overture.

Alias cases seen at UT that the rules must survive:

| Case | Example |
|---|---|
| Rebrand | Ion Austin = University House; Ballpark East = Collective on Riverside; Pointe on Rio = Tradition on Rio |
| Google uses a different name | Haus 535 is "Haus 5350"; The Marian Condominiums is "The Salado Apartments" |
| Same name, different building | Elan 24 (livingatelan.com) is not Elan East; Buena Vista near campus vs "Buena Vista at Riata" 15 km away |
| One listing, many buildings | "The Block" is one Google place for eight buildings; "Halstead Co-op & Nueces" |
| Name matches a street | "Hyde Park Court", "2400 Nueces", "Duval Villas" return a street or an empty shell unless queried with "Apartments" and the address |
| Two buildings, one pin | Texan & Vintage got the pin of Crest at Pearl |

Rebrands cannot be resolved by rules alone. When two names share an address or outline, the
merge handles it. When Google simply uses another name, a person or an LLM check of the
building's own page has to confirm it; record the result as an alias.

Rebrand signals that only show up once websites are fetched (Playbook 2 section 2c). Feed
them back into the merge:

- The old name's domain loads a page branded with the new name.
- Two roster entries resolve to the same website and are not sister properties.
- A listing site shows one address under a different name than the roster's.

In each case keep one building, under the name its own site uses today, and move the other
names to aliases. Do not carry the old entry forward as a second building.

Aliases come from sources of very different quality. A name taken from a directory row, a
realtor page or a listing site can belong to the building next door. Store each alias with
its source, and only publish aliases that share the building's address or appear on the
building's own site. A wrong alias is worse than a missing one: it routes another
building's students and reviews to this page, and some destinations cannot remove an alias
once it is imported.

<!-- VERBAL NUANCE: -->

## 4. Coordinates, size and ranking (`select_roster.py`)

Coordinates are covered in Playbook 2 section 1. In short: NAD address point, then the
building outline it falls in, store the outline's center, flag disagreements for a manual
right-click check.

Size: outline area × floors (height ÷ 3.2 m) ÷ 75 m² gives a rough unit count. Used to rank
and to decide how hard to look for amenities. A building under 220 m² known from one source
is almost certainly a house and is pushed down.

Student-relevance score (higher = more evidence students rent there):

| Signal | Points |
|---|---|
| In the campus directory | +3 |
| Reddit threads mentioning it | +1 each, max 3 |
| Each extra independent source family | +1 |
| Within 1.5 km of campus / within the core | +2 / +1 |
| 20+ Google ratings | +1 |
| 40+ estimated units | +1 |
| Student housing, co-op or dorm type | +1 |
| Has a website | +0.5 |
| Needs review / tiny single-source building | −2 / −3 |

Tier A is score ≥ 4, B is ≥ 2, C is the rest. Buildings outside every neighborhood are kept
only if the directory or Reddit names them.

UT check: the merged set held 905 buildings (816 ranked). The top 150 ranked buildings
contained 96 buildings from the old roster; the rest of the top 150 are real student
buildings the old roster never had (Taos Co-op, 21st St Co-op, The Hive Red River).

The score ranks candidates. It does not verify them. Verification is section 5a.

<!-- VERBAL NUANCE: -->

## 5. Completeness checks and the stop condition

### 5a. Verify before counting (clean first, then big)

A roster entry counts toward the 150 only when all of these hold. Check them before
enrichment spends time on the entry, and again after websites are fetched.

1. **It has a street address** confirmed by at least one source that is about this
   building (its own site, its operator's page for it, a local realtor's page for it, or a Google
   listing with the same name and address).
2. **It is housing.** Not an office or retail centre that shares the name, not an
   institution's dining or services building that a dorm cluster is named after.
3. **It is a building, not a business.** An apartment locator, a referral service, a
   property manager or an owners' association is not an entry, even when its name ends in
   "Apartments".
4. **It is one building, counted once.** Not the former name of another entry (section 3).
5. **It exists now.** A project that is announced or under construction is kept on `hold`
   and not shown until it leases.

Anything that fails 1 to 4 is dropped to a rejects file with the reason. A name with no
address, no site and no listing page after the full search ladder is dropped too. Do not
publish it as an empty page and do not keep it to reach the target. Playbook 2 section 6
defines the `publish_status` values.

Cheap tests that catch most of these early:

- Fetch the entry's website and read the title. A locator, an office centre and a lapsed
  domain are obvious in one line.
- Group entries by website. Shared sites are sister properties, duplicates or generic pages.
- Group entries by address and by outline.
- Flag entries whose only source is one realtor page or one listing row.

### 5a-2. Identity rules and the resolutions file (A&M review, 2026-11-17)

A person checked every A&M building that had no website and no listings. 27 of the 28
looked unresolvable to the pipeline. The review found real sites for 9 of them, 3
renames or aliases, and 11 rows that were never communities. Those findings are now
rules.

**Automatic rejection in `merge_candidates.py` (`entity_reject`).** Rejected rows are
written to `cand_rejected.json` with a positive reason. Nothing is dropped silently.

| Signal | Example | Decision |
|---|---|---|
| Facility word: community center, clubhouse, leasing office, student center, services, resources, department | Gardens Community Center, University Apartments Community Center - 3198, Disability Resources, Memorial Student Center | `support_facility`, rejected |
| Adjective, then only generic words, then a housing noun; or "subdivision"; or ends "in <city>" | "Top student apartment in college station", "Quiet setteled subdivision…" | `single_unit`, rejected. "Great Oak Apartments" survives because "Oak" is a name |
| Locator wording: apartment finders, locators, search | Aggieland Apartment Finders | `property_manager`, rejected |
| Legal suffix (Ltd, LP, LLC, Inc) **and** a suite address | Lexington Court Phase II Ltd, 4500 Carter Creek Pkwy Ste 101 | `owner_entity`, rejected. A suffix alone is not enough: "Stratford Arms LP" is a real complex |

**What the automatic pass cannot decide goes in `data/<campus>/resolutions.json`.**
`apply_resolutions.py` applies it after `select_roster.py`. Status codes:

- `KEEP`: a real community. Can set a canonical name, the website, a floor-plans URL, the
  manager, property and leasing-office addresses.
- `KEEP_UNIT_SOURCE`: a real community whose only source is one unit listing from a local
  broker or a manager portal.
- `ALIAS_TO`: the row is another roster building. Its names and URLs merge into that
  building.
- `REVIEW`: plausible but not verified. Never auto-merged. Not published until reviewed.
- Any KEEP / REVIEW / ADD row may also carry `"publish_hold": "<why>"`: a real building kept in the data and
  refreshed, but not published until there is something to show (no rent and no layouts after every pass).
  NEW_CAMPUS_RUNBOOK "Hold, don't drop".
- `REJECT_PROPERTY_ROW`: not a rentable community. Needs a reason.

A `website_url` set here is **locked**. The crawler will not swap it for another URL that
"names the building", and will not fall back to discovery URLs.

**Search order when a building has no site** (each step found something on A&M):

1. **Exact address, not the name.** An address search exposes renames. Aspen Heights at
   3055 Holleman Dr S is now The Heights, confirmed by the operator's acquisition notice.
2. **Manager's property index.** A dead brand domain does not mean the building closed.
   31Thirty's own domain is dead; Original Management has a page for it.
3. **Property-specific leasing portals** (`<name>.managebuilding.com`, `<manager>.appfolio.com`
   listings). These count as first-party when the portal shows the building's name or
   address. Examples: AgTech Gardens on Buildium, Pearl on Original Management's AppFolio.
4. **Local brokers for condos.** Bell Properties, Longitude BCS, Boardwalk Homes. Keep the
   community and attach the unit listing to it. Never make a unit its own building.
5. **Directory ad headlines hide a parent complex.** The "Top student apartment" ad on
   aggiesearch says Woodlands in its text, so it becomes an alias of Woodlands.
6. **Office address and homes address differ.** Midtown's leasing office is 1612 Holleman
   #F and the townhomes are at 1600. Store both. The Penny's second row was its leasing
   office at 1025 University Dr #106.
7. **Government records** (housing vouchers, state housing agency, campus facilities
   directory) prove identity and type, not current leasing. Pearl/The Atrium are grouped
   in a voucher packet. That is not proof they are one building, so it stays `REVIEW`.

**Listing work feeds discovery back (2026-11-18).** Reading listing portals exposed more
identity facts. Record them in `resolutions.json` the same way:

- A "building" whose address is a suite and whose site is a portal listing many unrelated
  addresses is a property manager (361RENT, 979rent). Reject it.
- A roster address with `Ste` that matches the manager's office (Cedar Creek, 1000 University
  Dr E Ste 808) is not the building's address. Mark `REVIEW`.
- An Entrata portal page's title can carry the old name (The Doce's portal is still titled
  "The London"). That confirms a rename.
- Two buildings sharing one site (Sundance & Sausalito, Midtown & Fox Meadows) each have
  their own floor-plans page. Store each one's `floorplans_url`; never point both at one page.

**Never reject for a missing website.** Cayman Crossing, A&M Courtyard and Aggie Manor
exist and stay `KEEP` with no URL. A national listing site (Compass, apartments.com) is
a discovery clue, never the stored source.

**Wrong-site traps the crawler now handles** (`enrich_site.py`):

- **Redirect to a sister brand.** Redpoint's Google URL redirects to Retreat, whose pages
  link to redpoint-collegestation.com. The crawler now also follows links on the page's
  canonical and `og:url` hosts.
- **Plans on a leasing subdomain.** Eastmark's plans are on `entrata.<domain>`. Set
  `floorplans_url` in resolutions.
- **Global navigation.** Yugo's nav linked "Rooms" to the UAE pages. A path that says
  floor-plans/availability/rates now ranks above a loose text match, and the usual paths
  are probed directly.
- **Dead or parked seed.** Every other known URL is tried before marking `no_website`.

### 5a-3. Not a rental, too small, or out of area (ASU / UCF / OSU, 2026-12-14/15)

Check these at the roster stage, before anyone prices the building. All 16 of these were found only after three
pricing passes had been spent on them:

| Signal | Examples | Decision |
|---|---|---|
| Condo HOA site only: owner sign-in, board, dues, documents; no leasing | Villagio at Tempe, Scene One, University Shadows, Chatham Village | REJECT (owners lease one by one) |
| Units for sale, sold out, a for-sale tower | 250 Rio, The Flats at Kramer Place | REJECT. Not a whole-building investment sale: Decco 121's units were still rentals |
| Closing or demolished, or replaced by a new project | Ohio Stater (closing for redevelopment), The Place at Alafaya | REJECT |
| Now a university hall | The Point on Lane (OSU) | REJECT |
| Subsidized, income-restricted or special-population housing | Broadway Apartments (Tempe, mobility-impaired adults) | REJECT |
| A manager's office, not a building | Clintonville Apartments (3478 N High St) | REJECT |
| Outside the student area on the parcel record | Copper Rock (Scottsdale, 4-5 mi) | REJECT |
| Address with no parcel | 121 Townhomes | REJECT |
| Individually owned townhomes or condos with no manager, small | Kenneth Place (9), Joshua Square (24) | REJECT; large ones (Papago Park Village, 216) are held instead |
| Plex under ~5 units | Amerine | REJECT (OSU's discovery already rejects "house-scale" rows) |

**Unit counts and managers from parcel records.** The county assessor or auditor record gives the owner (often an LLC
"c/o" a manager), the mailing address, the use code and the unit count. Maricopa's assessor site is behind
Cloudflare, but the county's public ArcGIS parcel layer answers plain HTTP. Franklin County (OSU) has no parcel for
some addresses. When the owner is a person, record "individual owner" only, never the name or mailing address.
`units_est` from the footprint is rough (121 Townhomes showed 1,516): don't drop on it alone.

### 5b. Coverage checks

Run after the first merge:

1. **Per-source overlap.** If one source contributes many buildings no other source has,
   it is reaching a segment the others miss. Look for a second source of that kind.
2. **Miss diagnosis.** Every building known from any ground truth (old roster, a student's
   list, Reddit names) that the merge lacks gets a reason and a rule. UT's reasons:

| Miss | Reason | Rule added |
|---|---|---|
| Windtree, Treehouse | Spelling with/without space | Compare names with spaces removed |
| Dobie Twenty21 | Google type `shopping_mall` | Keep non-residential types that a student-housing text query returned |
| Delphi, Marian, Park Place | Condos named on realtor pages without an address | `resolve_addresses.py` |
| Uptown Realty's 32 condos | Realtor office not typed as agency in Places | Take realtor offices from Overture as well |
| Salado Place cluster | Over-merge on one-word subset | One-word names need a near-exact match |
| Palmetto Condominiums | No Google listing and no realtor page found | Still missed. Needs homes.com/redfin condo pages or county appraisal data |
| Gateway Apartments | University-owned family housing, 3 km out, not typed residential | Still missed. Add the university housing site as a source |
| 12 buildings 5–40 km out | Outside every named neighborhood | Out of scope by design; arrive only via Reddit or submissions |

3. **Stop** when a full extra pass (one more realtor site search, one more Reddit query
   set) adds fewer than 2% new in-scope buildings.
4. **150 floor.** If tiers A+B hold fewer than 150 verified buildings (section 5a), widen
   neighborhood radii by 25% and re-run Sources 1 and 3 before lowering the bar. A small
   campus that truly has fewer is acceptable only with the per-source counts as evidence.
   The floor is a reason to look harder. It is never a reason to keep an unverified name.

### 5c. Reference-list completeness (UT scrape misses, 2026-11-25)

A one-shot campus run is not done when the top 150 look full. It is done when every name on a reference list is either on the roster or written down with a cause. `aggregator/campus_completeness.py` compares the roster with that list and exits non-zero while names are missing. `aggregator/include_pinned.py` puts locked pins and `ADD` resolutions back into the enrich set after the rank cut.

Collect the reference list from all of these. None of them is optional:

1. Google Places grid (`discover_places.py`) and Overture footprints (`discover_overture.py`).
2. The university off-campus housing list (`discover_rcp.py`, or `discover_ocp.py` after a person saves the directory in their own browser). Names and addresses only. Never scrape rent from the directory.
3. Property-manager portfolios (`discover_pm_sites.py`), including a condo landlord's `/communities/` index. One row per community URL.
4. Aggregators (Apartments.com, Zillow, Rentable, RentCollegePads) as a lead list only. `common.is_ils` still blocks them as a rent source.
5. An existing catalog: last year's scrape, an RMR export, or `properties_config.json`. For UT that file is the synced pin list.

Causes below are the UT buildings Rebuild's top-150 roster did not already name, plus the extractor gaps that made a present building data-poor. The rule is what the next campus must do. `aggregator/miss_causes.py` assigns the cause from the backend and URL.

| Cause | What went missing | Rule |
|---|---|---|
| `condo_unit_landlord` | Uptown Realty condos (Escala, Treehouse, Pecan Square, Landmark Square, Greenwood, Wedgewood, Robbins Place, both Lantern Lane units, Littlefield, Galileo, San Pedro Flats, Tom Green, Park Place, Gables, Speedway, 3000 Guadalupe, Palmetto, Delphi, Windtree, Nueces Corner, and the ones matched by alias such as Vanderbilt, Waterford, Croix, Parapet) | Crawl the portfolio index. Lock each community URL. Do not require a Google place per condo. |
| `ranked_below_cut` | Sondery, Oak Grove, Marian, Troubadour, Presidium Tech Ridge, Promontory Point, Keystone, Preserve at Wells Branch, Oaks at Chisholm, Redpoint San Marcos, Estates and Village at East Riverside, Elan East, Haus 535, and similar low-review buildings | Top-N is not the roster. Pins and `ADD` are unioned in after the cut. |
| `entrata_bot_wall` | Quarters houses when the portal URL was stale, Point North, The Waller, Twenty Two15, Icon | Pin `/<city>/<slug>/student/` or `entrata.<site>`. Do not freeze `text_plan_list` when the status is `blocked_bot_wall`. Rescue with a price mode. |
| `rentcafe_bot_wall` | High Point, Hillside Creek, Duval Villas, Ballpark East | Pin `rentcafe_ysi` or `rentcafe_inline`. Saved `html_files` are banned on a production refresh. |
| `manager_portal_filter` | Avon, Penthouse, VEER, Leon Place, Preservation Square | Pin `address_match`, `listings_url`, and `fallback_range`. A geo guess does not replace that list. |
| `university_or_coop_table` | Dobie Twenty21, East Campus Graduate, Gateway, Laurel House | Route the university housing host to the table parser. Co-op rates are one shared URL plus `params.house`. |
| `layouts_only` | Town Lake (three FML names), Tower View until EQ's AppFolio listed 926 E Dean Keeton (2026-12-18), and any `no_public_pricing` pin | Keep the placeholder row and `params.reason`. Do not invent a rent. A national listing site is not the rent source. |
| `shared_feed_filter` | The Block 23, and any ACC sister the auto location filter drops | Pin every `location_filter`. Fetch the feed once per `source_id`. |
| `repli360_feed_shorter` | Marq on Burnet | Locked `repli360` stays on the DOM parser. The feed is the fallback when the DOM run is blocked, because the feed dedupes tabs and returns fewer rows. |
| `directory_lead_only` | West Campus Elloras | The directory name is a lead. Rent comes from the manager page, or an explicit unpriced pin. |
| `leaseleads_markup` | Villas on Guadalupe, 21 Pearl, Axis West Campus, Signature 1909 | Fingerprint `data-ll-floor-plan-lease-terms`. The synced `villas_wp` parser (FML_Data `a953774`) reads `[data-ll-floor-plan-card]` in the browser. Do not replace it with a partial HTTP read of the same JSON. |
| `per_room_type` | Yugo Rio, Corner, Nueces, Waterloo | Fingerprint `product-tile`. Pin `gtm_name`. Do not let `text_plan_list` win. |
| `query_string_matters` | Noble 2500 `?_lease_term=fall` | A locked URL keeps its query string. |
| `name_collision` | the four Quarters houses, the three Town Lake names (1883 Cameron vs Montgomery until the operator merged them, 2026-12-18) | Do not alias distinct pins because they share a leasing office. |

`data/ut_austin/added_buildings.json` is the current UT set of reference names that `out/buildings.json` does not already contain. `listing_config.json` locks all 145 FML sources (`"locked": true`). Detection may add a building. It may not replace a locked backend, URL, or params.

A&M is the second reference and it is richer than a Places-only cut for concrete reasons: `campuses/texas_am.json` sets `neighbor_cities` (Bryan), a wider `pm_radius_m`, `ocp_base` (aggiesearch) and `extra_pm_sites`; `resolutions.json` locks websites and floor-plan URLs after a person checked buildings that had no site; bot-walled communities have hand-saved rescues under `data/texas_am/rescues/`; the frozen adapters include RentCafe, JSON-LD, and Gogetter, not only page text. Copy that shape for a new campus: directory plus PM portfolios plus locked URLs plus rescues, then the rank cut.

<!-- VERBAL NUANCE: -->

## 6. Run order

```
python3 discover_rcp.py <campus>          # lead list only (names/addresses/coords); or discover_ocp.py after the Chrome collection
python3 discover_places.py <campus>
python3 discover_overture.py <campus>
python3 discover_pm_sites.py <campus>
python3 resolve_addresses.py <campus>
node reddit_fetch.js <out> <subs> "<queries>" 120     # user logs in once
python3 discover_reddit.py <campus>
python3 merge_candidates.py <campus>
python3 select_roster.py <campus>         # -> roster_final.json / .csv
python3 apply_resolutions.py <campus> roster_final.json
python3 include_pinned.py <campus>        # ADD / locked pins survive the top-N cut
python3 campus_completeness.py <campus> --reference <reference.json>
```

Outputs per campus are in `data/<campus>/`. Every network response is cached, so re-runs
cost nothing.

<!-- VERBAL NUANCE: -->

---

# Part 2. Enrichment

_Playbook 2: Get the facts for each building_

Input: `roster_final.json` from Playbook 1. Output: per building an exact location, aliases,
website and platform, amenities with evidence, floor plans and rent, photos. Reviews and
student rent reports are out of scope.

Findings marked CONFIRMED cite the UT build in `~/FML_scraper` (file or commit) or a test run
in this repo. INFERRED means it follows from the evidence but was not directly verified.
Measured results are in `docs/RESULTS.md`.

## Known gaps / open questions

- Photos (section 5) were done once by hand with the scripts in `reference/photo_pass/`. They
  are not wired into `run_campus.sh`, and the visual check was done by the agent looking at
  contact sheets, not by a scripted vision call.
- Website resolution (section 2) has one scripted step, `resolve_website.py` (domain probe).
  The search step and the "follow the link on a manager or listing page" step are still
  manual. The probe alone confirms about half of the sites that exist.
- The publish gate (section 6) is specified here and not yet enforced by `build_json.py`.
- Listings come from the building's own site (platform feed adapters) or its local realtor /
  property-manager firm's page, never from an aggregator or campus directory (RentCollegePads,
  CoStar, Zillow, Zumper; `common.is_ils`). The LLM read is a last resort.
- Hand-verified coordinates in the UT data are mostly rounded to 4 decimals (~11 m), so the
  coordinate test cannot separate methods finer than about 20 m.
- "Absent" is only knowable from an explicit yes/no checklist. Without one, everything not
  found is unknown.

<!-- VERBAL NUANCE: -->

## Target schema (per building)

`canonical_name, aliases[], address, lat, lng, coord_method, coord_review, google_place_id,
property_type (apartment | student_housing | condo | co_op | dorm), area (neighborhood),
dist_campus_m, units_est, floors_est, website_url, website_class, website_status,
website_checked_at, management_company, site_platform[],
photos[{src, kind, caption, source_url, source_type}], source_urls[],
amenities{term: {status, evidence, evidence_type, source_url}},
units[{name, beds, baths, sqft, price_min, price_max, rent_basis, availability, concession,
layout_image_url, source_url, source_type}], publish_status, publish_reason`.

`photos[]` holds property photos only. Floor-plan and layout images live on the unit rows
(`layout_image_url`) and are never counted as photos (section 5).

Every value carries where it came from. Aliases and prices also need a first-seen and
last-seen date once the pipeline runs on a schedule.

<!-- VERBAL NUANCE: -->

## 1. Coordinates (the part that is easiest to get wrong)

**Problem (CONFIRMED, `rentright_buildings/places/manual_overrides.json`, `qc_report.md`).**
Property sites, aggregators and plain geocoders pin the street-address centroid or the
wrong place entirely. UT examples:

- "Buena Vista Condominiums" matched "Buena Vista at Riata", 15 km away.
- "Pecan Walks" matched a greenbelt.
- "Texan & Vintage West Campus" got the address and pin of Crest at Pearl.
- "Hyde Park Court", "2400 Nueces", "Duval Villas" matched a street or an empty shell.
- "The Block" is one Google place for eight buildings; the leasing office is not the building.
- `walk_to_campus.py` notes that Google matches were wrong for Park Place and Duval Villas,
  so walking distance was computed from a separate hand-curated `property_coords.csv`.

The user's fix was to right-click the actual building in Google Maps and copy the point to
five or more decimals.

**Method that replaces most of the manual work (CONFIRMED by test, `aggregator/geo.py`).**

1. Geocode the street address against Overture's `address` layer (US National Address
   Database points, public domain). On the hard UT cases this landed 0.3 m from the
   hand-verified pin for Texan & Vintage (904 W 22 1/2 St) and 6 m for Buena Vista.
2. Find the Overture building outline that contains that point (or the nearest one within
   reach). Store the outline's center as `lat, lng`.
   `coord_method = nad_address+footprint_centroid`.
3. If the address is not in NAD, use the Google pin only to pick the outline and still store
   the outline's center. `coord_method = places_pin+footprint_centroid`.
4. Set `coord_review = true` when the NAD point and the Google pin disagree by more than
   60 m, or no outline is found. Settle them with `aggregator/pin_check.py` (below), never by
   leaving the building without a pin or shipping it as is.
5. Never ship `pin_unverified` as final.

**Settling `coord_review` pins (`aggregator/pin_check.py`, 2026-12-17).** The first 12 new
campuses had 245 flagged pins (ASU 65, UF 65, FIU 43, UCF 38, Purdue 16, MSU 10, OSU 7, NYU 1).
They were almost never a wrong building; they were one of:

- **A big complex.** The address point is the entrance or the leasing office and the buildings
  sit a block deep, so NAD, Google and Census land 60-300 m apart on the same property
  (most of Gainesville and suburban Orlando).
- **A wrong street address in our data.** The leasing office's address, a sister building's, or
  an old number: Flats II (OSU) had 250 Vine St, the Flats on Vine office, for 250 Brodbelt Ln;
  Hudson at East (UCF) 12518 for 12530 Innovation East Dr; The W (Purdue) 2500 for 2550
  Commonside Way; Valencia Isle (UCF) the 898 leasing office for the 946 property address.
- **A geocoder hit on the wrong place.** Census put 7000 SW 91st St, Gainesville in a 2200-block
  subdivision 4.8 km north; a new street (Commonside Way, Innovation East Dr) is in no geocoder
  yet and the pin fell in a field 650 m away.

`python3 aggregator/pin_check.py <slug>` gathers, for each flagged building, the roster pin, the
Google pin (vote only, never stored), the US Census geocoder point and an OpenStreetMap feature
carrying the building's name (bulk Overpass query in 3x3 tiles; one big query or one query per
building gets 502/504s). Rules, first match wins:

1. `two_sources_agree`: two of roster/Google/Census within 60 m. Store the public-domain point of
   the pair. Census is used only here, confirmed by a second source: on its own it interpolates
   along the street (see below).
2. `osm_named_building`: an OSM building or residential area with the name; store the public
   source within 60 m of it, else the OSM point (ODbL, attribution on the map).
3. `spread_complex`: every source within 300 m of the others, or the roster pin and Google
   within 200 m of each other with Census far off: keep the roster pin, it is on the property.
   A lone far Census point is Census interpolating (1600 E La Jolla for 1600 W, Tempe, 4.7 km);
   this second test settled 18 of the 27 left on 12-17.
4. `needs_web`: anything else, listed in `data/<slug>/pin_check.md`. Search the web for the
   property's address (listing sites disagree: prefer the one most sites give, and tell the
   leasing office from the property), geocode the corrected address, and look at the point on
   openstreetmap.org in Claude in Chrome (`?mlat=..&mlon=..#map=17/..`): it must sit on the
   buildings or, for a new build, on the new street. Add it to `coord_overrides.json` by hand:
   `{"lat", "lng", "method": "web_verified", "address": "<if corrected>", "why": "<what was wrong, source URL>"}`.
   Things the map shows that geocoders miss: house numbers on every building of a complex
   (Bivens Cove, Gainesville: all "3301" while Census/OSM put the address on the 13th St
   frontage, another complex); a property renamed since our source (15000 SW 104th St, Miami is
   "The Broadwater" on OSM, sold as Lago Paradiso in 2021). Several entries: screenshot each
   point with `browser_batch` (navigate + wait + screenshot), one call for four of them.

`--reuse` decides again from the last `private/pin_check.json` with no network (after editing
rules or adding hand entries). Run campuses in parallel (one process each): they share no
files, and a campus with nothing flagged exits at once. An OSM tile that fails on every endpoint
is logged and skipped; the other votes still run.

`--apply` writes rules 1-3 into `coord_overrides.json` (with `method` and `why`) and patches
`out/buildings.json`; `select_roster` keeps every override on a rebuild, with its own `method`
and, when given, its corrected `address`. Hand entries are never overwritten. Census and OSM
answers are cached in `data/<slug>/cache/`; the Google pins stay in `private/pin_check.json`.

Why this is also the right legal choice: Google's Places terms allow storing `place_id`
forever, lat/lng for 30 days, and nothing else. Outline centers and NAD points are openly
licensed and can be kept.

Address normalization that mattered: "West 28th Street" = "W 28 St"; "22 1/2" and "22nd
Half" are the same; a trailing "Austin TX 78705" without a comma must be cut at the street
type; unit numbers are dropped.

Do not use the US Census geocoder on its own. It interpolates along the street and reproduces
the original problem. `pin_check.py` uses it only as a vote that a second source must confirm.

Multi-building complexes: pin each residential building, not the leasing office. When one
Google listing covers several buildings, take each building's own address from the
operator's site and geocode each separately.

<!-- VERBAL NUANCE: -->

## 2. Website resolution and platform fingerprint (`enrich_site.py`)

The website is the door to everything else (amenities, rents, photos). A wrong or missing
website silently empties the rest of the record, so this step gets its own ladder, its own
check, and its own status fields.

### 2a. What counts as the website

Set `website_class` on every building:

| Class | Meaning | Allowed as `website_url` |
|---|---|---|
| `own_site` | A domain for this one property (or for two or three sister properties run together) | Yes |
| `operator_page` | This building's own page on its operator's or manager's site | Yes |
| `official_org_page` | The owning institution's page for the building (a university housing department page for a hall it runs) | Yes |
| `portal` | A hosted leasing or resident portal on the property's own subdomain | Yes, when nothing better exists |
| `listing_page` | The building's page on a listing site or a campus off-campus directory | No. Never stored, never crawled, never read for data (`common.is_ils`) |
| `generic_page` | A manager, realtor or owners' association home page or search page that does not name the building | No |
| `none` | Nothing found after the full ladder | Leave null |

Rules:

- A campus off-campus directory is a listing site even when it sits on the university's own
  domain. It is run by a listing company. Never store it as the website. The university's
  housing department page for a building the university runs is a different thing and is fine.
- Never judge a URL by its root domain alone. Ten buildings on one root can be ten good
  operator pages, one directory, or one realtor search page pasted ten times.
- Strip tracking query strings before storing.

### 2b. Finding it: run every rung, stop at the first verified hit

CONFIRMED by test (second-campus pass, 2026-11-16). The first attempt used one web search per
building ("name + city") and reported "no official site" for buildings whose site loads with a
plain request on the obvious domain.

1. **Google `websiteUri`** and the landlord website a source supplied, if present. Aggregator and directory URLs are dropped before this step. Both go through the
   check in 2c like any other candidate. Google's value is right for purpose-built student
   housing and wrong for most condos (CONFIRMED in test: Croix pointed to its manager's home
   page, Orange Tree to its owners' association).
2. **Domain probe** (`resolve_website.py`). Build the name slug (drop "the", drop type words
   such as apartments, condos, townhomes) and request the common shapes: `<slug>.com`,
   `<slug>apartments.com`, `<slug>apts.com`, `live<slug>.com`, `liveat<slug>.com`,
   `liveat<slug><city>.com`, `<slug>living.com`, `<slug><city>.com`, `<slug>townhomes.com`,
   `.net` variants, and hosted portals that answer "unknown account" for a wrong name
   (`<slug>.managebuilding.com`). Measured on 108 buildings whose site was already known: 49
   confirmed on the same domain, 10 more returned as leads, 5 confirmed on a different domain
   that was also the right building, 0 confirmed on a wrong building. It resolved 4 of 29
   buildings the search step had given up on. It is cheap and precise; it is not complete.
3. **Search, done properly.** One query is not a search.
   - Use the city in the building's **address**, not the campus city. Properties across a
     city line are common and a query with the wrong city returns only listing sites.
   - Query with the street address and with the phone number as well as the name.
   - Exclude listing-site domains from the results, or the first page is nothing else.
   - Read the result URLs. Do not accept a summary that says no official site exists.
4. **Follow the link out.** A manager's property page, a listing page, and a third-party
   leasing page usually carry a "visit website" link or a `communityWebsiteUrl`-style field
   in the page source. An email address on any page (`leasing@<domain>`) names the domain.
5. **Portfolio sites.** If the seed is a multi-building site, follow the link whose text is
   the building's name; prefer any known URL whose path names the building. For condos, read
   every page that names the building and union the results.
6. Only after all five rungs fail set `website_class = none`.
7. **Buildings priced from a manager's portfolio feed** (AppFolio, a realtor IDX feed) never had rungs 1-5 run for
   them: their rent came in without a website. Run the ladder on every one of them before calling it `none`
   (2026-12-17: 114 live profiles on 12 campuses had no website; 8 had one, found by the probe, the manager's sitemap
   or a search; the rest were small portfolio buildings and condos, legitimately none).
8. **Stripping a URL resets the status.** When a stored URL is removed as a listing site (`is_ils`), set
   `site_status`/`website_status` to `no_website` in the same step. UF kept `site_status: ok` with no URL on 25
   buildings after its condo-locator URLs were removed (2026-12-15), which hid them from every later website pass.


### 2c. Checking that the page is this building

A candidate is accepted when the page shows the building's **street address**, or its
**name and its city** on a page that is clearly about housing. Record which. Otherwise it is
a lead for a person, not a result.

Traps seen in test, each with its rule:

| Trap | Rule |
|---|---|
| Same name, different town (a national brand or a common name) | Name alone never confirms. Require the address or the city |
| Lapsed domain now selling something else, a gambling page, or a throwaway TLD copy of the name | Fetch every stored URL and read the title and text. Unrelated content means clear the field. A stored URL is a claim, not a fact |
| Domain marketplace or parked page | Reject when the final URL lands on a domain seller or the page offers the domain for sale |
| Hosts that answer every subdomain the same way (a bot challenge for any name) | No signal. Do not probe them |
| Property page on a manager's site that later returns 404 | Re-check on every run. Store `website_status` (ok, redirected, blocked, dead, unrelated) and `website_checked_at` |
| A page that redirects to a new path | Store the final URL |
| One site for two sister properties | Keep the shared home page as the website for both, and find each property's own sub-page for photos, plans and amenities. Do not copy one property's content onto the other unless the site says it is shared |
| The old-name domain shows a new brand | This is a rebrand. The entry is a duplicate of the new name: merge and keep the old name as an alias (Playbook 1 section 3) |
| The "building" site is a locator or referral service | The entry is not a building. Drop it (section 6) |
| The site is for an office or retail centre with the same name | Not housing. Drop it |

After the pass, list every `website_url` used by more than one building. Each group is one of:
sister properties (fine), a rebrand duplicate (merge), or a generic page (clear it).

### 2d. Fetching

Plain HTTP first; headless Playwright when the page is client-rendered or Cloudflare-fronted
(many pass in headless Chromium); a real browser session for the ones that still block. A
403 with a "just a moment" page is a bot challenge, not a missing site: the site exists and
loads in a normal browser. Image and media hosts usually stay open even when the page itself
is challenged, so image URLs read in the browser can be downloaded by script afterwards.

Reading a page inside the user's browser: have the page script put its result in
`window.name`, then navigate the same tab to a localhost receiver that writes it to disk
(`reference/photo_pass/recv_window_name.py`). Browser tools cut long output and withhold text
that looks like a query string, so do not try to read results back through the tool.

Do not solve CAPTCHAs. Queue those sites and ask the user to save the page HTML into
`raw/<slug>/`.

### 2e. Platform fingerprint and page discovery

> Floor-plan images depend on this step: save the floor-plans page, every per-plan page from `sitemap_index.xml`, and keep `<noscript>`/`<picture>`/JSON-LD intact. See §4x A1-A4.

- Fingerprint the leasing platform from page source: Entrata, RentCafe/Yardi, RealPage,
  SightMap, AppFolio, Jonah, Knock, G5, LeaseLeads, Buildium, Rentvine, ShowMojo, plus the
  site builder. Twenty-two UT test sites: Entrata 13, WordPress 11, AppFolio 4, Duda 4,
  RentCafe 3.
- Check that the site is the right property: same-name properties in other parts of town
  are common (Elan 24 vs Elan East).

Page discovery order (CONFIRMED, UT commit history and `amenities/pipeline/common.py`):

1. Navigation links whose text or path says amenities, floor plans, gallery, photos,
   photo gallery, media, tour. Small sites use `/gallery`, `/photos`, `/photogallery`,
   `/Gallery.aspx`. Always open the gallery page: the home page often shows one stock hero
   image while the gallery holds twenty real ones.
2. **Sibling-path rule.** Entrata-style sites hang `/amenities/` one path segment above the
   seed's `/student/` or `/conventional/` path. `{seed}/amenities/` silently redirects to
   the floor-plans page, so also try the parent path. Nine UT buildings had empty amenities
   until this was fixed.
3. One floor-plan detail page. In-unit appliance lists (dishwasher, microwave) usually live
   one click below the floor-plans list.
4. Some sites have no amenities page at all (UT: Icon). Photo-tour captions are then the
   only source.

Archive every raw page under `data/<campus>/raw/<slug>/`. Everything downstream re-extracts
from disk.

<!-- VERBAL NUANCE: -->

### 2f. Management company (`management_fill.py`)

`management_company` is filled from evidence the build already holds, strongest first, and every value keeps its
evidence and `source_url` (`data/_orchestration/management_finds_<date>.json`):

1. **AppFolio portfolio:** the rent pin's host is `<sub>.appfolio.com`. On any listing detail page of that portfolio
   the line just before the phone number under "Contact Us" is the company ("Vellum Living, LLC"). The text uses
   non-breaking spaces: normalise whitespace before matching. One request per portfolio.
2. **Operator domain:** the website, or a link on the building's saved pages, is on a known operator's domain
   (Greystar, American Campus, Asset Living, Bozzuto, Equity, AvalonBay, Mark-Taylor ...; `OPERATORS` in the script),
   or on a domain where 3+ buildings already agree on one manager.
3. **"Managed by" text** on the saved pages, kept only when the name reads like a company (Management, Properties,
   Realty, LLC, Group, Living ...).

A portfolio contact that is the building itself ("Fernwood Trail Apartments") or an owner LLC ("... Apartment
Investors LLC") is not a manager: leave it empty. Never overwrite a filled value.

**Condos usually do have a manager, often one company for a whole cluster** (Elijah, 2026-12-17). Two kinds count:
- an association manager that runs many complexes' HOAs (G&B Management at UT West Campus; FirstService, Castle Group
  in Miami);
- a leasing firm that rents most of a complex's units (512 Realty at UT, KNR at UF).

Record which kind (`association` / `leasing` / `both`). A condo takes only the portfolio-feed and "managed by" tiers,
never a domain guess. The rest is a search job, worked by cluster:
1. find one complex's manager;
2. open that company's own list of communities;
3. check every other condo target against it.

Sources: the association's site, the company's community list, state records naming a management company (a lawyer or
a person as registered agent does not count), a brokerage building page naming the management office. Brief:
`data/_orchestration/condo_mgmt/BRIEF.md`. KNR's AppFolio feed alone named the manager of 63 UF condos. `--apply` writes `out/buildings.json` and the roster's `manager` (so `build_json` keeps it). Roster rows
are keyed by `enrich_site.slugify(canonical_name)`, not by objectID.

Next tiers when these run out (not scripted yet): the footer of the building's own site, the resident-portal host, the
county parcel record (owner and mailing address, runbook Stage 2b pass 3), and one search
`"<name>" <city> "managed by"` for the largest buildings only. First run (2026-12-17): 387 of 1,727 empty filled
(AppFolio 117, operator domain 196, learned domain 9, "managed by" 65).

## 3. Amenities (`enrich_amenities.py`)

Fixed vocabulary: 77 terms in 8 groups (`aggregator/assets/taxonomy.json`), each assigned
to a layer (apartment, community, premium) in `scoring_weights.json`. Never invent a term.

**Three states, never two (CONFIRMED, `amenities/README.md`).** A property site says what it
has. It never says "no sauna". Record present, select-units, optional, and leave everything
else unknown. Absent is recorded only from an explicit yes/no checklist (at UT, HousingScout
`li.yes` / `li.no` for 45 buildings). Air conditioning showed up at 12% of UT buildings
because nobody advertises it. That is a marketing artifact, not absence.

Extraction runs two passes and unions them:

- **A. Lists.** Collect list items, card headings, figure captions, `span.caption`, image
  alt text. Normalize and look up in `alias_map.json` (1,954 strings hand-mapped during the
  UT build, including which strings are not amenities). `evidence_type = stated`.
- **B. Liberal read.** Give an LLM the page prose plus captions and the vocabulary. It must
  return a verbatim quote for each term. A quote that is not on the page is discarded, which
  blocks invented amenities. `evidence_type` is `stated`, `implied_text` or `seen_photo`.

Rules the reader must follow (CONFIRMED, Rambler worked example, 2026-08-17):

- Gym equipment lists (treadmills, TRX, plyo boxes) roll up to Fitness Center. Furniture
  lists roll up to Furnished Units. Navigation and footer text is not an amenity. Of 58
  strings harvested from Rambler, 11 were gym equipment and 20 were furniture or page chrome.
- Implied amenities count when the text supports them: a published pet fee means Pets
  Allowed; "available for a fee" parking is On-Site Parking with status optional; an on-site
  café with a resident discount is Coffee Bar; "pet spa" is Pet Spa/Grooming; a 17th-floor
  lounge is VIP/Sky Lounge.
- "Select units" and "for an additional fee" change the status, not the term.
- Nearby businesses and neighborhood attractions are not building amenities.

Sources of amenity text, in order: the amenities page(s); home page; floor-plan detail
page; gallery captions; realtor description prose
(Uptown Realty's 33 UT buildings state amenities only in a prose Description).

**Small and rare amenities to look for by name:** pool, rooftop pool, hot tub, sauna, cold
plunge, yoga studio, spin room, dance room, golf simulator, climbing wall, pet spa, dog
run, jumbo screen, sky lounge, study rooms, package lockers, EV charging.

**Size as a prior.** A large building with many listed units almost always has a long
amenity list. Use the unit estimate to decide how hard to look (gallery, tour, Google
photos). It never sets a value: no evidence means unknown.

**Photos as amenity evidence.** Captions and alt text are read now. Once section 5 has
collected and checked a building's photos, the same images can be shown to a vision model
with the vocabulary (`evidence_type = seen_photo`, the image URL as evidence). Do this for
buildings with 40+ estimated units and fewer than 15 amenities.

<!-- VERBAL NUANCE: -->

### 3a. Condos and buildings with no site: brokerage building pages (`realvista_amenities.py`)

A condo complex has no site of its own, so the reader above finds nothing and the profile ships with no amenities
(FIU: 167 of 326 on the first build). Use a local brokerage that keeps one page per building with the amenities its
MLS listings state, after reading its robots.txt and terms (R1.3). Miami: realvista.com `/building/<slug>/`, block
"Amenities ... According to listings in the building." Find the page by, in order:

1. the stored building link (`condo_pages.json` / `website_url`);
2. an active listing at the street address (sitemap, address in the URL), then its "in this building" link (never
   the first `/building/` link on the page: it can be a neighbour);
3. a guessed slug `<name>-<city>`.

A page from steps 2 or 3 is kept only when it names the street (number + street) or the building's name. Labels map to
the taxonomy by a fixed table in the script. Labels with no term are skipped, not invented: Maintenance, Security,
Trash, Playground, Picnic Area, Sidewalks, Cabana, Racquetball, Hobby Room. Output: `raw/<id>/amenities.json` in the
reader's format with `method: realvista_building`, plus the patched `out/amenities.json` and `n_amenities`. FIU
(2026-12-17): of 201 buildings with none, 78 filled; 26 had a page that listed no amenities; 97 had no page. Ten
checked by hand matched exactly.

Other campuses: find the local equivalent (a brokerage or MLS site with building pages) and write one adapter per
site with the same output format. When none exists, a rental's empty amenities usually mean `enrich_amenities` never
read its site: re-run it on those buildings first.

## 4. Listings and rent (`enrich_listings.py`, `reference/legacy_ut_scraper/`)

Order of preference per building:

1. **Platform JSON endpoint.** The UT scraper has one adapter per platform, 14 backends for
   112 properties: ACC API, Entrata, SightMap, RentCafe (`window.ysi`), Knock, RealPage,
   AppFolio listings, Jonah detail JSON, and static parsers. Prefer the structured endpoint
   the floor-plans page calls over parsing HTML. Capture each floor-plan variant as its own row.
   This step is wired in `aggregator/listing_adapters.py`: `detect()` finds the feed from
   markers in the crawled HTML and builds the adapter's parameters itself (no per-property
   config), then calls the legacy extractor. It runs before any LLM read.
2. **Liberal read.** Only when no adapter returned priced rows. Many realtor sites (Uptown Realty and similar) have no JSON or XML
   feed. Read the HTML loosely, and OCR screenshots when a price or plan exists only as an
   image. If a listing has no layout image, that is all the site has. Leave it null. Never
   guess a price; set `price_status = not_publicly_listed`.
3. **No third step.** There is no directory or aggregator fallback. If the building's own site and
   its local realtor's page show no price, the building is `not_publicly_listed` and its units
   stay empty. An aggregator's number is not a substitute (RentCollegePads at UT gave 255 rows
   for 47 buildings that the original scraper had read from Uptown Realty, Landmark sites and
   Quarters portals instead).

   **Local realtor / PM firms are first-party for this purpose.** Their per-building page is the
   seed (`merge_candidates` keeps it as `website`/`other_urls`; `discover_pm_sites.sitemap_pages`
   finds every page of a firm), and the firm's parser supplies rows: `uptown_realty`
   (`uptownrealtyaustin.com/communities/<slug>/`, static `ampti` cards), `westside_prose` +
   AppFolio portal, `duda_appfolio_feed`, `appfolio_smart`. Original scraper rows for the UT
   condos (Croix, Dos Rios, Littlefield, Orange Tree, Parapet, Treehouse, Vanderbilt,
   Waterford, Buena Vista) all came this way.

**Build phase vs weekly refresh (taken from FML_scraper, the most reliable UT system).**

| | Build: `enrich_listings.py` | Refresh: `refresh_listings.py` |
|---|---|---|
| When | New campus, new building, or a building that keeps failing | Every week |
| Reads | Crawled pages, `resolutions.json`, `rescues/` | `listing_config.json` only |
| Does | Detect the platform, try adapters, freeze the winner | Run the frozen adapter |
| LLM | Only with `--llm`, one building at a time | Never |
| Writes | `raw/<slug>/listings.json`, `listing_config.json` | `out/units_<date>.json`, `out/refresh_<date>.md` |

Order of attempts per building in the build phase. Each step runs only if the previous
found nothing:

1. Feed markers in the saved HTML (`detect()`), including the Entrata portal path rule below.
2. Network fingerprint (`fingerprint.js`, ported from FML_scraper): open the floor-plans
   page, record its JSON/XHR calls, and map them to an adapter (SightMap, Knock, ACC,
   wp-json Entrata, RealPage, G5).
3. Cloudflare ladder for browser adapters: headless, then headless with the persistent
   profile `~/.fml_dom_profile` (a clearance cookie survives between runs), then a visible
   browser. Interactive CAPTCHAs are never solved.
4. Hand-saved rescue `data/<campus>/rescues/<objectID>.json` (`{"source_url", "rows": [...]}`
   in the legacy row schema), the same idea as FML_scraper's `ingest_headed_rescues.py`.
5. Nothing found: the building is flagged `needs_case_by_case`. An LLM read happens only when
   someone runs `--llm` for it.

**Entrata portal path.** The plans are on `/<city>/<property-slug>/(student|conventional)/`,
not the marketing "Floor Plans" page. FML_scraper always pointed `entrata_pp` there. The
rule accepts a portal link only when its slug shares a word with the building name and
its path names the campus city or a `neighbor_cities` entry. Camber Villas: marketing page
0 rows, portal page 4 priced plans.

Refresh rules kept from FML_scraper `CLAUDE_WEEKLY.md`: no new extractors and no site
debugging during a refresh. A failure keeps an explicit stub row with its status. A
source shared by several buildings is fetched once. Big price or row-count moves are
listed for a person, not corrected.

Row schema is the legacy one, kept whole: `base_rent`, `total_price_with_mandatory_fees`,
`price_basis`, `concessions_raw/type/value`, `layout_image_url`, `price_image_url`,
`concessions_image_url`, plus `price_min/max`, `rent_basis`, `adapter`.

**Why the adapter step is mandatory (CONFIRMED, UT comparison 2026-11-16).** The first
rebuild skipped step 1 and read only page text with an LLM: 1,474 rows against the legacy
scraper's 2,396. The page-text read loses listings in four ways:

- The plans are not in the HTML. A widget loads them after the page opens (Repli360/RRAC,
  Knock, RentCafe, RealPage, SightMap, Yugo, Entrata). A plain fetch that returns a few
  hundred characters of menu text looks like a successful page.
- The plans are in a `<script>` JSON block or a JSON API (ACC lightning, wp-json Entrata,
  Jonah `jd-fp`, Duda collections, RealPage CMS proxy). Text extraction drops scripts.
- One plan has many rows: rate tiers, room types, each available unit. An LLM asked for
  floor plans returns one row per plan, and long pages are cut off.
- The wrong page is read: a loose link match picked Contact or a global Rooms page.

**Extractor catalog** (`detect()` in `listing_adapters.py`; add a row when a new platform shows
up). "Where the data really is" is the important column: it is often not the page a person
reads, and not the site's own domain.

| Marker in saved HTML / network | Adapter | Where the data really is | Nuance |
|---|---|---|---|
| `/api/lightning/floorplans/<id>` | `acc_lightning` | ACC JSON API | Multi-building feed (The Block) split by `LocationFilter`; a building with no own page is matched through a sister's feed only if its name also carries the community name |
| `{site}/wp-json/theme/entrata/v1/floor-plans` answers | `wp_entrata_json` | WordPress JSON | GMH variant at `/wp-json/gmh-student/floorplans/categories` (Torre) |
| `/<city>/<slug>/(student\|conventional)/` link, slug shares a word with the name, path names the campus city or a `neighbor_cities` entry | `entrata_pp` | Entrata portal page | Template leftovers link other properties' portals (Scandia → Indianapolis, `entrata.elaraflagstaff.com` on three A&M sites); the slug/city check rejects them |
| Entrata portal in an `<iframe>` | `entrata_pp` | iframe page | FML_scraper Noble 2500 |
| Only an Apply link to `<x>.prospectportal.com` or `entrata.<site>` | (Chrome, see below) | `https://<host>/Apartments/module/application_authentication/` links to `/<city>/<slug>/`; plans at `<base>student/` or `<base>conventional/` | Slugs are not guessable (`woodlands-apartments-721`). Portal hosts are almost always Cloudflare-protected |
| `CmsSiteManager/callback.aspx` | `realpage_cms_proxy` | RealPage WS via site proxy | |
| `sightmap.com/embed/<code>` | `sightmap` | SightMap API (embed page names it) | gzip. Since 2026-12 `floor_plans[].name` can be an object `{"name","provider_id"}`; the byte-copied extractor writes it into the label raw, and `convert()` strips it back to the name (found on ASU, also hit UT, A&M and UCF) |
| `app.repli360.com/admin/rrac-website-script/<token>` | `repli360_feed` | `POST app.repli360.com/admin/template-render` with `site_id` from the script | Off the property's domain, so it works when the site blocks headless browsers (Marq Uptown, 2026-11-17). The widget repeats each card under every bedroom tab: dedupe on (name, price, size); the old browser parser double-counted |
| `knockDoorway.init(...)`, `doorway-api.knockrentals.com/v1/property/<id>` | `knock_doorway` | Knock API | Needs the numeric property id from the network call, not the `community` id in `init()`. `detect()` passes the hex community id: resolve it with `doorway-api.knockrentals.com/v1/property/community/<hex>` → `property.id` (3 UCF sites fixed by hand, 2026-12-14). Units may carry no price |
| `jd-fp` | `jonah_detail_json` | detail-page JSON | |
| `ysi.floorplansList` | `rentcafe_inline` | JSON inside the page | Reads the crawler's saved copy first; RentCafe sites 403 plain requests. UCF 2026-12-14: `rentcafe_ysi` returned no_rows on 10 sites where `rentcafe_cards` on `/floorplans` priced all 10 (rows carry `base_rent`): try the cards before calling a RentCafe site unpriced |
| `a.show-inclusive-fee-button` | `rentcafe_inline` (fee buttons) | button attributes | Gives base, mandatory fees and total separately (FML_scraper Duval Villas) |
| `id="fp-container-<n>"` or `card-title` + `resource.rentcafe.com` | `rentcafe_inline` (cards) | server-rendered cards | 2026 RentCafe template (Dwell at 1600, 100 Park, Sundance/Sausalito). A card ends at its own "Schedule a Tour"; "Call for details" means no price |
| `"@type":"Offer"` JSON-LD with `itemOffered` | `jsonld_offers` | schema.org data in the page | Vendor-neutral; found on apts247 sites and all three ResMan sites, so ResMan needed no adapter |
| `cgsynergyapi…/api/community/<domain>` in network | `cg_synergy` | open JSON API keyed by site domain | Rev Northgate, The Tradition |
| `<x>.appfolio.com` | `appfolio_smart` | portal `markers` JSON | Match order: portal property filter by name → listing within 150 m of the building (markers carry lat/lng) → same street, number ±80. One address string misses complexes that span numbers (Richmond Ridge 3620 vs units 3628/3629). `$0` rents = unpriced |
| `SiteAlias` + `appfolio-listings` | `duda_appfolio_feed` | Duda collection | |
| `*.managebuilding.com` | `buildium_search` | ApartmentSearch Key/Value list | Whole-house rentals, priced per unit |
| `*.managebuilding.com/Resident/public/rentals` with `a.featured-listing` cards (the older ApartmentSearch page is empty) | `buildium_public` (`address_match`) | card data attributes, plain HTTP | Single units of many buildings; titles spell out "Southwest", the reader shortens both sides. Cornerstone, Golden Rule (UF) |
| `(reslife\|housing).<univ>.edu` page | `university_rates` | one rate page for every hall | Section picked by the building's name in a heading; keeps per person vs whole apartment and month vs semester; semester rates are not converted |
| `themes/landmark-`, `product-tile`, `floor-plan-card`, `fp-option-rates`, G5 … | browser parsers in `dom_extract.js` | rendered page | Headless first, saved Chromium profile second |
| none of the above | `text_plan_list` | printed lines "name / N bed \| N bath \| N sqft / $X" | Last deterministic step. Wins only with more priced rows. Junk names fall back to "N bed / N bath"; >60 rows means a multi-listing page and is rejected |
| page states only a range | `advertised_range` / `advertised_from` | "Starting at $X" | Automatic now: `range_fallback` (§4 "After the adapters"), one row per bed type the text names |
| Manager site with its own layout | `HOST_ADAPTERS`, or `listing_adapters` in the campus config | | |
| `data-ll-floor-plan-lease-terms` | `villas_wp` (DOM, synced from FML_Data `a953774`) | JSON on `[data-ll-floor-plan-card]`: `base_rent`, `price`, `price_with_fees` | The old `.floor-plan-card` selector returned no rows. The synced parser reads the attribute. An HTTP skim of the same JSON is not auto-selected: it under-counts and would block the DOM parser |
| `/wp-json/gmh-student/floorplans/categories` | `wp_entrata_json` with that `api_url` | GMH JSON | Torre. The theme path `/wp-json/theme/entrata/v1/floor-plans` is a different feed. `force_not_listed` is honored only when the pin sets it. FML_Data's current Torre pin does not set it |
| `housing.utexas.edu` path `nueces-rates` / `dobie` / other rate table | `ut_housing_nueces`, `ut_housing_dobie`, `ut_rates_table` | the rate table | `university_rates` is the generic fallback, not a replacement for these |
| `collegehouses.org` | `collegehouses_rates` | `https://collegehouses.org/rates/` | `params.house` selects the block. One fetch for every house |
| `product-tile` and a residence `gtm_name` | `yugo` | rendered tiles, one row per room type | Pin `gtm_name`. Not `text_plan_list` |
| UDR site, inline `"floorPlans":[{Name,bedRooms,...,units:[{marketingName,lowestRent}]}]` | `udr_floorplans` | JSON in the page, plain HTTP 200 | One row per available unit at its lowest lease-term rent (a unit repeats once per term); a plan with no unit keeps one row at `rentMin`. Ashton at Waterford Lakes, Alafaya Woods (UCF, 2026-12-14) |
| SecureCafe `onlineleasing/.../floorplans.aspx` (own site has no prices) | `rentcafe_fp_detail` (OSU backend) | rendered `FP_Detail_` panes (403 to plain HTTP) | Keeps the low end of "Rent $1,279 - to $2,115". Summerlin at Winter Park |
| McKinley (`mckinley.com`, Gatsby + TanStack), plans load via `_serverFn/<hash>` | `text_rows` with `fetch: render`, `keep_links` | rendered `/floorplans/all/` cards | The `_serverFn` hash changes with each deploy, so the rendered card is read instead; the pattern anchors on the community's own `/floorplans/` link (cross-sell cards of sister communities are excluded); struck old price skipped, current price kept. Indigo Winter Park |
| Entrata `.fp-card` with `.fee-transparency-text` ("Starting from $X per month") | `entrata_fp_cards` (OSU backend) | rendered page (403 to plain HTTP) | The Phoenix Orlando, Liv at Winter Park. Advenir at Polos East prints its plans only as home-page cards ("Beds / Baths: 1 / 1 Square footage: 640 rent: $1,363/month"): `text_rows` with `fetch: auto`. Calibre Bend not re-pinned |
| Entrata `/student/` page with `span.unit-title-text` + `span.unit-bed-bath` + "1 Space Option Available" | `entrata_space_cards` | rendered page (403 to plain HTTP) | `entrata_pp` prints each plan three times with the card text glued into the name and no beds. One row per `data-floorplan-id` here. Rent is per space option: check the FAQ page (`/<city>/<slug>/faqs/`) or a local manager's listing of the same building for the basis. Old Row at Ivy House, Eastwood, Ansley's Way, on 12th (UF) |
| One portal for two sister buildings, plan names carry the building ("R5-..." / "R7-...") | `filtered_source` (`backend`, `source_params`, `label_match`) | any backend | Keeps the rows whose label matches. The Row on 5th / on 7th (UF). Entrata portals without a `/<city>/<slug>/student/` link carry `/Apartments/module/student_property_info/property[id]/<n>/student/` on the home page: `entrata_pp` reads it (The Row on 3rd, Hideaway) |
| Plan name with a "Sold-Out" ribbon glued on, or a portal that prints no bed count (plans S1, B1, C1) | `filtered_source` + `params.sold_out_label` (regex) / `params.label_beds` ({"^B": "2"}) / `params.empty_label` | any backend | Cleans the label and writes "sold out" in availability; fills beds only where the source left them blank, so check the letters on the building's own plan images first. Sweetwater, Monarch (UF) |
| RentCafe `securecafe.com/onlineleasing/<slug>/floorplans.aspx` "List View" theme: `2 Bed - 1 Bath \| Up to 875 Sq.Ft. <plan> ... Starting at $924.00` (DTN Management, MSU 2026-12-17) | `text_rows`, `fetch: render`, pattern in `aggregator/dtn_securecafe_pins.py` | rendered page in the shared scrape Chrome (403 to plain HTTP, loads normally there) | `rentcafe_fp_detail` and `rentcafe_cards` return no rows on this theme. The building's Wix site prints no rents and links "Floor Plans" here. 35 of 42 DTN buildings priced; "rate per person" plans are per bed. A research agent that gets a 403 on securecafe has not tested this route |
| RentCafe white-label `/floorplans` page that starts to refuse plain HTTP (403) | `rentcafe_cards` (browser) on the same URL | `rentcafe_ysi` | The rendered read also gives every plan with sqft, where `rentcafe_ysi` only gave a range per bed count. The Bartram, Addison Lane, 39th Avenue, Madison Cove (UF, 2026-12-15) |
| Any portal that sells one building both by the bed and whole ("(Private)" and "(Entire Unit)" plans) | any backend + `params.basis_unit_match` / `params.basis_bed_match` | - | Regex on the row label; sets `rent_basis` for those rows only. Without it every row follows the building type, so "3x3 (Entire Unit) $2,412" was stored per bed. The Enclave, Museum Walk, Gainesville Place, Spyglass (UF) |
| ResMan applicant portal (`<x>.myresman.com/Portal/Applicants/Availability`), rent printed without `$` | `resman_portal` | server-rendered panels, plain HTTP 200 | `div.unit-type` plans + `div.unit.available-unit` units (`data-total-rent-value` per lease term); one row per unit at its lowest term rent. `data-unit-type` doubles "Ft Ft"; normalised. The Vista at Winter Park |
| AIR Communities `residences.html` cards "Design 1A / Starting at $1,612 / 698 Sq. Ft." | `text_rows` + `jsonld_merge` | page text + JSON-LD `FloorPlan` | Beds/baths joined from the JSON-LD by plan name (`jsonld_floorplans` alone gave 6 unpriced plans). The Blake |
| AMLI community page (`amli.com/apartments/<region>/<area>/<community>`, Next.js + tRPC) | `amli_floorplans` with `amli_property_id` + `property_id` (both in the page's own `amli.floorplansAllUnits` call) | tRPC JSON, plain HTTP | Page text shows 4 prices; the feed has every plan, open units and plan images. AMLI 8800 (FIU) |
| AgencyFIFTY3 WordPress ("Website by AgencyFIFTY3", `/floorplan/<slug>/` pages, "Starting at $X" cards) | `wp_floorplan_cpt` (site URL only) | `{site}/wp-json/wp/v2/floorplan` post type, meta `price_min` / `available_units` / `image_url` | Same numbers as the cards; `jsonld_floorplans` reads the plans without rent. Lapis, Terrazul (FIU) |
| Entrata ProspectPortal `/conventional/` grid (`li.fp-grid-item`; United Property Management, FIU) | `entrata_fp_grid` | `render_clean.js`: one browser load, no saved cookies, stops at any bot check | Printed rent is after the current special; the standard rent goes in the availability note. Studio cards print no bath count |
| RentCafe `fp-container` cards or Entrata fp-cards on a site that answers scripts with 403 but loads in a browser (Art 88, Alameda West; Advenir at University Park) | `rentcafe_cards_clean`; `entrata_fp_cards` + `params.clean_render` | Same one-load reader | Exit 7 = refusal or bot check: leave the building on hold |
| Pin flags for image and row defects found by eye | any reader: `params.drop_images` (URL substrings, `"*"` = all), `params.drop_rows` (label regex); `inventory_models`: `params.image_base` | n/a | Opt-in, applied by `refresh_listings.py`. MiLine / Green Briar "coming soon" cards, Coral Haven listing photo, Upland "TEMP" plan; Valencia at Doral images live on `images.myrazz.com/uc-image/` (ucarecdn.com 404) |
| Asset Living Webflow template (`/floor-plan-cards/<plan>`): list cards "Rates as low as: $X", or prices only on each plan's page ("Standard: Call for Pricing  Upgrade: $769") | `text_rows` (list page, or `params.urls` = every plan page) | page text | Per bed. One row per tier (Standard / Upgrade / Plus); "Call for Pricing" and "SOLD OUT" kept unpriced. Arden Villas (UCF), The Cleo Tempe (ASU; the Mark-Taylor Union CRM feed had 2 unpriced plans) |
| University rate page of plain tables with a Community column (`housing.ucf.edu/rates/`) | `rates_table_rows` (`community`, `period_col`) | one rate page | One row per room type, per person **per semester** (`price_basis: per_semester`), not converted; other periods in `availability`. NorthView (UCF) |
| Green Street Realty (UIUC, 250 buildings): `<script class="property-info-json">` on the student search page | `greenst_property_json` (`slug`, `plan_images`) | one search page, JSON per property | Whole-unit rents per plan. `plan_images` {plan title: image id} is eye-checked: albums mix photos and drawings with no caption. "Roommate match" items are beds in someone else's lease, skipped |
| University Group (UIUC): site feed of all properties | `ugroup_property_json` (`seo_url`, `not_plans`) | one JSON for the portfolio | `units` is beds + 1, not a unit count; `tot_price` = `price_per_occupant` on a 2+ bed plan means per person. `floor_plan` images live under `property_images/floor_plan/`; `not_plans` lists files that are photos |
| JSM Living building page: table of units with beds, baths, rent, date | `jsm_building_units` | building page | Two header layouts, mapped by header text |
| Roland Realty unit index (one list for all buildings) | `roland_unit_index` (`address_match`) | index page | Rows picked by street address |
| One AppFolio portal shared by many buildings, with several ads per address | `appfolio_plan_ads` (`address_match`, `city`, `per_person` or `unit_cards`) | `<portal>.appfolio.com/listings` | Every ad of the address is a row (`appfolio_units` keeps one per address). `per_person` for managers who lease by the bed (Smile Student Living) |
| AppFolio portal with more than 300 cards (Millennium, Rental PM) | `appfolio_units` with `pages: 5` (stops at the last page); `skip_stale: true` drops old posts | `<portal>.appfolio.com/listings?page=2` | Page 1 looks complete and is not. Posts marked "Available NOW" can say "for Sept 2024" in their text |
| Manager page says "Leased" but the portal list has next year's rent (Ramshaw AppFolio, Moisson Buildium, UIUC) | `feed_plus_page` (`feed`, `page`: each `backend`, `url`, `params`) | portal list, then building page | Feed rents first, then the page's unpriced layouts with another bed / bath count. `appfolio_plan_ads` options: `address_anywhere` when a building name or a list of addresses stands in front; `per_person_title` for "Individual Leases" ads. `roland_unit_index` option `keep_unavailable_rent`: printed rate of units that are not open, with that note |
| Entrata snippet site (`//entrata.<domain>/.../?is_responsive_snippet=1`) | `text_rows` on the snippet URL, plain HTTP | snippet page | `entrata_pp` got a protocol-relative URL with `&amp;` and failed; the snippet page itself answers plain HTTP with names, rents and sizes (Baytowne, Westgate) |
| Private certified housing rate page (room, or room and board, for the academic year) | `text_rows` with `price_basis: per_academic_year` | rates page | Per person per academic year, **not converted**; say in `note` whether meals are included (Presby, Bromley, Hendrick, Armory House) |
| Zendoor manager page (`zendoor.com/our-properties/<slug>`): "2BR BEDROOm 1BA BATHROOM 726 - 726 SQUARE FEET ... Rent Range $1395 - $1650" | `text_rows` | page text, plain HTTP | One `advertised_range` row per stated bed type, not a unit. The availability widget is usually empty. Echo Tempe, Moda Tempe, The Modern Near ASU |
| Duda + AppFolio site whose home page says "Terms Rent $925 - $1125" while the AppFolio feed is empty | `text_rows` with `prefer: duda_appfolio_feed` | home page text | The feed's priced units win when it has any; otherwise one `advertised_range` row. Stadium View (real address 858 Kinnear Rd), Kenny Road (OSU) |
| Prices only in a brochure PDF with no text layer | `text_rows` with `fetch: pdf_ocr` (`pdftoppm` + `tesseract`, Homebrew) and `fallback` | OCR of the PDF page | `pdf_first_page`/`pdf_last_page` limit the pages. The fallback reads the home page's "RENT RANGE" if OCR is unavailable. Colony Club (OSU) |
| Small sites stating a range or "from" figure in prose: "Rentals can range from around $1,800 per month to $2,500", "Studios as low as $899", "rates of $849.00 per room", "starting at $665.00/month", a WordPress table "BEDROOM / BATH / ... / monthly payments" | `text_rows` (`price_basis` `advertised_range` / `advertised_from` / `base`; `fetch: auto` for a 403 home page) | page text | 525 Town Lake, Grandes Cortes, Tempe Terrace (ASU); Boardwalk (UCF, per room); Riverview Plaza (OSU) |
| Local apartment locator page (`407apartments.com/<property>`), plan cards "4BD / 4BA 1,498 Sq. Ft. $799/rm" | `text_rows` | page text | Last fallback only (Elijah, 2026-12-15): `common.is_locator()`; allowed only when the building has no site, manager page or portal of its own; pin gets `source_type: "locator"` and a note. Riverwind (UCF) has its own site (riverwindapts.net), so its locator pin is listed for replacement |
| Sierra Interactive IDX saved search of a local brokerage (`kennethjamesrealty.com/<building>-for-rent/`), `div.si-listing` cards | `sierra_idx_listings` (`address_match`) | server-rendered cards, plain HTTP | One `listed_unit` row per MLS unit; cards labelled "Sold on ..." / "Leased" skipped; none -> `(no active listings)`. Hayden Square, North Shore (ASU) |
| Weichert neighborhood for-rent page, `section.listingSummaryDisplay[data-listing]` JSON | `weichert_listings` (`address_match`) | JSON attribute per card | One `listed_unit` row per unit. The Commons On Lemon (ASU) |
| One realtor MLS page per unit (`floridahomegrouprealty.com/en/mls-properties/property/<slug>/` "Listed price: $1,295/mo. MLS status: active."; `houseswithhart.net` IDX "$2,650/month ... Overview Active") | `realtor_unit_pages` (`urls: [{url, label}]`) | the unit page | Page gone (404/410/500) or status not active -> skipped; none left -> `(no active listings)`. New units are added to `urls` by hand. Waterford Landing, Windmill Point, Royal Vista (UCF) |
| Kohr Royer Griffith community page (`krgre.com/community-details/?propid=<n>`), one card per available unit | `krg_units` | server-rendered cards | Beds from the card's `var beds` field, not its title (title "1 Bedroom" vs field and unit page "2 bedroom"). Sonnenblick (OSU; units at 722-738 Thurber Dr W, roster 730) |
| **Local realtor / manager feeds** (realtor pass, ASU + OSU, 2026-12-14; all `listed_unit`, one row per unit, none -> `(no active listings)`) | | | |
| Kenneth James Realty Tempe condos-for-rent feed (`kennethjamesrealty.com/tempe-condos-for-rent/?pg=N`, ~17 pages, sale and rent cards mixed, many buildings) | `sierra_idx_feed` (`address_match`, `max_rent`) | the same `div.si-listing` cards as `sierra_idx_listings`, every page | `sierra_idx_listings` reads one page and takes `data-price` as rent (sale cards would pass): the feed backend scans all pages **once per process** (cached 1 h, locked, shared by every building on that url) and keeps only "$X / month" cards whose street matches. A page failing twice raises (failure, not "no listings"). `max_rent` drops furnished short-stay cards (Vale #2008 "$5,500 / month" = Jan-Apr seasonal rate). Greenhouse, Worthington Place, Chesapeake, Rialto, Hermosa, The Vale |
| iHomefinder rental report of a local brokerage (`dawnrealtygainesville.com/listing-report/Rental/<id>/?pg=N`, MLS rentals of every brokerage in the county, ~300) | `dawn_realty_rentals` (`address_match`; `ihf_idx_feed` is the older opt-in reader of the same feed) | `div[data-ihf-listing-number]` cards, plain HTTP, 24 a page | No last-page number; a page past the end repeats page 1, so the scan stops when no new listing number appears. Only `(Rental)` cards. Read once per refresh and shared by every pinned community; split by street address (roster address + parcel range); combine with the managers' AppFolio / Buildium feeds through `combined_listings`. One row per active rental with rent, beds, baths, sqft, unit, `source_url` (the exact report page, `?pg=N`), `source_type: locator` and `source_notice`. No match = no rows (a community with nothing for rent shows its other sources only). 60 condo complexes (UF) **Rule of 2026-12-16 (Elijah):** a "personal, non-commercial use" notice alone no longer rules out a public brokerage / realtor / manager page: facts only (address, unit, beds, baths, sqft, rent, status), source_notice "personal use notice; Elijah approved relaying with a link 2026-12-16" on every row, never photos, remarks, agent or owner names, websites or amenities (keep the host in `ils_hosts` so it stays out of those). Sites whose terms ban scraping expressly, whose robots.txt disallows us, or that refuse or show a bot check stay closed (`off_limits_sites.json`). |
| Manager AppFolio listings page (`gerson.appfolio.com/listings`), many small buildings on one street | `appfolio_units` (`address_match`) | `div.listing-item` cards (RENT, Square Feet, Bed / Bath, Available, address) | `appfolio_smart`'s street +-80 rule would pull neighbours; this one matches the exact street address and labels the unit ("1117 E 8th St #B2005"). Card title kept as concession when it names one ("1st FULL MONTH RENT FREE"). Tempe Horizons, Hermosa Place |
| Propertyware listing widget (`div#pw-listing-widget` data-customer-id / website-id / widget-id; Nexus Property Management Tempe vacancies) | `propertyware_listings` (`address_match`) | `POST connect.propertyware.com/auth/apikey` (key = data-customer-id) -> bearer -> `/api/marketing/listings?website_id&widget_id` JSON | Ids re-read from the page each run. `target_rent`, beds, baths, `total_area`, `available_date`. The Vale (Unit 3014), Hayden Crossing (1923/1925 E Hayden Ln, marketed as "Hayden Terrace") |
| ARPM building page (`arpm.com/property/<slug>/`): table "Floorplan / Rent / Availability", one page per building | `arpm_floor_table` (`urls`, `plan_images`) | the page's table, plain HTTP, robots crawl delay 10 s | One row per table line. "Roommate" (also typed "Roomate") lines are per person, the rest per apartment. `plan_images` = `[[regex on the Floorplan cell, URL]]`, matched by eye, because the drawings sit in the gallery without a plan name (Penn State) |
| The Apartment Store building page (`apartmentstore.com/locations/state-college/<slug>/`) | `aptstore_catalog` (`post_name`) | one list page holds the whole catalog as JSON | Robots crawl delay is 600 s: read the list once and share it between buildings. The same plan is priced for 1, 2, 3 people: the one-person figure is the whole apartment, the others are shares (Penn State) |
| AppFolio card that says "Call for rent" while its text prints the price ("$1,850/person $3,700/unit"); hosts that reset quick readers | `appfolio_units` with `price_match`; `text_rows` with `delay_s` for hosts that reset quick readers (Duda) | the portal or page | Duda sites reset every connection for hours after a few quick reads; `delay_s: 5` was enough (Penn State) |
| Any reader: wording of `note` | - | - | `basis()` reads the note. "$650 per person with 3 people" turned whole-apartment rents into per-bed rents; write "$650 each with 3 people" unless the price itself is per person (Penn State) |
| Small manager site in plain HTML with old rows kept inside `<!-- -->` (Hendricks Investments) | `text_rows` | page text | Strip comments before judging availability: most rows on the page are not visible to a visitor (Penn State) |
| 7rent.com (Wix) community page linking one page per unit (`7rent.com/90-e-8th-ave-<n>`) | `sevenrent_units` (`unit_link` regex) | each unit page: "$1,845 per month ... Status: Leased Available: August 1, 2027" | Wix splits digits ("$1,84 5"): re-joined. Leased units are kept as `listed_unit` rows with status and next available date in `availability`. Park Place Weinland Park (real address 90 E 8th Ave) |
| One building, several of the above (condo owners listing through different firms) | `combined_listings` (`sources: [{backend, url, params}]`) | each source | Concatenated, deduped by normalized street + unit, first source wins; each source's placeholder dropped; all sources failing raises. Hermosa (Gerson + KJ), The Vale (KJ + Nexus) |
| Camden Living community (`camdenliving.com/apartments/<city-st>/<community>/available-apartments`, Next.js) | `camden_next` | `__NEXT_DATA__` `pageProps.data.availableApartments` | One row per available plan, base (lowest unit) + total with mandatory fees, plan image. The community page's `suggestedFloorPlans` holds only 10 plans and text reads got 4. Camden Tempe (13 plans) |
| Manager that publishes one WordPress page per unit / layout (`granitestudentliving.com/listings/<unit>/`, Purdue 2026-12-15) | `sitemap_unit_pages` (`sitemap`, `slug_match`, `urls`, `address_match`, `per_bed`) | unit pages are found in the listings sitemap on every run; text "2 Beds, 1 Bath • 980 sq. ft. • Available 08/06/2027" + "$1,300" | One `listed_unit` row per page. The host answers Python urllib with 403 but serves plain `curl` (reader uses curl, serialized). The same WordPress holds other states (IN, VA): `address_match` is required. Student 2-3 beds at Odyssey are per bedroom Plan drawings sit in the same gallery as the photos under identical markup, and the exterior comes first: set `no_page_images` and list the drawings seen by eye in `plan_images` (Purdue 2026-12-15: 35 buildings had an exterior posing as the plan). |
| AppFolio portal of a manager with several small buildings (opt-in params of `appfolio_units`, Purdue 2026-12-15) | `appfolio_units` + `split_listings`, `per_person_match` | unit printed after a comma ("351 S. Chauncey, 5") or several layouts under one bare address: without `split_listings` they collapse into one row | Read a detail page before setting `per_person_match`: Weida and Crestview list 2+ bedroom rent per person, Evergreen / Accurate / BK per unit, 4UP per bedroom |
| RealPage Online Leasing (`oll-leasing.<pmc>.com/oll/?siteId=N#!/oll/search-floorplan`; the property site may be a DataDome CAPTCHA) | `realpage_oll` | `dom_realpage_oll.js` in the shared scrape Chrome: waits up to 90 s for the Angular cards, then name / `N Beds \| N Baths \| sqft` / `$X*` or `$X - $Y*` / `(N) Available` or `Check Availability` / background-image plan (`capi.myleasestar.com/v2/dimg/<id>/320x320`, swap to 1000x1000) | render.js's 3.5 s wait sees only "Loading...": the app is slow, not blocked. The shared Chrome passes the DataDome interstitial on its own (never solve a CAPTCHA). Prices are for the default move-in date. The Deco (OSU, Loft Living, 11 plans, link from Elijah) |
| Razz leasing site (`<community>.myrazz.site/models`; Meteor app, units arrive over sockjs after load, plain HTTP is an empty shell) | `text_rows` with `fetch: render` (one per building, `combined_listings` for a two-building community) | rendered text: `<N> Beds \| <N> Baths Unit <n> - ... Rent $X ... Sq. Ft. <n>` per plan card | Each plan card shows only the cheapest open unit plus "N Other Available Units" behind a click: the rows are one unit per plan, said in the note. The Flats at Avalon Park (UCF, Town Center 1 + 2, 2026-12-15) |
| TenantCloud manager listings (`apply.tenantcloud.com/find?Bounds=...`, a map box) | `text_rows` with `fetch: render` | rendered cards `<Name>, Unit <x> <address> ... <n> bed <n> bath <sqft> sqft $X /mo` | A listing outside the map box is missed: keep the box tight around the building and match the street address in the pattern. Broadway 121 (ASU, AZ Leasing Co) |
| AppFolio website of a manager (`acoraam.com/<property>`, client-side listings) | `appfolio_smart` with `street: [1617, "apache"]` | portal `acora.appfolio.com/listings` markers | Street-number match; labels lose the unit number (existing adapter). Apache Lofts (ASU) |
| ZRS / Yardi CMS (`sxxweb8cdn` `zrs2019` template), `article[data-fp][data-name][data-min-price]` cards | `zrs_fp_cards` | server-rendered cards, plain HTTP 200 | `/floorplans/` shows one bedroom tab: every `/floorplans/<n>bedroom/` tab is read, cards deduped on `data-fp`. Base = `data-base-unit-price`/`data-base-price`; total = base + `data-fee-total` (or `-property` + `-floorplan`): one template version puts the base in `data-min-price`, the other the total. `data-max-price` is not a range top. "Call For Pricing" kept unpriced. Villa Valencia (UCF) |
| Plan images but no rents anywhere on the site (tabs, galleries, cards; "Call for pricing") | `plan_gallery` (`aggregator/layout_only.py`, opt-in by pin) | the plan `<img>`: file name or alt names the plan; beds/baths/sqft from the text after the image, the plan-name line, the tab heading (`#2BED2BATH`), the alt, or the file name | One row per named plan with `layout_image_url`, price null, `price_label` "Call for pricing" (or the site's words via `params.price_label`). Params pick the images (`img_regex` / `url_regex` / `alt_regex`, `exclude_regex`) and the name source (`name_from`: regex group, `text_after`, `text_before`, `beds`); `full_size: "link"` for TheGem galleries; `render: true` for script-drawn cards (apts247, RentCafe 403). Wilson Place, StateHouse, University Pointe family, Golden Oaks, River Park (2026-12-14, `data/<campus>/layout_only_survey.json`). An existing backend that already names unpriced plans keeps its backend and gets `params.unpriced_label` |
| **Third pass** (ASU / UCF / OSU, 2026-12-14; manager pages and the property's own files) | | | |
| MRI ProspectConnect availability search (`<pmc>.mriprospectconnect.com/Search/Index/<community>`); the page itself is an empty form ("Start your search above") | `mri_prospectconnect` | `POST /Search/Search` with the form's `__RequestVerificationToken` + cookie, `Bedroom` "" = any: server-rendered `div.pc-card` per unit type, button `data-rent-range` (monthly; the weekly span is ignored), `data-available-date`, `data-term`, plan image `a[data-src]` (`mricdncus01.azureedge.net`, spaces URL-encoded) | One row per unit type: range -> `advertised_range`, one figure -> `base`. A "Join Waitlist" button keeps the rent (the manager's offer) and says "waitlist only" in `availability`. `params.sqft_by_beds` for sqft printed only in the plan image. Plain HTTP. Roosevelt Park (ASU, Clerel; a page read without the POST looked unpriced) |
| Rents only in an application / brochure PDF **with a text layer**, linked from the home page | `text_rows` with `pdf_link` + `fetch: pdf_text` | the PDF the site links to (`pdftotext -layout`, OCR only if there is no text layer) | `pdf_link` is a regex on the link text or file name: the link is followed each run, so a renamed file is picked up; no matching link raises (failure stub, not "no listings"). Text is whitespace-collapsed like the HTML modes. Undated PDF: say so in the note. University Apartments (UCF, "Application Package (PDF)", "(Starting from) $1,549 for standard") |
| Plans only as one PDF per plan linked from a manager page (`jskilken.com/properties/<x>/` "FLOORPLANS One Bedroom" -> `Neil-A.pdf`), no image file online | `pdf_plan_links` (`aggregator/layout_only.py`) | each PDF: page 1 rendered (`pdftoppm` 110 dpi) and OCR'd upright, then turned 270 / 90 degrees (sheets printed sideways) | One row per PDF ("Plan A"), beds/baths/sqft from the OCR, then the link text, then `params.plan_facts`; `layout_image_url` blank and the PDF URL in `availability` (§4x D5 render + upload is a person's step). "Call for pricing". Royal Neil, Park Royal (OSU) |
| Price-card sites whose only images are photos (Wix "Price$ 1650" cards) | pin flag `params.no_page_images` (read by `refresh_listings.py`) | | The refresh's saved-page image post-pass (`attach_images`, no gate in the weekly run) attached a bathroom photo beside the Tempe Palms "Two Bedroom" card as a layout. Set the flag when the site has no plan image (checked by eye). Tempe Palms, Del Toro (ASU), University Apartments (UCF) |
| RentManager WordPress plugin ("Created by Rent Manager" footer, `/property-details/?pid=N`, images on `rm12filereader.rentmanager.com`) | `text_rows` on the plugin's own feed (UMN pins, Live Close, 2026-12-15) | `/wp-admin/admin-ajax.php?action=rent_manager_listings&currentpage=<0..n>&optionstype=unit-listing&optionspage=default&filters=` | Plain HTTP. Pages are cut by number, so list every page in `params.urls`; match the unit by its street address. The property page itself shows no rents. |
| Entrata community page that embeds an availability widget (`?is_responsive_snippet=1&snippet_type=website`) and where every `entrata_*` reader finds no rows | `text_rows` on the snippet URL (UMN: HERE, The Link) | the widget's own HTML | Student leases print "Room Type Private ... Total Monthly Leasing Price", conventional ones "Rent Total Monthly Leasing Price". The same plan name can be by the bed in one and by the unit in the other: label them apart and set `basis_unit_match`. |
| Entrata portal behind a marketing site with no portal link | `entrata_pp` on `<x>.prospectportal.com` | the slug is in the Apply / resident links (`application_authentication`, `residentportal.com`: `usmn.residentportal.com` -> `usmn.prospectportal.com/<city>/<community>/student/`) | UMN: WaHu, Solhaus, 700 on Washington, University Commons. |
| RentCafe site whose building has no rents on its own domain | `text_rows`, `advertised_range` | the manager's sister-property list (`/sisterpropertiesdetailedview`) | One range per building. UMN: 600 10th Ave Apartments. |
| RentManager unit search (`{corpid}.ua.rentmanager.com/search_result`, embedded by the manager's property-listings page; Campus Community Management, Michigan State 2026-12-15) | `rentmanager_units` (`corpid`, `address_match`) | public search feed, 10 units a page | Read every page (46 here). The feed prints street addresses without direction or suffix ("241 Louis"). A unit marked "Available: No" keeps its printed rent with "not available now". $0.00 is no rent. One feed read is shared by all the manager's buildings. |
| SightMap that a manager shares between sister buildings (DTN Management, Michigan State 2026-12-15; page `/availability` on the building's Wix site, `filesusr.com` frame, then `sightmap.com/embed/<id>`) | `sightmap_shared` (`embed`, `plan_match`, `strip`, `note`) | SightMap api address from the embed page | `plan_match` sends each plan to one building. The plan label says "rate per person" beside whole-apartment prices: compare with the manager's own per-person banner before setting the basis ($3,354 for 4 people against $825 per person). The manager's lease portal (securecafe) shows a bot check; the map does not need it. |
| CG Synergy feed (as `cg_synergy` above) where one domain covers several buildings (Victory, Michigan State 2026-12-15) | `cg_synergy_match` (`name_match`, `note`) | same feed as `cg_synergy` | Keeps the plans whose name holds the building's street address. |
| Greystar property page (`greystar.com/<name>/p_<id>`, ids in `sitemap-pdp.xml`) | `greystar_page` (`note`) | Next.js data in plain HTML | Second first-party source when the building's own site shows a bot check (The View on Collins: 17 unit rents; SkyVue, Campus Village: layouts only). The same idea works for any large manager: look for the building on the manager's own site before calling it blocked. |

**Layouts seen, no adapter yet** (queued in `docs/QUEUED_AFTER_RUNS.md`; move a row into the catalog above when its
adapter is built). Found on the UCF build, 2026-12-14; evidence per building in `data/ucf/stage2_adapter_missing.json`.

| Marker / where it shows | Where the data really is | How to read it | Seen on |
|---|---|---|---|
| Entrata page with `li.fp-group-item` and `.fp-col.rent .fee-transparency-text` ("Starting from $X/month") | Entrata page (Cloudflare; a headed retry passes) | `entrata_pp` knows only `.fp-card` / `.fp-table-wrapper`; Phoenix and Liv now run on `entrata_fp_cards`, Advenir on `text_rows` (catalog above); try `entrata_fp_cards` first | Calibre Bend |
| G5 GraphQL with `rate` / `total_rent` / `startingRate` | G5 feed | `g5_sniff` reads only `priceType == 'min_rent'`; add the new fields (6 UCF sites run on a partial 3-card render) | 6 UCF G5 sites |
| `ion_wp` single-rate rows | page | reads the 4BR rows only; read every bedroom tab | Lark |
| `wp_entrata_json` with term-rent format | WordPress JSON | new rent field format; the portal works meanwhile | Current |
| Rates only in the property's own PDF | PDF | DONE 2026-12-14 (third pass): `text_rows` with `pdf_link` + `fetch: pdf_text`, catalog above | University Apartments (UCF) |

**Locked pins.** `listing_config.json` rows with `"locked": true` are the FML_Data source (backend, url, params, source_type, source_id). `write_listing_config` merges: detection adds unlocked buildings and does not replace a locked source. New buildings that discovery never ranked use status `ADD` in `resolutions.json` or `added_buildings.json`. `include_pinned.py` unions them into the enrich slice.

**Post-processing hooks** (`aggregator/listing_post.py`), driven by the pin:

| Hook | When |
|---|---|
| `clean_labels` | Icon. Merge overlapping Entrata cards and keep the copy that has the image |
| `no_public_pricing` / a label starting with `(` and `price_status=not_publicly_listed` | Keep the placeholder and `params.reason`. Do not drop it |
| `force_not_listed` | Inside `wp_entrata_json`. Clears rents only when the pin sets the flag |
| `unpriced_label` | Opt-in (2026-12-14). Rows with no base or total rent get the pin's words as `price_label` ("Call for pricing"); `convert()` keeps a row's own `price_label` when it has no price. Placeholder labels `(...)` are left alone |
| failure stub | No rows or a bad status becomes `(extraction failed)` with the status in `availability` |

**Rescue modes** (`aggregator/rescue_prices.py`), on a hand-saved file. Nobody solves a challenge.

| Mode | Meaning |
|---|---|
| `split_total` | Base and total monthly are both real. `price_basis` is `total` |
| `base_only` | One advertised figure |
| `promo_current` | Struck price is a `flat_discount`; the current figure stays in `base_rent` |
| `installment` | The per-installment figure is the rent, not a fee total |
| `unpriced` | Keep the plan, no invented rent |
| `empty` | Bot wall with no inventory. One unpriced stub |

**Production refresh** (`refresh_listings.py`) refuses `text_plan_list` and any `params.html_files`. Those re-parse a snapshot that is not on the bot. The run prints `saved_html_banned` and exits non-zero. Locked pins are emitted as the 20-column CSV and nested JSON FML_Data writes (`aggregator/legacy_emit.py`). Unit ids for the Algolia / discrepancy-updater shape are `{property-slug}__{label-slug}` in the sibling `*.unit_ids.json`. `source_type` and `price_status` are copied from the pin and the row. They are not rewritten.

**Frozen-adapter bug.** If an LLM read returns more priced rows than the adapter that just ran, `take_llm_if_better` clears `source_config`. The frozen file must not claim `text_plan_list` produced the LLM rows.

**Price basis.** `convert()` treats a total-only row (base blank, total present) as priced, so an Entrata "Total Monthly" card is not marked unlisted.

`price_basis` values written by the second-pass backends (2026-12-14), so a price says what it is: `base` (the plan's or
unit's own rent, as every other adapter), `advertised_range` (a stated range for a bed type or the property; `price_max`
comes from "advertised range $lo-$hi" in `availability`), `advertised_from` (a "from / starting at / as low as" figure for a
bed type or the property), `listed_unit` (one unit listed by a realtor or manager, the price is for that unit only) and
`per_academic_year` (private dorm rate per person for the academic year, not converted) and
`per_semester` (university rate per person per semester, not converted; `price_min` holds the semester amount, so a
consumer that shows monthly rent must check `price_basis`). Per bed vs per unit stays in `rent_basis`: the notes say
"per bed" / "per room" where the building type alone would not.

**Pages whose units come and go** (realtor IDX pages, single-unit MLS pages, a manager's unit cards): when the page
loads but lists no unit of the building, the backend returns one `(no active listings)` row (`price_status
not_publicly_listed`, kept like the other `(`-placeholders) instead of the `(extraction failed)` stub.

**When nothing matches: open the site once in the user's Chrome (Claude in Chrome).** This is
a build step, not a weekly one, and it is how five of the adapters above were found.

1. Open the floor-plans page. Read `performance.getEntriesByType('resource')` for XHR/fetch
   calls and look for the one that carries plans (rent, beds, sqft). Prefer a call to another
   host (Repli360, Knock, CG Synergy, SightMap): those hosts are not behind the property's
   Cloudflare, so the weekly run can call them directly. Write an adapter and a `NET_RULES`
   or `detect()` rule for it.
2. If the data is in the page itself (JSON in a script, JSON-LD, server-rendered cards),
   write a parser that reads the crawler's saved copy.
3. If the only route is a protected page (Entrata portals), save the rendered page:
   `window.name = html`, navigate the tab to `http://127.0.0.1:8767/send?name=<slug>` while
   `recv_pages.py` runs, then `rescue_from_page.py <campus> <slug> <backend>`. The rescue is
   a snapshot and is re-collected when the refresh report shows it failing.
4. Record what was found in `resolutions.json` (`floorplans_url`, `listing_note`), so the next
   build goes straight to it.
5. Every Playwright route (`render.js`, `fingerprint.js`, `dom_*.js`) runs in one long-lived plain Chrome
   (`aggregator/shared_browser.js`, CDP 127.0.0.1:9335, profile `~/.fml_scrape_profile`), so cookies and Cloudflare
   clearances persist between sites and runs. Don't start a separate Chromium to test a layout; don't clear that
   profile. Before calling a site blocked, retry it once there (2026-12-14).
6. Tool limits: tool output stops at about 1,000 characters and blocks query strings, so return
   hosts and paths, not full URLs. Wait about 4 s after a navigation before running script
   (portals redirect across domains). A user-solved CAPTCHA does not carry over to headless
   runs: Cloudflare ties clearance to the browser fingerprint.

**What the LLM read got wrong, measured against the extractors:** The Jay 29 rows vs 41,
prices up to $70 low; Cambridge Hall 6 "priced" rows built from the price-filter dropdown, the
site publishes none; The Jane 0 priced vs 6. Keep it for case-by-case use only (`--llm`).

**Sites that publish no prices** (stay unpriced, not a parser gap): RealPage-managed
"liveat<name>collegestation.com" WordPress sites (plans plus "contact us about availability"),
Cambridge Hall, Lory of Bryan, Arena Group rooms (`$0`), pre-leasing buildings (The Penny). UCF (2026-12-14): Riverwind, River Park, The Park,
Golden Oaks and The Flats at Avalon Park show no rents.
Their layouts are still captured: when the site shows plan images, `plan_gallery` (or the existing backend with
`params.unpriced_label`) emits one row per named plan with its image and `price_label` "Call for pricing" (or the site's
own words), price null. Only a site with no layouts at all (blank portal, contact form, PDF-only plans) keeps the
`no_public_pricing` pin; the reason is in `data/<campus>/layout_only_survey.json` (2026-12-14: 24 of 48 ASU/UCF/OSU
buildings captured).

**Before calling a building unpriced, run the NEW_CAMPUS_RUNBOOK Stage 2b passes** (second pass, local realtor pass,
manager-first pass). On ASU/UCF/OSU they took priced buildings from 378 to 430 and layout-only buildings from
10 to 28; 16 more turned out not to be rentals, and 30 are held with a reason. Most finds were one click away from the property site (an Apply or Floor Plans link to a
SightMap, RealPage OLL, Razz or MRI page), a small local manager's own listings, or a local brokerage's IDX feed.
See `docs/POSTMORTEM_PRICING_2026-12-14.md` for why each was missed.

Checks that run on every building (`coverage_flags` in `listings.json`, listed in the QC report
under "Listings likely undercounted"):

- A feed platform is fingerprinted but no adapter returned rows: a parser is missing or the
  markers changed. Fix the adapter; do not accept the LLM rows as complete.
- The page shows more distinct prices than twice the rows extracted.
- A building with no site of its own: the sister-feed pass checks whether a multi-building feed
  found through another building carries it. A building known only from a directory row stays
  unpriced and is flagged for a realtor / owner search by address.

Rent basis (CONFIRMED, UT `master.json` pricing notes):

- Purpose-built student sites price **per bed**. A 4-bed plan shows a lower number than a
  1-bed. Broker and conventional sites price **per unit**.
- The words person, bed or installment force per-bed. Record `rent_basis` on every row.
- Keep base rent and total-with-mandatory-fees separate when both are shown.
- Concessions lower the price and are separate from fees. Keep the raw text. Entrata promo
  popups are image-only: store the image URL.
- Strikethrough prices are the old price; the live price is beside them.
- A listings feed photo is not a floor-plan image. Leave `layout_image_url` blank for
  AppFolio and similar feeds.
- Weekly refreshes should run without an LLM where an adapter exists. The LLM read is for
  the first build and for sites with no feed.

Platform quirks worth knowing (CONFIRMED, UT build notes): SightMap responses are gzip;
RealPage image URLs contain a `%s` size token; Jonah floor-plan cards never hydrate in
headless, use the detail JSON; ASP.NET sites wrap the page in one `<form>`; Yugo cards are
`div.amenities-desc` with no list items.

New York landlords (NYU, 2026-12-15/16; all read with existing readers, pins in `data/nyu/listing_config.json`, patterns in `data/nyu/pins.py`):

- One `text_rows` pattern covers a whole portfolio: Equity, AvalonBay, TF Cornerstone (render), Stonehenge, Related, Glenwood (its search page
  filtered by building), Two Trees (render), Brodsky, Rockrose, Solil, Ironstate, Newport, Veris (render), Beam Living (StuyTown, 8 Spruce, Kips Bay
  Court; render), LyvWell (render), Icon Realty (one search page, filtered by address). UDR has its own reader (`udr_floorplans`).
- Rose Associates buildings embed `https://availability.rosenyc.com/availability/<id>/`: plain HTTP, gross rents. The id is in the building's own page.
- `greystar_page` also works when the building's own site refuses us. Find the URL in `greystar.com/sitemap-pdp.xml` (4,001 pages). It priced 800 Sixth,
  The Chelsea, Observer Park and Anagram NoMad. Buildings Greystar no longer runs have no page (404 or the general search).
- `realpage_cms_proxy` returned rents of LEASED units (220 Water). Use `realpage_cms_site` for available ones.
- `mri_prospectconnect` needs `community` for properties with lettered ids (Windsor Court W1, Biltmore Plaza B1).
- `text_rows` pins on apartment cards pick up room photos as plan images (236 rows here). Set `no_page_images` unless the page shows drawn plans.
- False prices: the budget list of an inquiry form (The Ashland, 2 Cooper) and for-sale units on the building's page (Broad Exchange Building, 70 Charlton).

Seattle managers (Washington, 2026-12-15/16; pins in `data/washington/pins.py` and `pins_own.py`):

- `appfolio_units` has three new opt-in params: `label_unit` (adds the unit number to the row name), `drop_cards` (regex; drops parking, storage and
  income-limited cards) and a "bed rent" fallback. `filtered_source` has `label_sub`. 43 pins of four other campuses gave identical rows before and after.
- **Find the portal from the city's rental registration.** Seattle's open data (RRIO) names a contact company per address. `<company>.appfolio.com`
  then often exists. Store the company name only, never a person's.
- **Owner rent sheets:** small owners link a Google Drive PDF from a Google Site. Read `https://drive.google.com/uc?export=download&id=<id>` with
  `text_rows` and `fetch: "pdf_text"`. Put the sheet's date in `note`; a sheet does not prove that a unit is open.
- **Portfolio sitemaps:** Thrive Communities lists its buildings in `wp-sitemap-posts-rentpress_property-1.xml`.
- **Income-limited rows:** market-rate buildings print MFTE / MHA units next to the others. Drop them with `drop_rows`.
- **Hidden prices:** `webtext.to_text` keeps text inside HTML comments. Savanna, Russell Hall and 4536 Apartment have old rents there. Check the
  visible page before pinning a `text_rows` pattern.
- `sinclair_wp`, `landmark`, `rentcafe_cards` and `entrata_pp` pins need `extractor_type: dom` or they return nothing.
- **Copy and compare before every build (all campuses):** `cp -R out cache/before_build_<date>/`, run `build_json.py`, then compare the two `buildings.json` and `units.json`: no building may lose priced rows, price status, amenities, photos or aliases. If any is lost, put the copy back and report. Count priced buildings from the dated `units_<date>.json`, not from the build's price status. Example (Minnesota, 2026-12-16): `raw_from_listings.py` overwrites `raw/<id>/listings.json`, so running it and then `build_json.py` set 95 buildings from listed to not_publicly_listed and cut amenities on 22; the copy was put back.

### 4r. After the adapters: hop, range fallback, evidence, QC (`aggregator/price_fallback.py`, 2026-12-15)

`listing_adapters.extract()` runs `post_fallbacks()` after every adapter and the rescue step, for every building whose
best result still has no price (`LA.VERSION` 11). Build and enrich only: the winner is frozen in `listing_config.json` and
the refresh reads that pin.

1. **Hop (one link).** `hop_targets()` reads the saved home / floor-plans pages for `<a>` and `<iframe>` links whose text
   or path says Apply, Availability, See units, Floor plans, Pricing or brochure PDF, and links to portal hosts
   (securecafe, rentcafe, myresman, entrata, prospectportal, appfolio, sightmap, oll-leasing / loftliving, myrazz.site,
   mriprospectconnect, tenantcloud, propertyware, knock, rentmanager, buildium). Known portal links go straight to their
   backend (`rentcafe_fp_detail`, `resman_portal`, `mri_prospectconnect`, `realpage_oll`, Razz `text_rows`,
   `appfolio_smart`, `buildium_search`, Entrata `/<city>/<slug>/conventional/` -> `entrata_fp_cards`); other pages run
   through the same `detect()`; PDFs go through `pdf_text` (OCR fallback). At most 6 hop pages, never `is_ils`, never a
   locator. An Entrata path on another property's host (template leftovers) is skipped. Never an application, sign-in,
   contact, tour or resident page (`FORM_URL`), and a fetched page that is a password / email form with no $ is dropped.
   Floor-plan / availability / pricing paths first (prospectportal `property_info`, securecafe `floorplans.aspx`); an
   "Apply" link only when its URL is one of those.
2. **Range fallback.** Still no price: `scan_text()` reads the saved pages plus the hop pages for a stated rent ("starting
   at", "from", "as low as", "rates of", "/mo", "per room", a bed type next to a figure) and writes `advertised_range` /
   `advertised_from` rows, one per bed type when the text names them, with the quote in `availability`. Guards: deposit,
   fees, application, pet, parking, "save $X", "up to $X off", specials, sale prices, first-person / review text,
   cross-sell carousels ("other communities", slider text), a lease year older than last year, figures under $300 or
   over $6,000, a range whose top is more than 3x its bottom, and any page with 3+ street addresses (a manager's or
   realtor's list). The pin is `backend: range_fallback` (`params.urls`, `params.base` = the unpriced adapter, which
   wins again once it prices).
3. **Evidence for `no_public_pricing`.** Valid only with a quoted phrase ("call for pricing", "contact us for rates")
   on the home or floor-plans page **and** no portal link. Stored as `no_public_pricing_evidence: {quote, url,
   checked_at}`. `python3 aggregator/no_pricing_evidence.py <campus> [--live] [--write]` rechecks the pins (writes
   evidence only on valid ones). On 2026-12-15 none of the 24 `no_public_pricing` pins had a valid quote: most had a
   portal link or a stated rent.
4. **Refresh.** `refresh_listings.range_fallback_mode()`: an unlocked pin with no priced row gets the range rows from
   its live pages; an unlocked `no_public_pricing` pin is report-only; a **locked pin never does** unless it opts in with
   `params.range_fallback: true` (locked = checked by hand; "Call for pricing" layout pins must not grow prices).
5. **Layout QC (report only).** `layout_qc()` flags "page shows N plan images but rows have no plan names" and "named
   plans on the page, 0 rows" in `coverage_flags` and the refresh report. Fix with named rows, `plan_gallery` or
   `params.unpriced_label`.
6. **Own domain first** (`enrich_site.pick_seed`). When the seed is a corporate or manager page and the roster has a
   URL whose host carries the building's name (thecleotempe.com vs mark-taylor.com), crawl that. A locked `website_url`
   stays. A locator seed goes last when any other URL exists.

<!-- VERBAL NUANCE: -->

### 4y. Brokerage rental lists for condo communities (FIU, 2026-12-16)
- Condo communities have no site of their own; their rents are on public brokerage pages (MLS-fed, "personal, non-commercial use" notice). Elijah approved relaying facts with a link (2026-12-16): community, address, unit, beds, baths, sqft, rent, listing age or status, page URL, brokerage. No photos, descriptions or agent/owner names.
- One adapter per site, one pin per community (`make_pins.py` writes them from `added_buildings.json`). `florida_lux_rentals` reads the site's plain area pages once per run (shared by every pinned community, 4 s between pages), matches rows by address with the shared normalizer `addr_key()` (listing_adapters_extra.py) and returns one row per active unit with its own `source_url` and `source_type: locator`. A community with nothing listed returns no rows; the pin sets `params.empty_ok`, which `listing_post.apply_row_policy` and `refresh_listings.py` honour (no failure stub). Row `source_url`/`source_type` now survive `LA.convert` and `legacy_emit.property_record`.
- County addresses are written "11195 SW 1 ST", "10377 SW 8 TERR", "1121 SW 105 AVE": never compare raw strings; use `addr_key()` (drops ordinals, unifies suffixes and directionals, cuts the unit).
- floridaluxrealestate.com shows only the first 24 listings of a big area (Miami 3,215, Doral, Kendall); paging uses `?next=`, which robots.txt disallows. Its Sweetwater page is complete (5). A unit beyond the first screen is not seen: the row note says so. Building pages exist only for luxury towers.
- Test twice: a community with rentals (Agua Dulce: 2 rows) and one with none (Tamiami Village: 0 rows, not an error).
- Not done yet: adapters for bexrealty.com (listing pages need an MLS number, community pages carry no static list), bogatovrealty.com (/miami/rent/<id>), zilbert.com; condo floor-plan images.

- Internal notice field (2026-12-16): the "personal use notice" text goes in the row field `source_notice` (units file only, never in availability or the csv); wording "personal use notice; relay with link approved 2026-12-16", no person's name.
- Copy-and-compare (refresh_listings.py): a pin whose fetch fails or returns no rows keeps the rows of the previous good run (old scraped_at, QC line) instead of an "(extraction failed)" stub; a pin with params.empty_ok and status ok may return no rows. A stub is written only when there is no good previous run.
- floridaluxrealestate.com: its sitemap (/sitemap/listings-miami-dade-county-rent.xml, ~12,700 property URLs with the address in the URL, old lastmods) loads, but its /property/ pages answered HTTP 429 with a Vercel security checkpoint on 2026-12-16 (no Retry-After): treated as a bot check, nothing further requested. Matched URLs are in data/fiu/cache/flr/matched.json (122, 64 communities) for the day the site allows it.
- **`realvista_rentals` replaced `florida_lux_rentals` on all 165 condo pins (2026-12-16).** realvista.com lists every active Miami / Beaches MLS listing in its sitemap with the address in the URL; robots.txt allows /listing/ and /building/ for Claude, disallows `/*?` and /api/. Facts come from the page's schema.org block (`LeaseOut` = rent, `InStock` = active). First run: 177 rentals in 85 communities (was 3).
- Match every county address: `cache/condos.json` keeps only the 4 most common per community; `condo_addresses.py` writes all of them to `cache/condo_addresses.json` (4,672), which `make_pins.py` uses. Guards: ZIP must agree; "13 St" must not take "13 St Cir".
- Rooms in shared condos are listed as "1 bed" ($875 for 1,170 sq ft): dropped by wording or rent under $1.20 a sq ft. Pending / under contract rentals are not rows.
- `condo_pages.py` writes the permanent building page per community (`condo_pages.json`), used as `website_url` with `website_source_type: locator`. Read only the "in this building" link; the first /building/ link on a page can be a neighbour.
- A condo is released only while it has a rent row, so it can go back to held when its last unit is rented.
- miamicondohq.com (checked 2026-12-16): same MLS feed, 312 listing pages at our condos, 0 not on RealVista; floor-plan pages only for luxury towers; terms restrict scraping and republishing. Links only.
- iconicmiami.net /rentals/ is a 11,182-result MLS search, not own rentals; exclusivepmg.com has no listings page (Home, About, Request a Proposal, Payments, Contact).

- **Past rents (2026-12-16): the way to price condos with nothing for rent.** Many small brokerages use ShowcaseIDX, whose public search has a "Sold" tab that
  also lists rentals as `Rented/Leased`, with rent, date, beds, baths, size, MLS subdivision name and first photo. `aggregator/showcaseidx_area.js <search page>
  <south,west,north,east> <out.json>` reads one map box (max 60 a page, boxes over 400 split in four, 10 s apart as its robots.txt asks, stops at 2 years). FIU:
  contactplatinum.com, 4,980 records. `past_rentals()` in listing_adapters_extra.py turns them into one row per bed/bath type; `realvista_rentals` uses it
  (`params.history_file`) only when nothing is for rent. The file is gitignored. A clone that does not have it rebuilds
  `data/fiu/cache/platinum/area.json` from the public sold search (10s crawl-delay, guest token read from the search page and not stored) and then reuses that file.
  Rows say "rented, not available now", `price_status: past_rent`. Bathrooms in the feed include half
  baths. Other brokerages with the same widget cover other states' MLS feeds; check robots.txt and terms first. We Rent Brickell (werentbrickell.com) opens any
  Miami MLS number as /miami-properties/<slug>-mls-<number>-1/, closed rentals too, but has no list.
- A building link found by street number can be in another city (Marquesa, Pembroke Pines, for a Sweetwater condo): check the city in the link.

- **AppFolio is an approved source** (Elijah, 2026-12-16): a manager's public `<manager>.appfolio.com/listings` page is a property-management system page like Entrata, used for rent
  facts with a link. Its listing terms (appfolio.com/terms/listings) do ban robots; that was raised and he decided to keep using it. Stop at a 403, bot check or login as everywhere.

### 4x. Floor-plan images: capture, contingencies, QC (`aggregator/plan_images.py`, VERSION 10)

Why this section exists: `docs/POSTMORTEM_PLAN_IMAGES_2026-11-24.md`. On A&M, 368 plans across 60 buildings had no
image. The images were mostly in pages we had already saved, but the extractors dropped them.

**Rules**

- Every plan row should carry `layout_image_url`, or a recorded reason why it can't.
- Run every step below in order and stop at the first that passes the gates. No LLM reads. No external browser, VM or
  Chrome extension. Steps marked (HTTP) are plain requests with the full Chrome UA in `plan_images.UA`; a short UA
  gets 403 on some hosts.
- An adapter that has the image must return it. The post-pass is a safety net, not the primary source.

#### A. At crawl time (page discovery, §2e): save what the image steps need

| Step | Method | Notes |
|---|---|---|
| A1 | Save the floor-plans page itself, not just the home page. Find it from the nav link "Floor Plans", then the `FP_PATHS` probes: `/floor-plans/`, `/floorplans/`, `/rates-floorplans`, `/models`, `/apartments`, `/units`, `/availability`. | Brazos Oaks had only `home.html`; its `/floor-plans/` page lists every plan in JSON-LD. |
| A2 | (HTTP) Read `sitemap_index.xml`. If missing, try `/wp-sitemap.xml`, then `/sitemap.xml`. Save every URL under `/floor-plans/<x>/`, `/floorplans/<x>/`, `/floor_plans/<x>/` or `/units/<x>`, plus the `<image:loc>` list for each. | Yoast and Rank Math sitemaps list each plan page with its images (Charleston: `/floorplans/magnolia/` -> `Magnolia-1st-Floor.jpg`). |
| A3 | Keep raw HTML whole. Do not strip `<noscript>`, `<picture>`, `<source>`, `data-*` attributes, or JSON-LD/state `<script>` blocks. | Tower Park's only real `src` is inside `<noscript>`. |
| A4 | Keep the `fingerprint.json` network log; the steps below replay it. | |

#### B. Primary: the leasing platform's own feed (adapter), then structured data

| Step | Source | Field with the image |
|---|---|---|
| B1 | Platform feed adapters (§4 catalog) | `cg_synergy`: `files[].source` (`fileType: Floorplan`); `sightmap`: floor plan image in the unit API; `acc_lightning`; `repli360_feed`: card `<img>`; Entrata `fp-card`: `<a data-url>` (full size) or `fit-in/WxH` img; G5 inventory GraphQL; Knock; RealPage CMS; `jd-fp`. If you add or fix an adapter, map its image field and test it returns images. |
| B2 | schema.org `FloorPlan` JSON-LD (`jsonld_floorplans`) | `layoutImage` per `name` / `isPlanForApartment` |
| B3 | schema.org `Offer` JSON-LD (`jsonld_offers`) | `itemOffered.accommodationFloorPlan.image` |
| B4 | (HTTP) Replay the JSON/XHR calls recorded in `fingerprint.json` (§A4) | plan objects carrying `image`, `imageUrl`, `floorPlanImage`, `layoutImage`, `media`, `files` |
| B5 | Embedded app state in the saved HTML: `__NEXT_DATA__`, `__NUXT__`, `window.__INITIAL_STATE__`, Wix warmup data, Duda collections | plan name next to an image URL in the same object |
| B6 | (HTTP, WordPress) `/wp-json/wp/v2/<plan post type>?per_page=100&_embed` -> `_embedded["wp:featuredmedia"][0].source_url`. Find the type at `/wp-json/wp/v2/types`. | Often not exposed (`rest_no_route` on the Elementor template). Optional. |

#### C. Fallback: the saved HTML (`attach_images` -> `plan_images.find_images`, runs after every adapter)

| Step | Method | Catches |
|---|---|---|
| C1 | `<img>` whose alt or title is the plan name | Tower Park "Floor Plan A", Duda/Wix |
| C2 | DOM card walk: the deepest element showing the plan name, climb to the first plan-like image, stop at another plan's name; duplicate names must also match their sqft | most templates (Elementor, Entrata, Webflow, RentCafe cards, ion, Rise) |
| C3 | Unique beds/baths in the alt text ("2 Bedroom, 2 Bathroom") | Razz unit lists labelled "Unit 132" |
| C4 | Beds-baths in the file name (`floorplan_whitecreek_4-2`). Also drops a pick whose file name disagrees with the plan. | TAMU reslife (captions under the images) |
| C5 | One plan plus exactly one image the page calls a floor plan | Fox Meadows |
| C6 | (HTTP) Follow the card's link to the plan's own page and take that page's plan image. Also used when C2 found a photo. | Charleston Mills |
| C7 | Image URL clean-up before use: largest `srcset` entry (split on ", " because Wix URLs contain commas); `data-src`, `data-lazy-src`, `data-iesrc`, `<source>`; WordPress `-300x300` -> original; Wix `/v1/fill/...` -> original; Uploadcare `/-/preview/...` -> original; relative -> absolute with the page URL; `http` -> `https`; follow redirects to the final URL. | |

#### D. When the page itself is blocked or empty

| Step | Method |
|---|---|
| D1 | (HTTP) Fetch the feed or image host directly; it is usually not behind the site's bot wall (Entrata `medialibrary*.entrata.com`, `resource.rentcafe.com`, `app.repli360.com`, CG Synergy API). |
| D2 | (HTTP) Entrata portal path `/<city>/<slug>/student/` or `/conventional/`, on the property domain and on `*.prospectportal.com`. |
| D3 | (HTTP) The same page from the sitemap's `<image:loc>` list (§A2). The image host is often open even when the page isn't. |
| D4 | (HTTP) Last snapshot from the Wayback Machine (`web.archive.org/web/2026/<url>`) to find the image file name. Check that the image URL still answers today (gate G1). Mark the row `layout_image_how: archived page`. |
| D5 | PDF only ("Download Floorplan PDF", Lark): render page 1 locally (`pdftoppm -png -r 110 -f 1 -l 1`), upload with `upload_listing_image`, keep the PDF as `source_url`. Use this only when no image exists. |
| D6 | Hand-checked override in `data/<campus>/plan_image_overrides.json`, for sites that print the plan name only inside the image (Richmond Ridge). Match on `name_regex`, `sqft` or `beds`; record `checked` and `source`. A person looks; no LLM. |
| D7 | Give up with a reason: record `pricing_only`, `vacancy_listing_photos_only`, `bot_wall` or `no_plan_page`, with the page URL. Rows stay without an image and are not retried every week. |

#### E. Gates every image must pass (no LLM)

| Gate | Rule |
|---|---|
| G1 | `image_gate()`: HTTP 200, decodes as an image, at least 200x150, final URL after redirects. Reads up to 40 MB (some plan PNGs are over 15 MB). |
| G2 | Border uniformity of 0.40 or more counts as a plan (diagrams and 3D renders sit on one flat colour). Below 0.40 counts as a photo. 11-24 sample: 273/273 plans scored 0.43 or more; 9/9 photos 0.35 or less. If a photo-like image came from C2, try C6. If it was only the card's image, drop it. Otherwise keep it and flag `check by eye`. |
| G3 | Reject by file name or alt: logo, icon, `coming[-_ ]soon`, placeholder, `.svg`/`.gif`, cover, exterior, hero, banner, gallery, photo; unless the name or alt says "floor plan". |
| G4 | An image used by 60% or more of a building's plans (and at least 3) is page chrome; drop it. |
| G5 | Beds/baths in the file name must agree with the row (C4 veto). |
| G6 | Before any push to RMR, a person looks at a contact sheet of every new image (labelled grid, as in the 11-24 run). Rows flagged `check by eye` never go up unreviewed. |

#### F. Matching rows to RMR plans when pushing

- Match by plan name with "[Per Installment/Person]" and parentheses removed, plus beds. Also try the version with
  the parentheses kept: "5 Bath* (Standard)" = "5 Bath - Standard".
- Unit rows "Unit 0205 (2 bed/1 bath)" take the image of the plan named inside the parentheses.
- Plan names that the site spells differently ("1x1 Lg" vs "1 Bedroom Large") go to manual review. Don't guess.

#### G. Flags and QC

- `coverage_flags`: `plan_images_missing:N/M`, `plan_images_check_by_eye:N`, `plan_images_error:...`.
- `qc_report.md` should list image coverage per building and for the campus (to do, from the post-mortem).
- Each row records `layout_image_how`: the step that produced it.

## 5. Photos (`aggregator/building_photos.py`, hand kit in `reference/photo_pass/`)

**Automatic part (2026-11-30):** `python3 building_photos.py <campus>` runs 5b–5c and the cover rule of 5e over the
pages the build saved (`data/<campus>/raw/<objectID>/{gallery*,home,amenities*}.html`). When three or more saved image
links are dead (404/403), it re-reads the live gallery and home pages once. Output `data/<campus>/out/photos.json`, every
entry `check_by_eye: true`. First run: UT 116/150 buildings, A&M 137/156. The look in 5d is still mandatory; a 16-photo
sample of UT had 2 lifestyle shots of people and 1 unlabelled rendering. Publish only through
`tools/rmr-building-publisher` (fills an empty gallery or cover, never replaces). FML_Data's UT photos were mostly
Google Places photos (342 of 414); Rebuild takes photos from the property's own site only.

CONFIRMED by test (second-campus pass, 2026-11-16, 162 buildings). 100 buildings had no
property photo. A first pass that read only home pages filled 54. Reading gallery pages and
falling back to a listing site filled 71 (this fallback is withdrawn; see 5b step 5). The remaining 29 each have a recorded reason.

### 5a. What a property photo is

A photo of the place: entrance sign, building exterior, grounds, pool and other amenity
spaces, a unit's rooms. Set `kind` to one of `sign, exterior, grounds, amenity, interior,
rendering`.

Not a property photo, never stored in `photos[]`:

- Floor plans, 3D layout renders, site maps. They belong on unit rows.
- Logos, text banners, pattern backgrounds, promo graphics.
- Stock lifestyle images (people laughing, coffee cups, a bicycle against a wall).
- Staff portraits and team photos.
- The campus, the stadium, the water tower, the neighbourhood, a skyline.
- A photo with a large logo or badge laid over the building.
- Photos of other properties. Manager and realtor sites show their whole portfolio, and
  some property sites still carry image files named after a different property.

Count them separately everywhere. "Has an image" is not a useful number: a building with
six floor-plan drawings and nothing else has no photos. Report `with_property_photo`,
`with_layout_image_only`, `with_nothing`.

Renderings are allowed for buildings not yet open, with "Rendering:" at the start of the
caption. Virtually staged rooms say so in the caption.

### 5b. Where the photos are

In order. Do not stop at the first page that has an image.

1. The gallery page (section 2e). Then amenities, then the home page, then one floor-plan
   detail page for interiors.
2. Read every way a page can carry an image, not just `<img src>`: `srcset` (take the
   largest), `data-src` and other lazy-load attributes, CSS background images, lightbox
   links, and image URLs inside script JSON. Scroll the page first when in a browser.
   Gallery pages on hosted leasing platforms render two or three `<img>` tags and keep the
   rest in script data.
3. Normalise CDN URLs to one full-size variant (about 1,600 px wide). Many CDNs encode the
   crop in the path; a 70 px thumbnail and the original are the same photo.
4. Sister properties on one site: use each property's own sub-page. Use shared photos (a
   shared pool or clubhouse) for both only when the site presents them as shared.
5. **Fallback when the building has no usable site:** its operator's or local realtor's page for
   it. Do not crawl a listing aggregator (Zumper, Zillow, Apartments.com, RentCollegePads, a campus
   directory) for photos. The one exception is the 5f wide pass: a listing-site image reached from a
   Google Images result (1 search, 1 click, 1 right-click), stored with `listing_site: true`. Elijah
   approved that pile for the nine 2026-12-16 campuses on 2026-12-17; ask again before publishing
   it for a new campus. Listing sites stay off-limits for rent, amenities and the website.
   A building with nothing left is recorded with a reason (`no_site_found`, 5e).

**Reaching the pages, in order (stop at the first that yields the building's photos):**

1. The pages the build saved (`building_photos.py`, automatic).
2. The live gallery and home pages over plain HTTP with `common.UA` (automatic when 3 or more saved images are dead).
   A site that resets or 403s here: check the user-agent first (GROKBOT_HANDBOOK, SiteGround 2026-12-13).
3. Headless Playwright for galleries drawn by script: `webtext.fetch_html(url, dir, render="always")`.
4. **Last fallback: Claude in Chrome.** Only for a site every headless route still blocks (Cloudflare "just a moment",
   Entrata / RentCafe portals in the 11-16 pass). Open the gallery page in a new tab, run
   `reference/photo_pass/browser_collect_images.js` (scrolls, reads lazy images, CSS backgrounds, script JSON and up
   to 5 of the site's own gallery links), and hand the result back through `recv_window_name.py` (`window.name` ->
   `http://127.0.0.1:8777/recv`). **Chrome only collects image URLs.** The image hosts are not behind the bot check
   (2026-12-13: Entrata `medialibrarycfo`, RentCafe `resource.rentcafe.com`, americancampus.com, apts247 and Webflow
   all served a plain script, even with a bot user-agent), so `dl.py` / `filt.py` / `sheet.py` download and check them,
   the picks go into `photos.json` by hand, and the publisher writes the URLs. Never download files through Chrome,
   never solve a CAPTCHA, never read a listing site. Several buildings can be split across tabs, one JSON per building.
5. Still nothing: record `site_blocked` (or another 5e reason).

### 5c. Filters before the visual check

- Minimum 500 px wide and 300 px tall. Small condo and owners' association sites top out
  near 450 to 600 px; a 700 px floor drops their only real photos.
- Aspect ratio between 1:1.6 and 3.2:1.
- Drop images that are more than half near-white or near-black (floor plans, logos).
- De-duplicate by content hash, then by a perceptual hash, per building.

These filters only cut the pile. They do not decide what is a property photo.

### 5d. The visual check is mandatory

File names, alt text and captions are not evidence of what an image shows. Make numbered
contact sheets (`sheet.py`) and have a vision-capable reviewer look at every candidate
before anything is stored. In test the look caught, among others: stock people on a third
of sites, a T-shirt shop on a lapsed domain, gambling adverts, a manager's office building,
a neighbouring property's clubhouse set, a tenant's cluttered snapshots, and a building
photo covered by a logo.

When the look shows the site is not this property at all, go back and fix `website_url`
(section 2c). The photo pass is the best website check there is.

### 5e. Selection and done-ness

- No cap (Elijah, 2026-12-16): keep every photo that is truly this building. Order: sign or
  exterior, grounds or pool, amenity spaces, unit interiors. The first one is the cover and must
  be an outdoor shot of this building with no banner or badge over it.
- Target 5 or more non-layout photos per building (the coverage number reported per campus);
  3 is the floor below which a 5e reason is required.
- One outdoor photo of the place matters more than five room shots. If only interiors
  exist, keep looking through 5b before settling.
- Caption each with what it shows ("Swimming pool and clubhouse"), not marketing text.
- Keep `source_url` and `source_type` (`own_site, operator_page`) on every
  photo so a set can be pulled if an owner objects.
- A building is done when it has 3 or more property photos, or a reason from this list:
  `no_site_found, site_has_no_photos, site_blocked, only_layouts, only_stock,
  not_yet_built, wrong_entity`. Fewer than 3 with no reason means the ladder was not
  finished.

<!-- VERBAL NUANCE: -->

### 5f. Wide pass: Google Images contact sheets (last resort, 2026-12-17)
For buildings still under 5 photos after the own site, the manager, brokerages and Bing. Scripts and picks live in
`data/_orchestration/photo_wide/` (`merge2.py`, `fold_listing.py`, `grd*_load.py`, `*.picks`); `aggregator/photo_wide_apply.py apply`
folds `data/<campus>/photos_wide.json` into `out/photos.json` (`wide: true`, no cap per building).
- Query = plain `<name> <City ST>`, or `<street address> apartments <City ST>` for bare addresses. No quotes, no address on named
  buildings: quoted/address queries tripped the captcha sooner.
- 10 tabs, one search each per round, `udm=2`. The captcha came after ~26-40 searches; the person solves it, the agent never does.
  Keep each tab's queue position in sessionStorage; a tab lost mid-run is reopened by setting its position one step back.
- The matcher needs the queue's third field as `"Canonical Name" <street>`; without the quoted name it returns empty sheets.
  Condos and bare addresses often match nothing strictly: use the loose sheet (any row naming the street number).
- Pick from a numbered contact sheet by eye: same building only (exterior, its units, its amenities), first pick = cover/outside,
  certainty `~N`, keep >5/10. Skip when results mix several buildings, show a dorm or hotel of the same name, or a portfolio
  site shows one photo set for two properties (Prime Housing East Lansing: Cedarbrook/Lowebrook).
- After export, read the image file names: apartments.com/forrent "nearby" photos carry the other property's slug
  (e.g. `chandler-crossings`, `jersey-city`) and must be dropped; drop logos and empty placeholders (mapquest `img.p.mapq.st/`).
- Strip query strings before export (the browser extension blocks them). Listing-site images go to the listing pile, folded with
  `listing_site: true` (Elijah approved the pile 2026-12-17; rent/amenities/website still never from listing sites).
- Yield: round 3 searched 130 buildings, 91 got photos (629 images); coverage of 5+ non-layout photos went 92.2% -> 94.5%.
- After that, a plain crawl of the 55 remaining own/manager sites (`photo_wide/sv4/`, kit from `reference/photo_pass/`) gave only
  2 new photos: manager portfolio pages (Prime Housing, CCM Leasing, ARPM, psuhouses, Granite, TLT) repeat one hero image per
  property, already taken. Prime Housing's `alt` text names each property's image, which is how to tell them apart.

- **Scripted crawl + search agent (2026-12-17, kit `data/_orchestration/photo_wide/sv5/`: `crawl.py` → `dl.py` → `filt.py`
  → `sheet.py`, UA = `common.UA`).** Before the Google Images round, crawl each short building's own site and manager
  page. Then one search agent works the rest by eye from contact sheets. Results: 334 buildings, 147 reached 5+,
  1,626 picks, 95 searches.
  - Budget the agent's WebSearch at ~110: buildings with 0-2 photos first, at most one search per building.
  - The agent writes only its own `picks_agent.json` and a `chrome_last_resort.json` (403s, dead sites, robots bans).
  - The main session re-checks every pick before merging: `is_ils`, the campus off-limits list, ≥500 px wide,
    https, not already in the gallery, certainty ≥6. Then it eye-checks a random sheet, appends the picks to
    `data/<campus>/photos_wide.json`, and runs `photo_wide_apply.py apply`.
  - Run `photo_wide/coverage.py` from the repo root (it imports `aggregator/...`).
  - Pella Company pages serve 480×640 portraits (under the 500 px floor): drop them or ask.

### 5g. Same-building identification: the ruthless check (2026-12-17)
Every photo stored must be this building. One wrong photo costs more trust than five missing ones. Applies to every
source (own site, manager, brokerage, Google Images, listing pile). Rules learned from ~2,400 buildings on nine campuses:

**What admits a photo (needs at least one, seen in the image or tied to its page):**
- The exterior matches the building: same massing, storeys, brick or siding colour, window rhythm, balconies, fire
  escapes, cornice, entrance canopy, signage with the name or the street number.
- The page it came from is about this address or this property name (unit ad `.../128-2nd-Ave-APT-B2...`, the
  property's own gallery), and the image fits what the exteriors show (an exposed-brick walk-up does not have a
  glass-tower kitchen).
- Amenities (pool, gym, lounge, courtyard) only from the property's own pages or a page that names it.

**What never admits a photo on its own:** the file name, the alt text, the caption or the search rank. They can
*exclude* or *disambiguate* (below), but a photo goes in only after the look (5d).

**Reject on sight:**
- Same name, different place: a building in another city (The Porch, State College vs Philadelphia/Siena), a dorm or
  campus hall that shares the name (Irvin vs Irvin Hall), a hotel at the same name (Noble House, NYU).
- Same street, different house: realtor results for other numbers on the street (Easterly Pkwy, Irvin Ave).
- Neighbours and context: ground-floor restaurants and shops, the block, aerials and drone shots of the area,
  campus landmarks, skylines, maps, Street View with another building centred.
- Portfolio filler: a manager's office, conference room, team, logo, "Equal Housing" mark, stock people, "#getaroom"
  graphics, the manager's other properties on the same page.
- A gallery that shows several different buildings: common on a manager's or local brokerage's one-site-for-all
  portfolio (UF's Heights College Park, Old Row on 12th, 2026-12-17). Drop the whole set unless captions or file
  names tie a photo to this building.
- Theme and promo images on RentCafe-built sites: `s3/themes/...` backgrounds, "stock imagery" file names, "N weeks
  free" banners, and very wide (about 3:1) slider crops of photos already in the set.
- Mixed result sets: when a search returns three or more different buildings and none dominates, skip the building
  rather than pick the ones that "look right".
- Unit interiors that clearly belong to another building (different window type, ceiling, flooring style from the
  rest of the set, or a staged photo with another city in the file name).
- Placeholders and broken links: `img.p.mapq.st/`, `placeholder_*.jpg`, 1x1 pixels, hosts that refuse hotlinks
  (echofineproperties.com, elementatcelebrationpointe.com; the merge load check drops these).

**Disambiguate with file names and alt text (after the look, before storing):**
- Apartments.com / ForRent "nearby" images carry the other property's slug (`chandler-crossings`, `campus-village`,
  `soho-lofts-jersey-city`, `room-in-shared-...-greenpoint`): drop.
- Portfolio sites name each card in `alt` (Prime Housing East Lansing: `alt="Lowebrook Apartments"`). Use it to
  assign a photo to the right sister property; when a site shows one identical set under two properties with no
  labels (Cedarbrook / Lowebrook in Google results), give neither building those photos.
- Small landlords name files by address (psuhouses `427wb`, `433wb`, `632wc`): match on the number + street code.
  Identical files under two numbers (433wb == 435wb by content hash) count once.

**Address conflicts:** when the photos found are clearly a different record of ours (378 Chateaubleau Villas at
3820 SW 107th Ave returned the Fontainebleau complex = building 377), store nothing and list it for Elijah:
duplicate, wrong address, or two buildings.

**Certainty (`~N` in the picks, `certainty` in `photos_wide.json`):**
| N | Meaning |
|---|---|
| 9 | Own site or manager page for this property, or signage/number visible |
| 8 | Exterior matches across two or more independent sources |
| 7 | One clear exterior match, or interiors from unit ads at this exact address that fit the exterior |
| 6 | Interiors only, address-matched ads, no exterior to compare; or a single loose-sheet match |
| <=5 | Do not store |

**Cover:** the first pick, an outdoor shot of this building. A shot with a "Rented for 2027-28" or similar banner may
stay in the gallery but not as cover. Interiors-only buildings get no cover until an exterior turns up.

**Condos:** photos of other units in the same condo complex are fine (the complex is the building); photos of the
tower next door are not. MLS photos are approved for FIU condos (2026-12-16).

## 6. Final build and QC (`build_json.py`)

Outputs in `data/<campus>/out/`: `buildings.json`, `amenities.json`, `units.json`,
`qc_report.md`. The shapes mirror the three UT catalogs the app reads (buildings, amenity
scores, units).

### Publish gate

A first pass must be clean before it is big. Every building gets `publish_status`:

| Status | When | Effect |
|---|---|---|
| `publish` | Identity verified: a street address, plus an accepted website (2a) or two independent listing sources that agree on name and address | Shown |
| `hold` | Real, but not ready: not yet built or open, or identity verified but nothing else found (no rent and no layouts after the NEW_CAMPUS_RUNBOOK Stage 2b passes) | Kept in the data and refreshed, not shown. Set as `publish_hold` (reason) in `resolutions.json`; `build_json` writes it, the RMR publisher skips it |
| `drop` | Not a building for this product, or cannot be verified | Removed from the output, kept in a rejects file with the reason |

Drop reasons: `no_address_no_source` (a name with nothing behind it after the full ladder),
`duplicate_rebrand`, `locator_or_service`, `non_residential`, `not_housing_hub` (an
institution's dining or services building), `out_of_range`.

An unknown entry does more harm shown than missing. A name with no address, no site and no
listing page is dropped, not published empty. The 150 target in Playbook 1 counts
`publish` rows only; do not pad it with holds or unverified names.

Report at the end of every run: counts by `publish_status` and reason, by `website_class`
and `website_status`, `website_url` values shared by more than one building, and the three
photo counts from section 5a.

Per-building checklist:

- [ ] Name is the building's own, not a unit title or a management company
- [ ] Aliases include former names, the Google name if different, the street-address name
- [ ] Coordinate method is not `pin_unverified`; `coord_review` items were checked by hand
- [ ] The point sits on the residential building, not the leasing office
- [ ] Website is the building's page, not a manager's home page, a directory or a listing
      site; it was fetched this run and its text names the building's address or city
- [ ] At least 3 property photos checked by eye, or a recorded reason; no layouts among them
- [ ] `publish_status` is set, with a reason when it is not `publish`
- [ ] `management_company` is set with evidence, or empty for a condo / an owner-run building (§2f)
- [ ] Amenity count is plausible for the building's size; zero means "unknown", say why
- [ ] Every amenity has a quote and a source URL
- [ ] Rent basis is set on every row; no guessed prices
- [ ] Blocked sites are listed for manual capture

<!-- VERBAL NUANCE: -->

## 7. Run order

```
python3 resolve_website.py --roster <rows.json>    # buildings with no accepted website
python3 enrich_site.py <campus> [roster_file]
python3 enrich_amenities.py <campus> [roster_file]
python3 enrich_listings.py <campus> [roster_file]
python3 build_json.py <campus> [roster_file]
python3 eval_amenities.py <campus> <legacy amenities_features.json>   # UT only
python3 building_photos.py <campus>                  # photos.json; then the look by eye (5d)
python3 refresh_listings.py <campus>                 # first refresh; --retry-failed after a network blip
python3 realvista_amenities.py <campus> --dry        # condos / no-site buildings with no amenities (§3a), then without --dry
python3 management_fill.py <campus>                  # proposals with evidence (§2f), then --apply
python3 profile_gaps.py <campus>                     # what each profile still lacks, source gap vs dropped by the publisher
```

Then put it on the site: `docs/NEW_CAMPUS_RUNBOOK.md` stage 5 (`tools/rmr-building-publisher`; UT uses
`emit_flat_units.py` + `tools/rmr-discrepancy-updater`).

<!-- VERBAL NUANCE: -->

---

# Part 3. Standing rules

Decisions Elijah made during the nine-campus collection (UF, UIUC, Minnesota, Purdue, FIU, Washington, NYU, Penn State,
Michigan State; 2026-12-16/17). They apply to every new campus unless he says otherwise. Each rule names the part and
section where the method lives.

## R1. Data sources

**R1.1 AppFolio is an approved rent source** (decided 2026-12-16). AppFolio listing pages are a property-management
system like Entrata: their public listing endpoints are a reliable source of rent, availability and unit photos for the
manager's own buildings. The AppFolio terms ban on automated access is known and was weighed; do not flag it again.
Method: Part 2 §4 (AppFolio adapter).

**R1.2 Condos are in scope at every campus.** Students rent condo units at every campus (UT's are priced from Uptown
Realty's listings). Find the condo complexes students live in (Part 1 Source 3), price them from local realtors and
brokerages that show rents publicly (Part 2 §4y), and hold an unpriced condo (`publish_hold`) rather than drop it. Main
campus only: a satellite or medical campus is out unless the campus config says otherwise (FIU = Modesto Maidique only).

**R1.3 Off-limits sites.** A site whose terms or robots.txt forbid this use is not a data source. Before using a new
site, read its robots.txt and terms. When a site is off-limits:
- record it in `data/<campus>/off_limits_sites.json` (`{"sites": [{"host", "status": "off_limits", "why", "buildings"}]}`)
  and list it for Elijah, who decides case by case;
- take no rent, amenities or website from it;
- photos only, and only as a local download to `data/<campus>/local_photos/<objectID>/`, each file labelled with its source
  page, never published from there without Elijah's OK;
- a 429 means slow down, not retry harder.
- every refusal also goes in the agent's `blocked_*.json` (host, what blocked, example URL, buildings, what it would
  give). `aggregator/blocked_sites.py` merges every campus's records into `data/_orchestration/blocked_sites.md`, the
  list Elijah uses to ask sites for permission. Refresh it at the end of each campus.
- **The switch** (2026-12-17): `data/site_permissions.json` lists every host with a robots.txt or terms ban.
  - `enabled: false` makes `common.http_get`, `webtext.fetch_html`, `listing_adapters._run` and
    `locked_scrape.scrape_property` refuse that host and its subdomains. The weekly refresh keeps the last good rows.
  - To turn a host on: write the owner's OK in `permission` (who, date, how), then set `enabled: true`.
  - `aggregator/block_check.py --probe` records `scrape_possible` and `route` for each host (one request per step,
    nothing stored), so turning one on needs no further testing.
  - Technical blocks (403, bot check) are not switched off. `block_check.py` re-tests them with the UT ladder (UA →
    curl → shared scrape Chrome), and `--pms` runs the buildings' own pins or the PMS readers `detect()` finds.
  - A host that still shows an interactive check needs Elijah to clear it once in his Chrome, or the site to
    allowlist us.

## R2. Photos

**R2.1 Target and cap.** Aim for 5 or more non-layout photos per building, no upper cap: keep every photo that is truly
the building (Part 2 §5e). Report per campus the share of buildings with 5+; fewer than 3 needs a §5e reason.
Count with `aggregator/photo_wide/coverage.py`.

**R2.2 Listing-site photos: last resort, flagged.** After own site, manager, brokerage and the Google Images pass, a
listing-site image is allowed only when it is one Google search, one click to enlarge and one right-click to copy the
image address away. Store it with `listing_site: true` in the listing pile
(`data/<campus>/private/photos_listing_pile.json`); fold it in (`aggregator/photo_wide/fold_listing.py`) only after
Elijah approves that campus's pile. Approved for the nine campuses above on 2026-12-17. Listing sites stay off-limits for
rent, amenities and the website. Method: Part 2 §5f; identification rules: Part 2 §5g.

**R2.3 Tools.** The wide pass lives in `aggregator/photo_wide/` (README there): coverage count, Google Images browser
helpers, transcript loader, merge, listing fold. `aggregator/photo_wide_apply.py apply` writes `out/photos.json`.

## R3. Names and aliases

**R3.1 Reddit nicknames are aliases.** Every nickname or short form students use on Reddit for a building goes into that
building's `aliases`, so search and autocorrect find it. Part 1 §3, Source 5.

**R3.2 Renames keep the old name.** When a building is renamed to its current or official name (with Elijah's OK), the old
name goes into `aliases` and the alias notes. Part 1 §3.

## R4. Browser and fetching

**R4.1 404 or dead deep link: navigate, don't give up.** When a page 404s, open the site's home page in Claude in Chrome and
reach the page through its own menus and search. Still stop at bot checks, logins and CAPTCHAs (Part 2 §5b ladder).

**R4.2 The Chrome extension withholds query strings and cookies.** Any tool output that looks like a URL query string or a
cookie is blocked. Do not work around it: strip query strings (`u.split('?')[0]`) before printing, and move long results
out of the browser as page text blocks (`MARKER n ... END n`, read with get_page_text, loaded by
`aggregator/photo_wide/load_dump.py`) or through `window.name` + `reference/photo_pass/recv_window_name.py`.

**R4.3 Old Reddit pacing.** Open old.reddit.com first so the person can confirm the login. Run several Reddit tabs at once,
each paused between requests, rather than one fast tab. On a rate limit stop all tabs, wait, and resume a notch slower;
raise the pace again only while no limit appears. Part 1 Source 5.

**R4.4 Scripts in a page through Claude in Chrome** (the 2026-12-17 captures).
- **Getting results back.** `javascript_tool` returns only about 1,000 characters. Have the script write compact JSON
  into the page between markers (`FMLJSON` … `FMLEND`) and read it back with `get_page_text`. Keep it small: plans as
  arrays, the largest size of each photo only, file paths instead of full URLs.
- **Wrap the script as `await (async () => { ... })()`.** Without the `await`, the tool returns `{}`.
- **Redirects.** A batch of steps stops when the page moves to another domain (securecafe.com to a property's
  `*.rentcafe.com` portal). A property's own portal (`<property>.rentcafe.com`, `securecafe.com/onlineleasing/...`) is
  its leasing software and may be read. RentCafe's own search site (`www.rentcafe.com/apartments/...`) is a national
  listing site and may not. `common.is_ils()` does not tell them apart: RentCafe is not in `ILS_HOSTS`. Check the
  host by eye, then send the steps again on the new page.
- **Lazy-loaded galleries.** They give 42-pixel placeholders until they are scrolled into view. Take photo URLs from
  the network log (`read_network_requests`) or scroll first. Check the sizes before saving.
- **Before capturing, check what the building already has.** Two of the 12 captured buildings were already priced by
  a working scraper, and their captured rows had to be removed.
- **Closing tabs.** Close only the tabs you opened, by the tab ids you recorded. Never close tabs by matching a
  hostname: on 2026-12-17 that closed an unrelated chat-widget tab.

## R5. Long runs

**R5.1 Resume after a usage-limit reset without asking.** A long collection run that stops at a usage limit sets a
recurring check-in and resumes its agents by itself once the limit resets. Spending caps (Google Places $30 per
campus), approvals and every decision listed in the collect prompt still wait for Elijah.

**R5.2 How many agents at once.** About 8 helper agents plus the main session, which merges their output and does the
eye-checks. Split the work by kind of gap and by campus group, e.g. photos ×2, amenities ×2, management ×2,
rent + plan images ×1, websites ×1. Then one Chrome agent runs alone at the end on everyone's Chrome lists.

What caps the number:
- **The usage limit is shared.** More agents finish sooner but spend the same tokens, so the limit comes sooner. One
  photo agent: 334 buildings, 36 min, 326k tokens.
- **WebSearch:** keep ~110 searches per agent. It isn't known whether the cap is per session or per account, so watch
  the first agents' counts.
- **One Chrome window:** only one agent may drive Chrome.
- **One slow worker per host:** RealVista at 2 s, the brokerages' area pages. AppFolio portfolios and own sites are
  different hosts, so those can run in parallel.
- **Merging:** each agent writes only its own JSON. The main session alone writes `out/*.json`, `photos_wide.json` and
  the roster files.

Beyond ~8, the limit, the search cap and the merge become the bottleneck. Below ~4, the gap pass takes hours.
