"""Verdict on every Reddit name that matched nothing in the roster (49 names, 2026-12-15). Evidence is the county parcel landmark, Overture's place at the same address, or the thread itself."""
import json
N={x['name']:x for x in json.load(open('reddit_not_in_roster.json'))}
V={
"Copper Beech":("alias","State College Collective (Northbrook, Oakwood, Farmstead)","Overture still lists Copper Beech Townhomes at 145 Northbrook Ln and Copper Beech Oak Hill at 130 Farmstead Ln, the addresses of two Collective sites. The bare name covers several sites, so only the full names are aliases."),
"Park Crest Terrace":("left out","","income-restricted housing, 1400 Martin St (county affordable-housing layer)"),
"Whitecourse":("left out","","university apartments (White Course)"),
"The Standard":("alias","Yugo Echelon State College","330 W College Ave; parcel owner is STANDARD AT STATE COLLEGE LLC"),
"The Villas":("alias","The Villas at Happy Valley","threads place it in the mall area; own site at 1335 Dreibelbis St. One spelling, 'The Villa at State College Apartments', is not settled."),
"Nittany Apartments":("left out","","university apartments"),
"Pleasant Pointe":("left out","","280 Greensboro Cir, College Township: income-restricted (HOME and tax-credit programmes, per three directories); also 6.6 km away and its site shows a bot check"),
"the MET":("alias","Yugo Pinnacle State College","412 W College Ave; parcel landmark Metropolitan Apartments"),
"Nittany Place":("left out","","Penn State Harrisburg, not University Park (threads name it beside Campus Heights and SchoolHouse Lofts)"),
"The Grove":("not settled","","one 2014 thread and one older comment; no address in any source, one web search found none"),
"Westside Village":("manager","","manager with 14 rows in the roster; not one building"),
"Lion's Crossing":("alias","Tremont Student Living","Overture: 201 Vairo Blvd, the same address"),
"Continental":("manager","","Continental Real Estate Management, its buildings have rows"),
"Huntington Park":("left out","","thread calls it subsidized housing in Boalsburg"),
"Garden House":("left out","","a commenter says it was torn down"),
"HERE":("alias","The Maxxen","Overture: HERE State College, 131 Hiester St, the same address"),
"Shamrock Apartments":("not settled","","named once in passing; no address in any source"),
"Stony Pointe":("left out","","Bellefonte, outside the area"),
"Regency":("alias","Regency Square","one thread"),"West Park Ave Apts":("not settled","","one thread, no address; 131 W Park Ave (10 units) is a candidate but nothing ties the name to it"),
"Heritage Oaks":("not settled","","former name of a complex in a 2020 thread; the reply does not say which"),
"Nick Towers":("alias","Nicholas Tower","one thread"),"Nittany Hot Springs building":("not settled","","one mention of an old shop building on College Ave, no address"),
"Waupelani Heights":("left out","","income-restricted housing, 460-470 Waupelani Dr"),"Marjorie Mae":("left out","","a street of townhouses, not a complex"),
"Evergreen heights":("left out","","county landmark name of the Pleasant Pointe parcel, income-restricted"),"Hetzel":("alias","Hetzel Plaza","could also mean oLiv Hetzel, so the bare word is not an alias"),
"Gateway Center":("alias","Meridian on College Avenue","two comments: 'now called The Meridian'"),"Mt. Nittany":("alias","Mount Nittany","also the hospital and the mountain, so thread counts are checked"),
"eastview":("left out","","university residence (Eastview Terrace)"),"East View Terrace":("left out","","university residence"),
"500 E Beaver Ave":("left out","","house, 1 unit in the county layer; on Hendricks Investments' list"),"vairo":("left out","","street name"),
"Squirrel Run":("not settled","","one mention of a Toftrees unit; no address"),"Addison Court":("left out","","senior and income-restricted housing"),
"Ashworth Woods":("left out","","1400 Martin St, the income-restricted property now called Park Crest Terrace"),"ōLiv":("alias","oLiv Hetzel or oLiv Highland","two buildings share the name, so it is not an alias"),
"The Mark":("left out","","proposed tower, not built"),"Village":("left out","","generic word"),"AW and Sons":("manager","","manager; its website is suspended"),
"SchoolHouse Lofts":("left out","","Penn State Harrisburg"),"University Club":("left out","","no address or detail; one question"),"Campus Heights Premier":("left out","","Penn State Harrisburg"),
"Shandy Gaff":("left out","","bar at 212 E College Ave; apartments above it are mentioned once; no manager page or parcel record under that number"),
"Northbrook":("alias","State College Collective on Northbrook","one thread"),"Hendricks":("manager","","Hendricks Investments. Its property list gave the manager of Marvin Gardens, 123 W Nittany, 126 E Fairmount and 1210 N Atherton, and added 309 W Beaver."),
"Oakwood apartments":("alias","State College Collective on Oakwood","one thread; the street also holds Kensington Court and Paramont Woods, so it is not an alias"),"Copper Beach II":("alias","State College Collective","which site is not said"),"Nittany Townhouse":("left out","","university housing"),
}
miss=[n for n in N if n not in V]; assert not miss,miss
json.dump([dict(name=n,threads_ai_read=N[n]['threads'],verdict=V[n][0],building=V[n][1] or None,why=V[n][2]) for n in N],open('reddit_verdicts.json','w'),indent=1,ensure_ascii=False)
import collections; print(collections.Counter(v[0] for v in V.values()))
