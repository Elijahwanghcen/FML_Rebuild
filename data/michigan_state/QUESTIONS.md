# Michigan State: open questions for Elijah

## 1. DTN Management (about 60 buildings, 42 without rent): its lease portal shows a bot check, so most rents are missing
- Evidence: dtnmgt.com (one plain request, 2026-12-15) and the first securecafe.com portal page (one request, 16:20) both answered with a check page. Neither was tried again; every securecafe.com / rentcafe.com address is refused by my scripts.
- What was read instead: each DTN building has a site of its own that loads normally. 21 of them are read from a public unit map (SightMap); those with open units have live rents, layouts and plan images. The others name their bed types but print no rent (two have a rent from a DTN banner naming them: Park Place $847 and Trowbridge Lofts $862 per person). DTN's 2026 living guide was read in full: layouts only, no rent.
- Recommendation: Elijah opens the portal pages of the buildings without rent in his own Chrome and saves them, or they go out with layouts and no rent.
- Americana has two DTN sites (liveamericanaapartments.com, 233 River St; americanabapartments.com, 1128 Victor St). Kept as one building. Recommendation: split only if students treat them as two.

## 2. MRD Apartments (mrdapartments.com): bot check, not read
- Evidence: one plain request on 2026-12-15 got HTTP 403 "Just a moment...". Not retried. Google lists it at 321 Woodland Pass, East Lansing (184 ratings), so it is a manager with several buildings.
- Recommendation: same as question 1 (Elijah saves the pages, or the buildings stay held).

## 3. Other sites that showed a bot check: not read, 18 buildings held
- One plain request each on 2026-12-15 (Motor Wheel Lofts: its lease portal, 2026-12-16) got a "Just a moment" / challenge page; none was retried or opened another way. Full list with time and URL: `data/michigan_state/blocked_hosts.json`.
- Near campus: MRD, Stoddard Student Living Center, Hillcrest Village, Hidden Tree, Raleigh House, The Tower / The Gates / The Manor (choosefoundation.com).
- Further out: Coolidge Place, Homestead, Castle Pointe, Ashton Lake, Pacific Flatz, Hamilton Trace, Nemoke Trails, Trappers Cove, BLVD West, Motor Wheel Lofts (its own page loads; only its lease portal is checked).
- The manager's own site was tried as a second source where the manager is known. It worked for SkyVue, Campus Village and The View on Collins (Greystar) and Blue Spruce (Morleigh). It did not for Hidden Tree, Nemoke Trails and Hamilton Trace (Monarch, check page) or Trappers Cove (Edward Rose, check page).
- Disclosure on choosefoundation.com: an ordinary page load worked at first; a browser load was then refused, and one more plain request (made to tell a missing page from a refusal) got the challenge. Nothing since.
- Recommendation: Elijah saves these pages from his own Chrome, or they stay held.

## 4. Student co-op houses: how small is too small?
- Spartan Housing Cooperative has 14 houses by campus, open application, all listed. Two are small: Toad Lane (5 members) and Miles Davis (6). Recommendation: keep all 14, they are one organisation with the same contract. Shire (5473 Okemos Rd) and the other community houses are left out as far or house-sized.
- Montie House (548 MAC, an independent co-op, not Greek) is held: it has no site, and Spartan Housing Cooperative says the only way to reach it is in person. Recommendation: keep it held.

## 5. Owner-sold condo blocks beside campus
- Albert Place (600 Albert, 36 unit parcels) and 220 MAC (38). Each unit has its own owner; no rental office found. Searched again 2026-12-16: units for sale and listing sites. Only one local realtor's rental feed (First Choice Real Estate) was read; others were not opened. Recommendation: keep both held, publish if a manager with live listings turns up.

