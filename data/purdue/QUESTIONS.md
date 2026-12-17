# Purdue: open questions for Elijah

1. **ANSWERED 2026-12-15: the 10 co-op houses stay out (Elijah's decision).** **Co-op houses (10: Shoemaker, Twin Pines, Ann Tweedale, Marwood, Glenwood, Chauncey, Stewart, Devonshire, Gemini, Maclure).**
   Evidence: their own sites describe recruitment/rush, membership and member chores; no open lease. Recommendation: leave out (like Greek houses). Now: left out (REJECT in resolutions.json). Blocked: nothing.
2. **Buildings with no first-party site found, kept on directory / county parcel / Google evidence:** Ironwood (261 W Wood), Pine Manor (2367 Yeager; county class 402), Presidential Villa (3507 Cortez). Also Brampton (3600 Brampton Dr), Emerald Pines and Windemere (1900 Windemere Dr): posted on listing sites by Responsive Asset Management, LLC, which has no website we could find.
   Recommendation: keep in the data, hold from publishing until a rent source turns up. All 6 are held now. Blocked: rent for these 6. (Highland Court was the seventh; merged, see 8.) (1123 Main St turned out to be B.W. Parks; its listing page is now the source.)
3. **Lafayette scope.** Lafayette complexes over ~4.5 km are left out unless Purdue's own off-campus directory lists them or a Reddit thread names them. The final Reddit merge (2026-12-15) brought back Pheasant Run, Georgetown South, Reserve at Madison Flatts, Ashley Oaks, Village Square, Deerfield Commons, Cross Winds, Shenandoah Properties and The Ravine (5.1 to 8.1 km). Recommendation: keep the rule. If you want a hard distance limit, these nine are the rows to cut. Blocked: nothing.
   Left out as income-restricted although students name them: Copper Gate (own site: "Low Income Housing"), Acorn Acres, formerly Cambridge Estates (own site: "Income Restrictions May Apply", Section 8 plans next to market plans), Romney Meadows (third-party evidence only; its domain is parked).
4. **ANSWERED 2026-12-15: stays out (Elijah's decision).** **Country Villa (3014 Fall Pl, 92 units).** Only evidence of income restriction is a third-party affordable-housing page last verified 2019. Recommendation: leave out. Now: left out, not confirmed first-hand.
5. **ANSWERED 2026-12-15: do NOT merge (Elijah's decision). Two rows, no shared rents; Crosspoint stays held.** **Crosspoint (directory: 3974 Amelia Ave) vs 3951-3959 Amelia (Sorola Properties portal).** Now: two rows, not merged; Sorola's rents are NOT shown on Crosspoint, which stays held.
   For one complex: the portal's lead photo shows a "Crosspoint" entrance sign and its text says "Crosspoint Apartments is located on Amelia Ave". Against: county parcels show different owners (3951 and 3959 Best Properties Inc; 3966 and 3974 AMELIA3966 LLC; 3967 and 3975 G & D Equities LLC; 3982 JGJ Investments LLC). It may be one marketing name over several owners.
   Earlier recommendation: do not merge yet. Ask Sorola (or the owner of 3974) whether 3974 is leased by them. Blocked: rent for Crosspoint.
6. **ANSWERED 2026-12-15: stays out (Elijah's decision).** **Aspire at Discovery Park: dropped.** housing.purdue.edu states University Residences has acquired it.

## 7. John Purdue Block: site blocked by this network's filter
- Evidence: `http://www.johnpurdueblock.com/` answers 302 to `https://www.safebrowse.io/warn.html` and HTTPS fails the handshake. That is the safe-browsing filter of this network, not the site. Not bypassed.
- Recommendation: Elijah opens the site on another network (or allows it in the router/ISP filter), then run `portal`/`enrich_site` for `john-purdue-block` only.
- New (deep pass 2026-12-15): the manager is Barrett & Stokely. Its page barrettandstokely.com/apartments/john-purdue-block lists plans without rent (S1 Anchor studio 515 sq ft, A1 Civic 1 bed 850, B1 Iron 2 bed 1,156) but gives the address as 14 N 2nd St; Google gives 22 N 2nd St (42 m apart, same block). **Question: is 14 N 2nd St the right address?** If yes, the plans can be added. Price lines that came from search excerpts are not used.
- Elijah 2026-12-15: stays held. Sites that answer 403 to scripts may be read in the shared scrape browser at normal speed, stopping at any CAPTCHA or bot check; this portal showed a bot check, so it is not read.
- Blocked: rent, plans, photos and site amenities for this one building. It is held (`publish_hold`) until then.

## 8. ANSWERED 2026-12-15. Highland Court Apartments (2349 Yeager Rd): same complex as Yeager Road Apartments (2339 Yeager Rd)
- **Elijah's decision: merge.** Applied: Yeager Road Apartments kept, aliases Highland Court and Highland Court Apartments (plus The High Land, a student spelling already on the old row). 2349 Yeager Rd is kept in the row's resolution reason.
- Evidence: Accurate Property Management's portal rents flats at 2339, 2345 and 2353 Yeager Rd, on both sides of 2349. The county parcel class for 2339 is apartments (401) and lies 44 m from the Highland Court pin. Third-party pages call 2349 "Highland Apartments" / "Highland Court", 45 units. No page by the manager uses the name Highland.
- Earlier recommendation: merge Highland Court into Yeager Road Apartments, with "Highland Court" and "Highland Apartments" as aliases.
- New (deep pass 2026-12-15): the county has one apartment parcel for the whole 2339-2353 block (2339 Yeager, 1.8 acres, owner Windsor West Apartments LLC) and none for 2349. This supports the merge.
- Blocked: nothing.

## 9. Ironwood Apartments (261 W Wood St): now "The Parker"?
- Evidence: the university directory lists Ironwood Apartments at 261 W Wood St. A commercial sale page calls the same address "The Parker" (15 units). A search index shows a Muinzer portal listing "The Parker, 261 W. Wood St", but neither that portal nor Muinzer's site lists it today.
- Not the same as Ironwood Court in Lafayette (BK Management).
- New (deep pass 2026-12-15): one parcel, class 4-19 units, owner Wood & Pierce LLC; a sale page says 15 units, built 1990, "The Parker". All name evidence is third-party. Not applied.
- Recommendation: keep it held, look again at muinzer.appfolio.com on the second refresh day; if it is listed, rename to The Parker with Ironwood as alias.

## 10. Wabash Village Apartments (320 Brown St): was it "Waterfront Apartments" (Sugarhill)? SETTLED 2026-12-15
- Two Reddit threads name Waterfront; one places it "behind the cactus". The Neon Cactus is at 360 Brown St, next to 320 Brown St, and Google's "Waterfront Apartments" is at 320 Brown St. Students also call it Ouabache.
- Applied: aliases Waterfront Apartments, Ouabache Place, Ouabache Apartments; Google rating 2.7 (145) restored.
- Caveat: the same thread says the complex has several owners, so OPM's rents may not cover every unit. Tell us if you want this undone.

## 11. Crestview I (439 S River Rd): is 431 S River Rd part of it?
- Evidence: Crestview's portal lists 431 S River Rd Unit 1 (2 bed, $535). The Crestview I page names only 439 S River Rd, 8 two-bedroom units; no Crestview page names 431. The county lists 431 as a separate parcel of another class (599; 439 is 401).
- Recommendation: ask Crestview. Not applied; Crestview I keeps no rent from 431 and stays held.

## 12. Buildings brought in by Reddit with no first-party rent (held)
- Georgetown South (1855 Shoshone Dr; its domain does not answer), Stonecrest (1901 Union St, 3 threads, no site), Trinity Flatts (404 N 6th St, only listing sites name it), 308 North Street (own site prints no rent), Hemingway (422 Harrison St) and Park Place (230 Marstellar St; both Granite, no page while nothing is open).
- Recommendation: keep held. 308 North Street and Granite can be asked directly.

## 13. The Avenue North
- A 2020 sublease post names it. The Avenue South is now Alight (same address on a third-party list, and a thread says so). The same list calls Lark "previously The Avenue North", but Lark's own older names are Copper Beech and Campus Suites. No alias added. Recommendation: confirm with Lark.

## 14. Not searched yet
- 608 Columbia St (SmartDigs, Apt D, $1,395) and 12 S 9th St (SmartDigs, 4 units listed): unit counts unknown, may be under the 5-unit rule. Left out.
- Windsong (20 Littleton St) and K2 (208 Wiggins St): county 4-19 unit parcels, old Granite names, no current manager page. Not in the roster.
- 1210 Main St, Lafayette ("Flats on Main" / Regency, CNC Leasing Group): county 4-19 unit parcel, portal empty today. Not in the roster.
- Arches (Reddit says 121 W Wood St, Overture says 201 S Salisbury St): no building or parcel under either address today; probably torn down.
