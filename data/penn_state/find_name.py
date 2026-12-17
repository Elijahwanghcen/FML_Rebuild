"""Look a name up in every local source (county landmarks, university directory, Places cache, candidates, Overture places). usage: find_name.py 'regex' ..."""
import json,re,sys,glob
G=json.load(open('cache/gis_parcels.json')); O=json.load(open('cache/ocp_rows.json')); C=json.load(open('roster_ranked.json')); R=json.load(open('roster_final.json')); V=[json.loads(l.strip('\x1e\n ')) for l in open('cache/ov_union_place.geojsonseq') if l.strip('\x1e\n ')]
for q in sys.argv[1:]:
    r=re.compile(q,re.I); print('##',q)
    for b in R:
        if any(r.search(x) for x in [b['canonical_name']]+b['aliases']): print('  ROSTER',b['canonical_name'],'|',b['address'])
    for g in G:
        if any(r.search(str(x)) for x in (g.get('landmarks') or [])) or r.search(g.get('owner') or ''): print('  GIS',g['units'],g['type'],g['twp'],g['landmarks'],g.get('owner'),list(g['addr'])[:2],round(g['dist'] or 0))
    for o in O:
        if r.search(json.dumps(o)): print('  OCP',json.dumps(o)[:160])
    for c in C:
        if r.search(c['canonical_name']) : print('  CAND',c['canonical_name'],'|',c.get('address'),c.get('sources'))
    for p in V:
        n=(p['properties'].get('names') or {}).get('primary') or ''
        if r.search(n): a=(p['properties'].get('addresses') or [{}])[0]; print('  OVERTURE',n,'|',a.get('freeform'),a.get('locality'),'|',(p['properties'].get('websites') or [''])[0][:60],p['geometry']['coordinates'])
