# A&M floor plans: fresh refresh and fill, written to the site (2026-12-03)

Asked: fill out A&M's leases (floor plans, prices, plan images) on Rate My Rent as far as possible. Every write went through
`tools/rmr-building-publisher` (one approved building per `update_building`), approved in chat by Elijah on 2026-12-03.

## On the site, before and after

| A&M (147 profiles) | Before | After |
|---|---|---|
| Buildings with floor plans | 113 | 120 |
| Buildings with at least one price | 90 | 100 |
| Advertised plans (not "No longer advertised") | 845 | 912 |
| Plans with a price | 668 | 760 |
| Plans with a plan image | 771 | 848 |

## What was written

- Refresh 2026-12-03: 106 of 113 configs ok, 968 rows. 69 + 6 buildings updated from it (prices, ranges, availability,
  images, 60 new plans, 17 duplicate plans removed, 25 plans marked "No longer advertised").
- New sources (buildings with no plans or stale plans): The Penny (Entrata "Apply" portal, 17 plans), The Halston (11,
  Chrome capture), 21 Gramercy (24, no public prices), Madison Pointe (5, Yotta/Adara portal, Chrome capture), The Reserve
  at College Station (5, `bullet_cards`), University Heights (5), Lofts at Wolf Pen Creek (Entrata portal, +12), Lory of
  College Station / Lory of Bryan / Hunters Point (`bullet_cards`), Global College Station (Entrata, headless only).
- 14 plan images found on live plan pages and checked by eye (Park West 5, Sundance 3, Harbor, Stack, Global, Lofts,
  University Heights 2); 5 rejected (4 exterior photos, 1 wrong layout).
- Photos: Gables cover only. North Ramparts and SOHO photo candidates rejected (realtor slides; other properties and an
  AI-generated image) and now filtered by name.

## Publisher fixes (why 25 buildings were held)

- Rate tiers in parentheses are one plan on the site, shown as a range, unless the site already keeps that variant as
  its own plan (Hudson "Standard"/"XL", Redpoint "Cottage").
- Exact duplicate plans (pushed twice in November) are removed before matching (Domain Northgate 11, The Ridge 4).
- Matching order: hand matches, exact id or label, then fuzzy (plan code, beds + sqft with words like Premium/Elite
  agreeing, label prefix), then the one plan left per bed count. Studio 0 vs 1 bed matches by name.
- Per person: tagged when rents fall at every step up in beds (3+ bed counts), never for vacancy lists.
- Vacancy lists (AppFolio, one row per open unit) never flip plans; "Unit 0205" rows don't count toward the flip hold.
- Kept on the site: a more specific availability than a bare "Available", a range that already carries its special, a
  half bath a feed rounds away, sqft when a feed gives one bedroom's share.
- JSON labels (`{"name":"B2",...}`), "— HOME 405" suffixes, marketing lines ("The home", "In every home"), and "coming
  soon" images are dropped; an add needs beds or a rent.

## Still open

- Frozen captures (re-capture in Chrome to update): The Halston, 21 Gramercy, Madison Pointe, plus the earlier A&M rescues.
- No public prices (plans only): the liveat…collegestation.com group (Scandia, Arbor Square, College Main, Parkway Circle,
  Redstone, Walden Pond, Villa West), Gables, Element, Sonoma, Caprock, Berkeley, Cedar Creek, Falcon Point, Lory of Bryan.
- No plans: 17 condos with no public pricing (realtor pages); Eastmark (Entrata shows names only); Huntington (DTI page
  404); Northgate Villas (RentMaroon has no listings); Aggie Villas (broken SSL); Country Place (2018 page); Landmark on
  Longmire (login wall); Verve (domain dead); Forest Pines, A&M Courtyard (no website).
