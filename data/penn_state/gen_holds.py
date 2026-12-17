"""holds.json: publish_hold reason for every building that has neither a rent nor a layout from its own site or manager (2026-12-15). Rerun after a refresh, then run_roster.sh."""
import json,collections,sys; sys.path.insert(0,'../../aggregator'); from enrich_site import slugify
R={slugify(b['canonical_name']):b for b in json.load(open('roster_final.json'))}; ok=set()
for u in json.load(open('out/units_2026-12-15.json')):
    if u.get('beds') is not None or u.get('price_min'): ok.add(u['property_objectID'])
W={"Toftrees":"its site refused our browser (bot check), so nothing was read","Brickwork Properties":"the manager's site refused our browser (bot check), so nothing was read","Prime Management LLC":"the manager's robots.txt does not allow reading its pages",
 "College West LLC":"the manager prints one price range for all its buildings, not a rent for this one","Westside Village":"the manager's list shows no unit here today","Fairmount Property Management":"the manager's list shows no unit here today",
 "Continental Real Estate Management":"the manager's list shows no unit here today","West College Realty":"the manager's page shows no rent or layout","GN Associates":"the manager's page shows no rent or layout","Nittany Property Management":"the manager's site shows no rent or layout for this building","student co-op":"member co-op: monthly charge and layout not published"}
NS={"318 W Nittany Ave","703-707 S Allen St","725 S Atherton St","406-420 S Corl St","529 W College Ave"}
SP={"Pleasant Pointe":"its site refused our browser (bot check), so nothing was read; 6.6 km from campus","101 E Beaver Ave":"commercial and mixed-use parcel: no source shows apartments are rented here","108 W Beaver Ave":"commercial and mixed-use parcel: no source shows apartments are rented here",
 "129 Locust Lane":"rooming house with 16 rooms by the county record; no owner or manager page","The Towers":"condominiums let by individual owners; no manager page","333 S Allen St":"condominiums let by individual owners; no manager page"}
H={}
V={'duplicate_of':'very likely part of another building on the list','identity_question':'probably part of Park Forest Villas, not settled','manager_known_no_rent':'a manager is named only on a listing site and its own list shows no unit here today','not_found':'no website or manager found after searches by name, address and owner'}
D={x['name']:x for x in json.load(open('double_check_results.json')) if x['priority']==1}
DUP={'Imperial Townhomes':'South View Apartments and Townhomes','406-420 S Corl St':'Corl West','870-940 Cricklewood Dr':'Toftrees'}
for o,b in R.items():
    if o in ok: continue
    n=b['canonical_name']; m=b.get('manager') or ''
    H[o]='Not displayed yet: '+(SP.get(n) or (V[D[n]['verdict']]+(f' ({DUP[n]})' if n in DUP else '') if n in D else None) or W.get(m) or ('no website or manager known; not searched by name' if n in NS else 'no website or manager found in a web search by address'))+' (checked 2026-12-15)'
json.dump(H,open('holds.json','w'),indent=1); print(len(H),collections.Counter(v[19:75] for v in H.values()))
