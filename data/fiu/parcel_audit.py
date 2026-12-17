import json,re,sys; sys.path.insert(0,'../../aggregator'); from common import haversine_m
P=json.load(open('cache/parcels.json')); K=json.load(open('roster_ranked.json')); R=json.load(open('roster_enrich.json')); res=json.load(open('resolutions.json'))['resolutions']; res=res if isinstance(res,list) else list(res.values()); N={x['original_name']:x for x in res}
I=json.load(open('identity_pass.json')); I=I if isinstance(I,list) else next(v for v in I.values() if isinstance(v,list)); S=json.load(open('cache/shimberg_assisted.json'))
def D(a,b):
    try: return haversine_m((a['lat'],a['lng']),(b['lat'],b['lng']))
    except TypeError: return haversine_m(a['lat'],a['lng'],b['lat'],b['lng'])
if __name__=='__main__':
  for a in('1062 NW 87','8800 SW 8 ST','1450 SW 87','8454 SW 38','8440 SW 38','10375 SW 40','10355 SW 40','10335 SW 40','10305 SW 40','9101 SW 24','10491 SW 15','3941 SW 89','3900 SW 88','3810 SW 88','8390 NW 8','10150 MILLER','11365 NW 7','9501 FONT','455 NW 114'):
    for p in P:
        if (p['TRUE_SITE_ADDR'] or '').startswith(a):
            near=sorted((round(D(p,b)),b['canonical_name'],(b['address'] or '')[:28],(N.get(b['canonical_name']) or {}).get('entity_type') or (N.get(b['canonical_name']) or {}).get('status')) for b in K)[:3]
            i=[(x.get('status'),x.get('name'),(x.get('evidence') or '')[:140]) for x in I if a in str(x.get('address')).upper()]
            rx=' '.join(a.split()[:3]).upper(); sh=[{k:str(v)[:60] for k,v in s.items() if k in('Development Name','Street Address','Total Units','Assisted Units')} for s in S if rx in json.dumps(s).upper()]
            o=p['TRUE_OWNER1'] or ''
            print('##',p['TRUE_SITE_ADDR'],p['UNIT_COUNT'],p['YEAR_BUILT'],o if re.search(r'LLC|INC|LTD|CORP|ASS|TR|LP|UNIV|COUNTY|STATE|BOARD',o) else 'individual','\n   near',near,'\n   pass',i,'shim',sh)
  print([(b['canonical_name'],b['address']) for b in R if re.search('Advenir|Casa Luna|7 West|Midway|Springtree',b['canonical_name'])])
  for n in('FIU','Burt Road Condo Elevator Line','University Apartments'): print(n,N.get(n))
