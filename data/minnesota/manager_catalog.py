"""Address evidence for licence-only buildings: every address printed on the public pages of UMN-area local managers, on their AppFolio
listings page, or in the U's directory, keyed by normalised street address. Output: cache/address_evidence.json"""
import json, re, sys
from collections import defaultdict
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
import common
from webtext import fetch_html, links, to_text
from common import norm_addr
import norm_addrs
C = D / "cache" / "peek"
SITES = {  # start pages, regex of building pages to follow
 "Millennium Management": (["https://millenniummn.com/properties/"] + [f"https://millenniummn.com/properties/page/{i}/" for i in range(2, 9)], r"millenniummn\.com/property/"),
 "Go Gopher": (["https://gogopherdinkytown.com/properties/"], r"gogopherdinkytown\.com/listings/"),
 "Dinkytown Rentals": (["https://dinkytownrentals.com/rentals/"] + [f"https://dinkytownrentals.com/rentals/page/{i}/" for i in range(2, 9)], r"dinkytownrentals\.com/(properties|rentals)/(?!page)[a-z0-9-]+"),
 "Elmwood Properties": (["https://www.elmwood-properties.com/", "https://www.elmwood-properties.com/buildings", "https://www.elmwood-properties.com/floor-plans"], r"elmwood-properties\.com/buildings/"),
 "Live Close Minneapolis": (["https://livecloseminneapolis.com/proplisting/"], None),
 "Redmond Apartments": (["https://www.redmondaptsmpls.com/our-properties/", "https://www.redmondaptsmpls.com/current-availability/"], None),
 "uofmapts.com": (["https://uofmapts.com/locations", "https://uofmapts.com/apartments-available"], None),
 "UofM Rentals": (["https://uofmrentals.com/properties/"], r"uofmrentals\.com/property/"),
 "Riverton Community Housing": (["https://riverton.org/"], r"riverton\.org/(brook|chateau|cole|fourth|franklin|marcy|marshall)"),
 "Hornig Companies": (["https://www.hornigcompanies.com/our-properties"], r"property/(yale|river|thornton|east|belmont|2426|1700)"),
 "Sela Investments": (["https://www.selainvestments.com/properties/south-east-minneapolis/"], r"selainvestments\.com/propert(y|ies)/[^/]+/."),
 "QT Property Management": (["https://qt-propertymanagement.com/", "https://www.qt-propertymanagement.com/properties"], r"qt-propertymanagement\.com/.*(propert|apart|crossing)"),
 "Chris Properties": (["https://chrisprop.com/"], r"property-details"),
 "Lumina Management": (["https://luminamgt.com/", "https://luminamgt.com/properties/"], r"luminamgt\.com/.*propert"),
 "Right Move Properties": (["https://www.rightmoveprops.com/", "https://rightmoveprops.com/properties"], r"rightmoveprops\.com/.*(propert|apart)"),
 "Dinnaken / UMFREA": (["https://www.dinnaken.com/"], r"dinnaken\.com/page/show"),
 "Grand RE": (["https://grandrea.com/", "https://www.grandrea.com/"], r"grandrea\.com/.*(propert|commons|apart)"),
 "Relay Properties": (["https://relayproperties.com/", "https://www.relayproperties.com/"], r"relayproperties\.com/.*propert"),
 "Happy Rentals": (["https://happyrentalsmn.com/"], r"happyrentalsmn\.com/"),
 "Doro Real Estate": (["https://dororealestate.com/", "https://www.dororealestate.com/"], r"dororealestate\.com/.*(propert|rent)"),
 "INH Properties": (["https://inhproperties.com/", "https://www.inhproperties.com/apartments"], r"inhproperties\.com/.*(holmes|minneapolis)"),
 "At Home Apartments": (["https://www.athomeapartments.com/apartments/"], r"community/(minneap|st-anthony|stratford|river)"),
 "Evergreen": (["https://evergreenreg.com/"], r"evergreenreg\.com/.*(propert|holmes|labor|marcy)"),
 "In the City Apartments": (["https://inthecityapartments.com/", "https://www.inthecityapartments.com/"], r"inthecityapartments\.com/."),
 "Oasys": (["https://oasysproperties.com/", "https://www.oasysproperties.com/"], r"oasysproperties\.com/.*propert"),
 "44 North": (["https://44northapartments.com/"], r"44northapartments\.com/."),
 "Lowry Hill": (["https://lowryhillpropertymanagement.com/properties/"], r"lowryhillpropertymanagement\.com/propert"),
 "Reacor": (["https://reacor.com/", "https://www.reacor.com/"], r"reacor\.com/.*(propert|rent)"),
 "Covest / KOST": (["https://kostmgmt.com/", "https://joincovest.com/"], r"(kostmgmt|joincovest)\.com/.*propert"),
 "LX": (["https://lx-realestate.com/", "http://60010thaveapts.com/"], r"60010thaveapts"),
 "Modern CRE": (["https://modern-cre.com/"], r"modern-cre\.com/.*propert"),
 "Northbay": (["https://northbaycos.com/"], r"northbaycos\.com/.*propert"),
}
RX = re.compile(r"\b(\d{2,4}(?:\s*[-–&/]\s*\d{2,4})?)\s+((?:(?:SE|NE|S|South|West|W|E|East|Southeast)\.?\s+)?[A-Z0-9][\w.'’]*(?:\s+[A-Z][\w.'’]*){0,3}?\s+(?:St|Street|Ave|Avenue|Pl|Place|Ter|Terr|Terrace|Pkwy|Parkway|Ct|Court|Blvd|Rd|Road|Dr|Lane|Ln)\b\.?(?:\s+(?:S\.?E\.?|N\.?E\.?|S|South|Southeast|W|E)\b)?)")
ORD = {"first":"1st","second":"2nd","third":"3rd","fourth":"4th","fifth":"5th","sixth":"6th","seventh":"7th","eighth":"8th","ninth":"9th","tenth":"10th"}
def key(num, st):
    st = re.sub(r"\bS\.E\.?", "SE", re.sub(r"\bN\.E\.?", "NE", st)); st = re.sub(r"\b(" + "|".join(ORD) + r")\b", lambda m: ORD[m[1].lower()], st, flags=re.I)
    from run_merge import key as K; return K(f"{num} {st.replace('Terr ', 'Ter ')}")