- Held on purpose: Lark Northgate, The Rise, Harbor (feed shows only part of the plans), Sausalito (its live profile
  carries Sundance's plans: move them to Sundance by hand), Saddlewood and Sterling (feed has no prices).

## UT: the buildings Rebuild found, added to the catalog (same day)

Of the 40 UT buildings Rebuild scrapes that FML_Data did not, 7 were already in the catalog under another name or
address (Hilltop ATX = Hilltop, Envoy West Campus = Envoy Apartments, The Block Rio Grande = The Block on Rio, The Block
on 23rd = The Block 23, Tree House = Treehouse Condominiums, Texan West Campus = Texan & Vintage West Campus, Littlefield
House = Littlefield Apartments): marked `duplicate_of` in `listing_config.json`, not added. 3 condos have no public
pricing. 4 are far out (Oak Park, Avana, Mosaic at Mueller, Waterloo Flats): added 2026-12-06 after Elijah said yes (19 plans).

The other 26 were re-scraped on 12-03 and added with `add_listing_record` (building, cover, gallery checked by eye,
amenities), named like their community profiles where one exists (Hive Red River, Volume Apartments, Eastwood
Apartments, Star West Condos, Rio Grande Square Apartments) so student reports line up. Their plans went through the UT
updater (dry run -> 23 building approvals -> apply): 85 plans, 24 buildings with a "from" price. Fountain Terrace (all
plans sold out, no price) and North 40 (RentCafe bot wall) have the building only. Whitis Lofts photos were stock
pictures and were all rejected; Metropolis lost 3 (other towers, a rendering).

Weekly: `aggregator/emit_unlocked_flat_units.py ut_austin` makes their flat units (same ids as published); merge with
`emit_flat_units.py`'s file before the updater (GROKBOT_HANDBOOK §6).

## 2026-12-06 follow-up

- The 4 far-out UT buildings went in the same way (catalog 175): Oak Park 6 plans, Avana 4, Mosaic at Mueller 3, Waterloo Flats 6.
- `emit_unlocked_flat_units.py` now (1) names RentCafe "Floorplan 4724968" plans by beds/baths, (2) marks a building
  whose every row says "none available" as "No units open now", (3) drops a layout image shared by plans with
  different bed counts, (4) flattens line breaks in addresses.
- (3) caught a live mistake from 12-03: all 11 Elle West Ave plans showed one living-room photo as their layout. Removed
  with `update_listing` (layout_image_url null). Lesson: look at plan images per building, not one sample.
- A&M refresh 12-06 (115/123 ok, 1,129 rows): only 17 buildings changed since 12-03. Written: 12 (Apex 16 prices, Ever
  16 plan images checked by eye, Aspire/Z Islander/Junction/Fifteen12/Parcside/Regency/Thomas Park prices, Asher
  sold out, Berkeley 1x1 no longer advertised + new 2x2 image, Holleman source link). Not written: Lark (held, partial
  feed), Campus Village (feed sqft unreliable, no price change), Limestone (new image links 404), Gateway Villas (sqft
  from a vacancy list of houses), Pershing Pointe (whole-house AppFolio rents tagged per person by its config's
  `rent_basis`: fix the config before adding plans).
- `publish_buildings.py plan --units` with a relative path crashed after the whole live read: now resolved first.

## 2026-12-11: UT scrape speed and the last FML_Data pieces

- Why 12-06 took 85 min: the lid closed at 19:30 on battery; the Mac slept except 45-second maintenance wakes. Awake
  time was 25 min, and on the 143 buildings both scrapers share Rebuild took 14.2 min vs FML_Data's 15.5 (09-29 log).
  Rebuild was never slower per building; its extra time was the 40 extra buildings (Elle West 9 min).
- Speed-ups: 4 servers at once (`--workers`), queued by server IP (100 hostnames = 48 servers: 12 Entrata sites on one
  IP, 4 sites on one SiteGround IP), Elle West 551 s -> 64 s (`jonah_paced`, same parser), `caffeinate` + battery
  warning. Full run 6.9 min. First version queued by hostname and SiteGround blocked the scraper: fixed.
- Failures handled in order (retry, cheap fix, Chrome last): Yugo x4 fixed for good (`yugo_rsc`); SiteGround x4,
  Westside x2 (520), North 40 (one plan, "No Availability"), Villas on 26th (new Entrata template, now priced) captured
  in Chrome as one-day patches (`aggregator/chrome_rescue_patch.py`). Left: 1883 at Montgomery House (page removed).
- Ratings and walk times moved off FML_Data: `aggregator/places_enrich.py` (handbook §6). 135 ratings written live;
  walk tables for 56 buildings are a rate-my-rent branch (`elijah/walk-time-edits`, not pushed).
