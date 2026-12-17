# Brief: double check of buildings with no site or no rent (2026-12-15, night)

Elijah: "make sure that the back ups and double checks and extra searches are made for all the new campuses and even some of
the old ones ... to really make sure no site can be found." So a "not found" now needs proof that the search was thorough.

The rules, sources, identity checks and verdicts of `2026-12-15-deep-pass-brief.md` all apply. This brief adds to them.

## Worklist
`cd aggregator; python3 double_check_list.py <slug>` writes `data/<slug>/double_check.json` (needs out/buildings.json and a units file).
Priority 1 = no website and not found or never searched; 2 = no website, manager known; 3 = has a website, no rent. Work in that
order. `search_must_be_redone: true` means the last verdict rested on a search method we may not use: start it from zero.

## Each building needs ALL of these before it may be called "not found"
1. WebSearch `"<name>" <college>` and `"<name>" <city> apartments`.
2. WebSearch the street address in quotes, with the city.
3. Each alias or old name, if there is one; otherwise the name with "apartments" / "condos" / "townhomes" changed.
4. A known manager or owner: their own site, whole portfolio and portal, next year's pre-leasing page included. If none is known,
   the county parcel or rental-licence record for the owner, then a search for that owner.
5. A listing site seen in the results may give a new name, manager or phone as a lead. Search that lead. Never take a rent, photo,
   amenity or website from it.
6. For condos: local realtors' own rental pages. Read robots.txt and the notice first. Last: a local locator (`source_type: "locator"`).
Stop early only when a proven source with a current rent is found. For priority 3, start on the existing website and its portal.

## Search budget
WebSearch is shared by every agent in this session and refills slowly. Use mode "standard"; "extended" only for a priority 1
building that standard searches left empty. When the budget runs out, do not wait and do not use another search engine in any way
(no browser, curl or reader service): do the steps that need no search, mark the rest `not_searched`, and say so in the report.
`not_searched` is honest; "not found" without the steps above is an error.

## Websites
Plain HTTP first, then `aggregator/render_clean.js`. `export FML_STOP_AT_CHALLENGE=1 FML_ALLOW_HEADED=0` for any other reader. Stop at
any bot check or CAPTCHA (`blocked`). Respect robots.txt and "personal, non-commercial use" notices. No Google API, no forms, no logins.

## Output, saved after every 5 buildings
`data/<slug>/double_check_results.json`: the deep-pass fields plus `steps_done` (list of the numbers above) and `searches` (exact queries).
Research only: change no config, roster or out/ file. Duplicates, non-rentals, renames and address mismatches are Elijah's to decide.

## Automatic check (added 22:00)
`cd aggregator; python3 double_check_verify.py <slug>` must show "not earned 0" before you report. A `not_found` or `manager_known_no_rent`
needs steps 1-4 really done and at least 3 different searches (priority 3 with a website: at least 1). List a step only if you did all of it;
a building that is partly done is `not_searched`, with its notes kept. Never raise the counts by editing `steps_done`.

## A price must belong to this building and be current (added Dec 16, 2 am; both were real errors)
- Header, footer and banner offers appear on every page of a manager's site: the $785/person on MHM's page for 311 E Clark was for two
  other buildings. Open a second page of the same site; if the same price is there, it is not this building's price. Parking rates are not rent.
- A page with no date, an old footer year or a past month ("September") is not a current rent, above all when the manager's live feed has
  no unit there. Record it as a lead with `price_is_current: false`, never as `priced_source`.
- A search that WebSearch refused (budget used up) does not count and is not listed in `searches`. The main session audits the list against the
  searches that were really answered.

## Clarified 2026-12-16: priority 3 (the building has its own website)
One answered search that names the building together with its address (or its manager) and the city or college covers steps 1 to 3; add one for an alias
if there is one. Step 4 still has to be done for real: the building's site, its floor plan page, the manager's portfolio and every page of its portal
were opened. If a site or portal failed to load or refused, step 4 is not done: verdict `blocked` (refused, bot check) or `not_searched` (failed to load),
with the reason. All campuses use this same rule. Buildings without a website still need 3 searches.

## From Elijah, 2026-12-16: 404 pages and condos
- **404:** do not stop. Open the site's base address with Claude in Chrome and go through its menus normally to find where the page is now. Missing
  pages only: at a bot check or CAPTCHA still stop, decline cookie banners, submit no forms.
- **Condos students live in are wanted**, as at UT (priced from local realtors such as Uptown Realty). One row per community. Price from local
  realtors', brokerages' and managers' own rental pages, after reading robots.txt and the notice. A real community without a usable rent is held, not dropped.

## Rule change from Elijah, 2026-12-16 (all campuses)
- **Personal-use notices no longer rule a site out.** Public brokerage, realtor and manager pages whose notice says "personal, non-commercial use" (MLS-fed pages included) may be used. Facts only: address, unit, beds, baths, sqft, rent, date or status. No listing photos, description text, or agent/owner names. Floor plan drawings may be stored as image URL + source page.
- Every such row carries `source_url` (exact page), `source_type: "locator"` (or manager) and `source_notice: "personal use notice; Elijah approved relaying with a link 2026-12-16"`, so all of them can be found or removed together.
- Extract first, with a named reusable adapter (like `uptown_realty`) pinned in listing_config.json. If a page opens normally but cannot be parsed, a temporary Claude in Chrome screenshot is allowed; mark it not refreshable and delete it after checking.
- **Off-limits sites: look whether it is possible, then Elijah decides.** Off-limits = terms that expressly ban bots, scraping or copying; robots.txt that disallows us; a refusal (403); a bot check or login. Do NOT take data from them. Record in `data/<slug>/off_limits_sites.json`: host, why it is off-limits (quote in short), whether the page opens normally in a browser, whether rents are visibly shown, how many of our unpriced buildings it would cover, and another source if one exists. At most one normal page view per site; none where robots.txt disallows it or where it already refused us.
- Never, whatever the answer: getting past a bot check, CAPTCHA, login or refusal.
- Unchanged: listing sites (Zillow, Apartments.com, StreetEasy and so on) are leads only; live campuses (texas_am, ut_austin) get research files only; nothing is published without a separate OK.
- **Step 4 means the floor plan / availability pages, not the home page.** A rent on the building's own page that "was not read into rows" is `priced_source`, never `manager_known_no_rent`.