def q(k, a): return k + " se" if k and "55414" in a and not re.search(r" (se|ne)$", k) and not re.search(r"Terrace|River|Yale Pl|Garfield|Hennepin", a) else k   # every numbered street in 55414 is SE
def keys(txt):
    for m in RX.finditer(txt):
        for n in {re.split(r"\s*[-–&/]\s*", m[1])[0]}: yield key(n, m[2]), m[0]
if __name__ == "__main__":
    ev = defaultdict(dict)
    for who, (starts, rx) in SITES.items():
        todo, seen, n = list(starts), set(), 0
        while todo and len(seen) < 140:
            u = todo.pop(0)
            if u in seen: continue
            seen.add(u)
            try: h = fetch_html(u, C) or ""
            except Exception as e: h = ""
            if not h: continue
            for k, raw in keys(to_text(h, u, keep_links=False)):
                ev[k].setdefault(who, u if u not in starts else ev[k].get(who, u)); n += 1
                if u not in starts: ev[k][who] = u if key(*(re.match(r"(\d+)[^ ]* (.*)", raw).groups())) and raw.split()[0] in u else ev[k][who]
            if rx and u in starts: todo += [x.split("#")[0] for x, _ in links(h, u) if re.search(rx, x) and x.split("#")[0] not in seen]
        print(f"{who:28s} pages {len(seen):3d} addresses {n}", flush=True)
    for p, L in json.loads((D / "cache/appfolio_survey.json").read_text()).items():
        for a, rent, bb, av in L:
            m = RX.search(a or "")
            if m and re.search(r"5541[34]|5545[45]|5540[46]|5541[58]|55108|55114", a): ev[q(key(m[1], m[2]), a)].setdefault("appfolio:" + p, []).append([a, rent, bb, av])
    for r in json.loads((D / "cand_rcp.json").read_text()):
        m = RX.search(r.get("address") or "")
        if m: ev[q(key(m[1], m[2]), r["address"])].setdefault("directory", []).append([r["name"], r.get("type"), r.get("manager"), r.get("units")])
    (D / "cache/address_evidence.json").write_text(json.dumps(ev, indent=0)); print("addresses", len(ev))
