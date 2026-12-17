"""Real completeness for UMN: every reference building (city rental licences with 5+ units, directory, Places) is in the roster, dropped with
a reason, or unaccounted. campus_completeness.py ignores resolutions.json, so its 3,086 'missing' are mostly decided drops."""
import json, re, sys, collections
sys.path.insert(0, '.'); import run_merge as RM
from common import haversine_m
L = lambda f: json.load(open(f))
res = {r['original_name']: r for r in L('resolutions.json')['resolutions']}; merged = L('roster_merged.json'); final = L('roster_final.json')
ink, inn = {}, {}
for b in final:
    for a in [b.get('address'), *b.get('aliases', [])]:
        k = RM.key(a or ''); 
        if k: ink[k] = b['canonical_name']
    inn[b['canonical_name'].lower()] = 1
dec = {}
for m in merged:
    r = res.get(m['canonical_name'])
    for a in [m.get('address'), *m.get('aliases', [])]:
        k = RM.key(a or '')
        if k: dec.setdefault(k, (m['canonical_name'], r and (r['status'], r.get('reason')), m.get('dist_campus_m')))
EB = (44.9740, -93.2320)
def look(a): 
    k = RM.key(a or ''); return ('roster', ink[k]) if k in ink else ('decided', dec[k]) if k in dec and dec[k][1] else ('seen', dec[k]) if k in dec else ('none', None)
out = collections.Counter(); miss = []
for x in L('cache/mpls_rental_licenses.json'):
    if (x.get('units') or 0) < 5: continue
    d = haversine_m((x['lat'], x['lng']), EB) if False else haversine_m(x['lat'], x['lng'], *EB)
    if d > 3200: continue
    s, v = look(x['address']); out['licence5+', s] += 1
    if s in ('none', 'seen'): miss.append((x['nb'], x['units'], x['address'], x['dom'], round(d), v and v[0]))
for f in ('cand_rcp.json', 'cand_places.json'):
    d = L(f); 
    for x in (d if isinstance(d, list) else d['properties']):
        la, lo = x.get('lat'), x.get('lng')
        if not la or haversine_m(la, lo, *EB) > 3200: out[f, 'far/no pin'] += 1; continue
        s, v = look(x.get('address')); out[f, s] += 1
        if s in ('none', 'seen'): miss.append((f, '', x.get('address'), x.get('name'), round(haversine_m(la, lo, *EB)), v and v[0]))
for k, v in sorted(out.items()): print(*k, v)
json.dump(miss, open('cache/completeness_unaccounted.json', 'w'), indent=0)
c = collections.Counter(m[0] for m in miss); print(c)
A = [m for m in miss if m[0] in ('Marcy - Holmes', 'Marcy Holmes', 'Como', 'Southeast Como', 'Prospect Park - East River Road', 'Prospect Park', 'Cedar - Riverside', 'Cedar Riverside', 'University of Minnesota', 'University', 'Seward', 'Nicollet Island - East Bank')]
for m in sorted(A, key=lambda m: (m[0], -m[1])): print(*m, sep=' | ')