## 6. Rental licence list
- East Lansing licenses rentals, but no downloadable list was found on the city's rental pages; the city map server times out. Unit counts therefore come from managers' own lists, and the county parcel layer only confirms "commercial apartment" parcels. A list could be requested from the city (Elijah's call).

## 7. Near-miss buildings named on Reddit
- Added (within 6 km, own site or manager page, named by students): Trappers Cove, Knob Hill, Tammany Hills, BLVD West, The View on Collins, Motor Wheel Lofts, Prudden Place, Marketplace, Fountain Place. The last four are in or beside downtown Lansing, which I had left out before students named them.
- Left out, within 6 km but named only in r/lansing: Briarcliffe (5.9 km, 195 Google ratings), Holmes St School Apartments (4.3 km), REO Gateway (5.8 km), Stadium District, 821-829 E Shiawassee (4.9 km; Morleigh's page for it is empty). Morleigh also prints rents for 906 and 911 E Shiawassee (4.8 km, $699 to $995), which no student named.
- Left out, over 6 km: Elevation in Okemos (6.2 km), Ferris Park Towers (6.3), Lakewood in Haslett (7.3), Kaynorth (7.9), Woodland Lakes (7.8), Willoughby Estates (8.7), Somerset Park (8.6) and farther.
- Recommendation: add Briarcliffe and Elevation if the area is ever widened; leave the rest out.

## 8. Apartment parcels near campus with no known name or manager
- The county layer marks these as apartment parcels, but no site, manager list or directory entry names them, and they were NOT searched one by one: 227 Bogue, 125 Stoddard, 855 and 710 Grove, 303 and 110 Oakhill, 215 River, 118 Woodmere, 317 and 229 Burcham, 921/941/955 Abbot, 920/940 S Harrison, 111 Cowley, 518/528/605/616 MAC, 408 Ann.
- 905 Coolidge Rd, Lansing, came up late as a lead (listing sites: 11 units, "905 Coolidge LLC"; the county marks it as apartments). Not added.
- Recommendation: leave them out until a name or manager is known; the city's licence list (question 6) would settle most of them.

## 9. Identity calls that are Elijah's
- Stoddard Student Living Center (4908 S Hagadorn): the county record gives The Church of Jesus Christ of Latter-day Saints as owner. It may be a faith house, which would stay out. Its site shows a bot check. Held.
- 3225 and 3227 Holiday Dr: Google says Brentwood Place, the county owner (Wilshire 23 LLC) and listing sites say Wilshire Apartments. I used Wilshire Apartments. Held for lack of a rent.
- Kimberly Dr: Morleigh places Kimberly House at 1111, so the buildings at 1019-1029 became a separate row under the name Google gives, Jack Larson Apartments. Held.
- Milford Apartments (126 Milford St) is called Millford Arms by listing sites. Held.
- Chateau Apartments (2934 Mt Hope) was left out: an owner-sold condo block.
- Cedarwood Townhomes: the roster had no address and MTH Management's website. MTH's feed has nothing there. Listing sites and the county parcels put Cedarwood at 2158-2198 Regency Dr, East Lansing (condo parcels; about 17 of 21 belong to Cedarwood Enterprises LLC, the rest to private owners). I filled in that address and 21 units and removed the MTH site. Held. Please confirm it is the same place.
- Arbor Forest Apartments: its web address is now a GoDaddy parking page, so I removed it. Held.
- Wedgewood (308 E Michigan) and River House (204 River): the county owner is a private owner, so I did not search the owner's name. That is the one step left; both stay `not_searched` and held. Recommendation: leave it there.
- "The Lodges" in student threads means The Lodges of East Lansing, while DTN has a small building named exactly The Lodges (3120 Holiday Dr). Thread counts go to the large one. Recommendation: let "The Lodges" find both in search.

## 10. Rents that are current but not from a live feed
- Morleigh (10 buildings, among them Blue Spruce, MadGrey, Kimberly House, Senate Place, Amber Square) prints rent ranges on pages last changed in February 2026. That is within the 12-month rule, but they are not a live feed. Recommendation: publish, and read them again at the refresh.
- Motor Wheel Lofts prints an undated $1,450 to $3,250. Not used; held.
- Three more first-party rents were opened 2026-12-16 and not used; these buildings go out with layouts only. Lake of the Hills: one undated range for the whole property, $1,145 to $1,575 (page last changed August 2025). Montgomery Court: $750 to $1,000, but its live availability page says it has no vacancies. Kimberly Square: $1,200 for its 2 bedroom, page last changed 2025-09-19, three months past the 12-month rule.
- Recommendation: leave all four blank, or ask the managers.
- The Gillespie Company (Avenue Flats, The Venue, Provident Place) prints no rent and sends applicants to a listing site. Held.

## 11. Sites that are off-limits under the rule of 2026-12-16 (full list: `off_limits_sites.json`)
- Hub on Campus (Core Spaces): the page opens normally and shows a rent per person for each floor plan, for Fall 2027. Its terms ban robots and scrapers, so none was taken. One yes prices the building.
- Already in our files, read on 2026-12-15 before the rule, from sites whose robots.txt does not allow ClaudeBot: Prime Housing Group (8 buildings, 7 with rent), Hagan Realty (7, 2 with rent), The Quarters and The Cottages (layouts only), Timber Lake and Stonehedge (both with rent). That is 11 priced buildings. Nothing was removed.
- Recommendation: decide whether these stay. Until then do not publish them and do not read those sites again at a refresh.
- Only robots.txt was checked for all our sites; the terms of use of the other sites were not read.
