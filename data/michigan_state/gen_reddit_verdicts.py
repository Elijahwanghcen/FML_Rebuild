"""Verdict on every name of reddit_not_in_roster.json -> reddit_verdicts.json. Thread counts: the larger of the AI read and the full-text scan."""
import json, re; N = json.load(open("reddit_not_in_roster.json")); K = {x["name"].lower(): x["threads"] for x in json.load(open("reddit_text_scan.json"))["known"]}
V = {}
def v(verdict, names, why=""):
    for n in names.split("|"): V[n.strip().lower()] = (verdict, why)
A = lambda to, names: v(f"alias of {to}", names)
A("Landmark on Grand River", "Landmark"); A("The Landings at Chandler Crossings", "The Landings|Melrose Apartments"); A("25 East", "Abbott Place|25east"); A("The Club at Chandler Crossings", "The Club"); A("The Village at Chandler Crossings", "village at chandlers")
A("Orion Co-op", "Orion"); A("Bowie Co-op", "Bowie"); A("Vesta Co-op", "Vesta|505 Mac ave"); A("Phoenix Co-op", "Phoenix"); A("Bower Co-op", "Bower"); A("Beal Co-op", "Beal"); A("Montie House", "Montie"); A("The Rocks", "Chandler Crossing the Rocks")
A("St. Anne Lofts", "Ann Lofts"); A("University Edge", "Uni Edge"); A("The Quarters East Lansing", "The Quarters on Abbott"); A("Victory on Burcham", "731 Berchum"); A("Victory on Abbot", "635 Abbott"); A("Waterbury Place", "Waterbury apts"); A("Hannah Lofts and Townhomes", "Hannah Loft"); A("240 E Michigan", "240 Michigan Ave"); A("Beechwood Apartments", "1130 Beech St")
v("added", "Trappers Cove|Knob Hill|Tammany Hills|Blvd West|Motor Wheel Lofts|The Fountain Place|Marketplace Apartments|Prudden Place apartments|The View on Collins", "within 6 km, own site or manager page, named by students")
v("fits several buildings", "Chandler", "The Club, The Landings and The Village at Chandler Crossings"); v("fits several buildings", "Victory Apartments", "Victory on Abbot, on Burcham, Studios"); v("fits several buildings", "Treehouse", "Treehouse West, West II, South, North"); v("fits several buildings", "Hillcrest apartment|Historic Hillcrest", "Hillcrest Village or 513 Hillcrest; thread does not settle it")
v("university housing", "1855 Place|1855|1855/UV|University Village|Cherry Lane", "run by MSU (Cherry Lane demolished)")
v("owner-sold condominium / owner co-op, no rental office", "Gaslight Village|Gaslight|Walden Ponds|ALUM")
v("company or group, not a building", "Spartan Housing Co-ops|MSU Housing Cooperative|CMRC|Gillespie buildings|Morleigh|Red door apartments|Penfil apartments", "their buildings near campus are rows of their own where they qualify")
v("income-restricted or senior: stays out", "Woodward Way|Grange Acres|Newman Lofts|Walter French building")
v("outside the area", "Ramblewood|Willoughby Estates|Canal 2|Woodland Lakes|Autumn Ridge|Ferris Park Towers|Westbay Club|Kaynorth|Lakewood apartments|Metro Place|Meridian Meadows|Whispering Pines|Somerset Park Apartments|HOLT MANNER|Runaway Bay|Creek club|Waverly Park|Mason Hills|Elevation Apartments|The Quarry|Willow's Pond Townhomes|Red wood apartments|Redwood townhome rentals|Aspen Ridge|900 W Townhomes|900 Long blvd|Beacon Lake|delta square|Stone Crest townhomes|the wave|Holiday Manor East|Walnut Park|Capitol Park Apartments", "over 6 km from campus (Places pin or city / street given in the thread); Holiday Manor East is in Roseville")
v("near-miss, in QUESTIONS.md", "Briarcliffe|Holmes st school apartments|821 East Shiawassee Apartments|Reo Gateway", "within 6 km, named only in r/lansing")
v("not a building or a joke", "Gatekeep/girlboss|ricks|Student House|hawksnest"); v("house of fewer than 5 units", "Umoja House", "325 Leslie St, residential parcel"); v("co-op community house for families / non-students", "Harambee", "Spartan Housing Cooperative lists it apart from its student houses")
A("The View on Collins", "Volaris"); v("not settled", "Abbot House|Chalet Apartments|Artist Avenue Apartments", "name matches no parcel, site or directory entry"); v("not settled", "Meridian Apartments", "could be Club Meridian; the thread does not say"); v("not settled", "408 Ann St", "commercial apartment parcel, 0.14 acre; unit count and manager unknown")
out = []
for x in N:
    k = x["name"].lower().strip(); ver, why = V.get(k, ("UNDECIDED", "")); out.append(dict(name=x["name"], threads=max(x["threads"], K.get(k, 0)), verdict=ver, why=why))
json.dump(out, open("reddit_verdicts.json", "w"), indent=1); print(len(out), "undecided:", [o["name"] for o in out if o["verdict"] == "UNDECIDED"]); from collections import Counter; print(Counter(re.sub(r"alias of .*", "alias", o["verdict"]) for o in out))
