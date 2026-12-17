"""Manager-first evidence: crawl each local manager's public site (plain HTTP, guard on), record every Seattle street address with the page that
prints it, and every leasing portal it links. -> cache/address_evidence.json, cache/portals.json"""
import json, re, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
from base import D, key, fix
from webtext import fetch_html, links, to_text
C = D / "cache/mgr"
SITES = """peaklivingps.com uw-housing.com udistricthousing.com www.housingforhuskies.com udistrictstudenthousing.com www.206pm.com www.redsidepartners.com
www.cornellandassociates.com www.northwestapartments.com www.incityinc.com cohorealestate.com udistrict.apartments tripalink.com milestoneproperties.net
www.fathompm.com seattlepma.com nobleplaces.com darcoapts.com www.uwapt.com www.apexpnw.com nordicinv.com pacificcrestre.com infinitypm.com www.greenlightning.net
leeandassociatespm.com keystonepropertiesnw.com roostandshine.com metmgmt.net romarr.com wallspropertymanagement.com livingbode.com guidepm.com maingatemgmt.com
www.arboreal.management apodment.com universitypark.graninc.com offcampusresidences.com sunsproperties.com roomsandapartments.com hstapartments.com www.rentseattle.com
nwrenting.com uwhousing.net tenantden.com northcityproperties.com pnwapts.com www.anewapartments.com panpacificproperties.com wrpseattle.com avenueonelife.com
www.uwhousing.com coastpm.com www.epicseattle.com www.mapleleafmgt.com www.columbiaproperty.com seattlerentals.com www.lakeviewudistrict.com www.phillipsre.com www.uwmanor.com sherwoodcooperative.org""".split()
TYPE = r"(?:St|Street|Ave|Avenue|Pl|Place|Way|Wy|Blvd|Boulevard|Dr|Drive)"
RX = re.compile(rf"\b(\d{{3,5}})\s+((?:(?:NE|N|E|Northeast|North|East)\.?\s+)?[A-Z0-9][\w.'’]*(?:\s+[A-Z][\w.'’]*){{0,3}}?\s+{TYPE}\b\.?(?:,?\s+(?:N\.?E\.?|Northeast|North|N|E|East)\b)?)")
PORT = re.compile(r"appfolio\.com|managebuilding\.com|prospectportal|residentportal|securecafe|rentcafe|entrata|rentvine|propertyware|showmojo|tenantcloud|rentmanager|yardi|buildium|sightmap|knock|rentredi|doorloop|turbotenant|avail\.co|zillow|loft|myresman", re.I)
KEYL = re.compile(r"propert|apartment|communit|building|listing|availab|vacanc|rent|portfolio|location|seattle|university|u-district|student|neighbo", re.I)
def addr_keys(t):
    for m in RX.finditer(t):
        a = fix(f"{m[1]} {m[2]}").replace(",", ""); a = re.sub(r"\bWy\b", "Way", a); k = key(a)
        if k: yield k, m[0]
def crawl(dom):
    home = f"https://{dom}/"; todo, seen, ev, po = [home], set(), {}, set()
    while todo and len(seen) < 45:
        u = todo.pop(0)
        if u in seen: continue
        seen.add(u)
        try: h = fetch_html(u, C, render="never") or ""
        except Exception: h = ""
        if not h and u == home:
            try: h = fetch_html(f"http://{dom}/", C, render="never") or ""
            except Exception: h = ""
        if not h: continue
        t = to_text(h, u, keep_links=False, limit=200000)
        A = {}
        for k, raw in addr_keys(t): A.setdefault(k, raw)
        for k, raw in A.items():
            if k not in ev or len(A) < ev[k][2]: ev[k] = [u, raw, len(A)]
        root = ".".join(dom.split(".")[-2:])
        for x, txt in links(h, u):
            x = x.split("#")[0]
            if PORT.search(urlparse(x).netloc): po.add(f"https://{urlparse(x).netloc}{urlparse(x).path}"[:120])
            elif root in urlparse(x).netloc and x not in seen and x not in todo and KEYL.search(x + " " + txt) and not re.search(r"\.(pdf|jpe?g|png|zip|webp)$|blog|/tag/|login|wp-json|feed", x, re.I): todo.append(x)
    return dom, len(seen), ev, sorted(po)
if __name__ == "__main__":
    E, P = defaultdict(dict), {}
    with ThreadPoolExecutor(8) as ex:
        for dom, n, ev, po in ex.map(crawl, SITES):
            print(f"{dom:34s} pages {n:3d} addresses {len(ev):3d} portals {po[:3]}", flush=True)
            P[dom] = po
            for k, v in ev.items(): E[k][dom] = v
    json.dump(E, open(D / "cache/address_evidence.json", "w"), indent=0); json.dump(P, open(D / "cache/portals.json", "w"), indent=1); print("addresses", len(E))
