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
pricing. 4 are far out (Oak Park, Avana, Mosaic at Mueller, Waterloo Flats): held for Elijah.

The other 26 were re-scraped on 12-03 and added with `add_listing_record` (building, cover, gallery checked by eye,
amenities), named like their community profiles where one exists (Hive Red River, Volume Apartments, Eastwood
Apartments, Star West Condos, Rio Grande Square Apartments) so student reports line up. Their plans went through the UT
updater (dry run -> 23 building approvals -> apply): 85 plans, 24 buildings with a "from" price. Fountain Terrace (all
plans sold out, no price) and North 40 (RentCafe bot wall) have the building only. Whitis Lofts photos were stock
pictures and were all rejected; Metropolis lost 3 (other towers, a rendering).

Weekly: `aggregator/emit_unlocked_flat_units.py ut_austin` makes their flat units (same ids as published); merge with
`emit_flat_units.py`'s file before the updater (GROKBOT_HANDBOOK §6).
