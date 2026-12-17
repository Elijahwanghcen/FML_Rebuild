# Questions for Elijah (washington)

Each question has a recommendation and says what is used now.

## Q1. University-owned apartments
- Nordheim Court (5000 25th Ave NE) and Radford Court (6301 65th Ave NE) belong to the University but lease through their own sites. Reddit names both in 8 threads. Both sites also show a check to automated visits.
- Laurel Village (4200 Union Bay Pl NE, 341 units) is the University's family housing. It is left out.
- Recommendation: keep Nordheim and Radford, since students compare them with private buildings; leave Laurel Village out.
- Now: Nordheim and Radford are in the roster on `publish_hold`.

## Q2. Income-restricted buildings students name
- Cedar Crossing (2 threads) and Arbora Court are named on Reddit. Both have income limits, so both are out under the default rule.
- Reddit's "Cedar" (5 threads) is the University's own Cedar Apartments. The private Cedar Apartments (4262 8th Ave NE) gets no credit for it.
- Single income-limited apartments (Seattle's MFTE and MHA programs) were dropped from ten market-rate buildings: OWL, Augusta, Vida, Eleanor, Maude, Centerline, Fireside Flats, NORA, Metro 5000 and the other Vellum houses.
- **New, Dec 16:** every current ad for Track 66 (838 NE 66th St), Brooklyn 65 (1222 NE 65th St) and Luna (6921 Roosevelt Way NE) says the building is income-restricted (50 to 60% of the area median). They had been counted as priced. They are now held, like the others.
- Unit 507 at Portage Bay Flats was dropped: the manager's page marks it MFTE, the ad does not.
- Sora (4239 8th Ave NE): its ads say "This MFTE Community" but state no income limit for the units shown. Its three rents ($1,195 to $1,425) are kept. **Question:** keep them?
- Recommendation: keep these choices.

## Q3. Walk geofence
- Edges: 15th Ave NE, NE 45th St, Montlake Blvd NE, NE Pacific St. Health sciences and the medical center (south of Pacific St), west campus and the stadium side are outside it.
- Effect: students at the medical center see walks that are some minutes too long.
- Recommendation: keep it. It is the main academic campus.

## Q4. Sites we may not read (42 buildings, all held)
The full list, grouped by site, is in `off_limits_sites.json` (36 sites). The largest is `www.udistrict.apartments` with 8 buildings.
- New, Dec 16 (second search turn): Husky Court. Its present manager Nordic shows a check on `www.nordicinv.com`; Vista and Husky Place are Nordic's too. Nordic's open AppFolio list is empty.
- Blakeley Commons: `windermere-pm.com` opens normally and shows a current condo rent there, but its terms ban copying listings. **Question:** may we use it? It covers only this building.
No check was passed, waited out or retried. The hosts are in `blocked_hosts.json`. Our buildings behind them:
- The Accolade, Nordheim Court, Campus View, Helix-Ellipse, The Parsonage, Sundodger, Radford Court, Husky Place, TraVigne on Eleventh, Malloy, Cosmopolitan, The Corydon, Kulle, Corner 63, Circa Green Lake, Soleil, Baldwyn, Canterbury Court, REO Flats, Copperleaf Northgate, Luxe at Meridian, Prism, Modera Northgate, The U Building, The Ryder, Greenlake Park Place, Violett on Melrose, Meridian Place, U-710.
- `www.udistrict.apartments`: Cedar, Echo, Goss, Forde, Alder, Badger, Blue Lake, Dry Creek. All are managed by Fulcrum.
- Roosevelt Station: its floor plans are only on `bonavistamgmt.securecafe.com`.
- New, Dec 16: 1113 NE 42nd St (`42streetapartment.com`), Vista Apartments (`nordicrealestate.prospectportal.com`), Twin Oaks (`mytwinoakshome.com`).
- **Question:** may we open these once by hand in your Chrome (Claude in Chrome), one page each? Several are real student buildings (Accolade, Parsonage, Nordheim, Helix-Ellipse).
- Greystar's own public pages (greystar.com, no check shown) were read instead for Baldwyn, The Accolade, The Parsonage, Nordheim Court and Radford Court. Baldwyn is priced from there. The other four pages showed no plan and no unit on Dec 16. A refresh may lift them.
- Before the stricter rule my only reads of such sites were single plain requests; none opened a browser.

## Q5. Names two buildings share
- "U Place" on Reddit (3 threads) can be 4609 Union Bay Pl NE or UPlace Apartments (4738 19th Ave NE). Neither gets the credit or the alias.
- "Maple Leaf" on Reddit has two candidates. Nothing was added.
- "The Hub" is also the student union building (HUB). Only "U Hub" became an alias of Hub U District.
- "University Heights Apartments" is two buildings (2211 NE 50th St and 5200 University Way NE). The address is in both names.

## Q6. Buildings that may not belong
- U Place Urban Apartments by Sweetome (4609 Union Bay Pl NE) rents by the night and by the month. Its monthly rents ($1,400 to $3,600) are dated "available from 11/01/2025", so they are over a year old. Held.
- Identity Seattle Building D (4123 12th Ave NE): the old Identity site shows 2017-18 prices for 4106 12th Ave NE, which is now NORA. 4123 is probably NORA's second building, but NORA's own site does not say so. Held. **Question:** merge it into NORA as a second address? Recommended, once someone confirms it.
- Husky Urban Living (4729 21st Ave NE): the manager's page says it is no longer available for rent. Held.
- Blakeley Commons (2901 NE Blakeley St) is 106 condos with many owners. No unit is in the 58 local manager lists read on Dec 16. Held until one appears.
- La Terrazza (4343 Roosevelt Way NE) is a condo building added on Dec 16: a local manager advertises unit 304 at $2,495. Other condo buildings near campus (University Plaza, Novell, Dwell Roosevelt, University Place) have no unit in those lists today, so they are not in the roster.
- Village Green (5107 24th Ave NE): an August 2025 trade paper headline says demolition cleared a site for 96 units, and the old building there had 18. **Question:** remove it? Recommended.
- 52nd Street Apartments (1115 NE 52nd St, 3 units) had dropped out of the roster by mistake and is back. No unit is open, so it is held.
- MBH Apartments (5038 17th Ave NE, 13 registered rooms) has a page on casalproperties.com (rooms, 2 and 3 bedrooms) without rents. Not in the roster. **Question:** add it?
- Sherwood Cooperative (4746 18th Ave NE) is a 14-person house. It is now priced from its FAQ page (Q7).
- Catherine Court (4528 20th Ave NE): a city record shows a proposed 94-unit replacement at this address. It may be gone or closing. Held.
- Commodore Duchess: its own site is hacked (casino spam). The rent comes from the manager's feed; do not link the site.

- 4234 University Way NE: sold with 4224 in 2023; a plan replaces both with student housing. The only advert found is for offices. Held. **Question:** remove it? Recommended.
- Casa Del Rey (4116 12th Ave NE, 27 units) and 4731 12th Ave NE were offered for sale. The sale papers give average rents only, not used.
- Collegiate Court (4245 8th Ave NE) and Sun Property rent single rooms with shared kitchens. Both are kept as open rooming houses, with per person rents.

## Q7. Prices that rest on a reading
- **Locke, Twin Maple and 4721 19th Avenue:** the owners' sheets or pages print a rent for each apartment type, but not which ones are open. Locke's sheet is dated Apr 1, 2026 and Twin Maple's Jun 15, 2026. Use them, or wait for a newer sheet?
- **HST University Apartments:** the price list is headed "Fall 2026" and does not say which units are open.
- **Vellum houses** (Varsity Village, Metro 5000, Graceland, Greta, The Row): some posts with 3 to 6 bedrooms print a one-room price. They are marked per person from the size of the price, not from a sentence on the page.
- **Cohanim Plaza and Cohanim Renaissance:** the owner prints ranges, not units.
- **Lakeview Seattle $1,141:** the manager says the advertised rent already includes a credit spread over 12 months.

- **Washington Square and Brooklyn Plaza:** each prints its own rent table ($2,000 to $2,900 and $2,100 to $3,100), based on "vacancy on September 3rd" with no year. The page was last changed on Jan 27, 2026, so the table is from 2025 or earlier. Shown as layouts without prices. Use the prices?
- **DXU:** its FAQ says rent runs from $950 to $1,850 a month, but the page was last changed in April 2024. Shown as layouts without prices. Use the range? Not recommended.
- **4536 Apartments:** its page prints a $1,000 studio with all utilities, but no date. Held. Use it?
- **Juno Studios ($899 to $1,286) and Alta Studios ($944 to $2,500):** the manager prints a range for the building, and no unit is open today. They are published as ranges. When a unit opens, its own rent replaces the range.

- **Sherwood Cooperative:** its FAQ says rooms cost $1,017 to $1,168 with utilities and food. The page has no date, but the site takes members for 2026/2027. Published as a per person range. Keep it?
- **Lakeview (Gilman Apartments):** the group's floor plan page prints $1,129 to $1,549 by layout. Leases are individual, so the rents are per person. The same company's live portal said no lease terms were available, so these are advertised prices, not open units.

## Q8. Names
- 6700 Roosevelt Way NE: own site says Rowan, Google says 6700 Roosevelt Apartments. Rowan is used.
- Varsity Village is also marketed as Ravenna Gardens.
- The Adelaide (4557 University Way NE) is also listed as 1315 NE 47th St.
- 4704 22nd Ave NE is Penrith Apartments (4708): the manager's ad says so. Merged.
- 4542 18th Ave NE is Upstairs Downstairs (4538), and 5219 University Way NE is UW Pacific Apartments (5217). Merged.
- Mark Twain Apartments is the county's name for Narvik Apartments (4714 22nd Ave NE). Added as another name.

- Names seen only in listing or sale papers, not used: 4523 8th Ave NE "Home 88", 4731 12th Ave NE "The Laureate", 4059 8th Ave NE "Olive Manor", 5127 24th Ave NE "FIX Apartments", 5033 Brooklyn Ave NE "Brooklyn Lofts", 5612 University Way NE "U-District Apartments".
- 5525 University Way NE is The U Building (5523), and 1119 NE 43rd St is Roberta Carol (1115). Merged.

## Q9. Outside the University District: is the rule right?
- Kept: Roosevelt buildings with 20+ units within 800 m of the light-rail station, Northgate buildings with 50+ within 800 m, and elsewhere only buildings that the University's directory, Reddit (whole name) or their own site ties to the University.
- Left out: 136 buildings with 50+ units and no such tie (`ring_no_tie.json`).
- Recommendation: keep the rule.

## Q10. Buildings where only the owner step is open (20)
- All 55 buildings left from the last turn were searched by name, address and other names. WebSearch never refused. None gave a usable new rent.
- 35 are closed: 27 "manager known, no rent", 6 "not found", 2 off-limits (Q4).
- 20 stay `not_searched`: no manager or owner company is known, and the city licence names a private owner or nobody. Private persons are not searched by name, so the owner step cannot be finished.
- **Question:** accept these 20 as "not found"? Recommended. More web searches will not help; a phone call or a visit would.
