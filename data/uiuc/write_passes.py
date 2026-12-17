"""Stage 2b files from the state of the refresh + the searches done by hand on 2026-12-15."""
import json,collections
from own_pins import OWN
S=lambda n:__import__('re').sub(r'[^a-z0-9]+','-',n.lower()).strip('-')
R={S(b['canonical_name']):b for b in json.load(open('roster_final.json'))}; C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}
U=collections.defaultdict(list)
for u in json.load(open('out/units_2026-12-15.json')): U[u['property_objectID']].append(u)
FOUND={'Yugo Champaign South 3rd Lofts':'own ProspectPortal found by search','The Courtyard on Randolph':'Neves Group public rental list','306 W Hill St':'Neves Group public rental list','2006-2008 Vawter St':'Neves Group public rental list','Seven07':'own ProspectPortal link in the page','Hub on Campus Champaign':'own ProspectPortal link in the page','Parkside Apartments':'RentCafe page linked by M2','Stone Ridge Square Apartments':'RentCafe page linked by M2','Baytowne Apartments':'own Entrata snippet page','Westgate Apartments':'own Entrata snippet page','Presby Hall':'own rates page','Bromley Hall':'own rates page','Hendrick House':'own rates page','Armory House':'own rates page','75 Armory':'manager feed','Yugo Urbana Illinois':'own rooms page','Legacy202':'own plan pages','Maywood Apartments':'own plan pages','112 E Green St':'manager property search (range)','202 E John St':'manager property search (range)','Skyline Tower':'manager property search (range)','Skyline West':'manager property search (range)','406 E Green St':'manager property search (range)','408 E Green St':'manager property search (range)','410 E Green St':'manager property search (range)'}
two=[]
for n,h in FOUND.items():
    o=S(n)
    if o in R: two.append(dict(slug=o,name=n,verdict='found_prices',url=C[o]['url'],source_type='first_party',identity_match=True,how_shown=h,price_samples=[[u['name'],u['price_min']] for u in U[o] if u.get('price_min')][:3]))
for o,b in R.items():
    r=U.get(o,[])
    was=[u for u in r if str(u.get('availability')).startswith('Leased, was')]
    if b.get('publish_hold') or any(u.get('price_min') and u not in was for u in r): continue
    if was:
        two.append(dict(slug=o,name=b['canonical_name'],verdict='leased_last_price_2026-09-24',url=C[o]['url'],source_type='first_party',identity_match=True,how_shown=was[0]['availability'],price_samples=[[u['name'],u['price_min']] for u in was][:3])); continue
    av=' '.join(u.get('availability') or '' for u in r); v='manager_source_leased' if 'leased' in av else 'manager_source_no_openings' if any(u['name'].startswith('(no active') for u in r) or 'no available' in av or 'no unit' in av else 'layouts_no_rent_printed'
    two.append(dict(slug=o,name=b['canonical_name'],verdict=v,url=C[o]['url'],source_type='first_party',identity_match=True,how_shown=(r[0].get('availability') if r else ''),price_samples=[]))
json.dump(two,open('pricing_second_pass.json','w'),indent=1)
H={'310 E Chalmers St':'only listing sites (27 or 16 units by site); no manager named','110 E John St':'one Reddit post calls it Marshall Apartments; no website of that name and no page names this address','411 E Healey St':'a Reddit post (Oct 2025) names University Group; its site lists no such building today; only listing sites show it','106-108 E John St':'no page names this address','503 E Clark St':'listing sites name a manager "Robs Apartments"; no website of that manager found','311 E White St':'only listing sites; no manager named','57 E Healey St':'only listing sites; a phone number, no manager name','807-809 S First St':'no page names this address','903 N Lincoln Ave':'manager site 1lproperties.com is a Coming Soon page'}
third=[dict(slug=S(n),name=n,verdict='manager_found_no_listing' if n in('903 N Lincoln Ave','Countrybrook Apartments') else 'not_found',units=R[S(n)].get('units'),units_source=R[S(n)].get('units_source'),notes=t) for n,t in H.items() if S(n) in R]
NS={'106-108 E John St','310 E Chalmers St','503 E Clark St','807-809 S First St'}
for t in third:
    if t['name'] in NS: t['notes']='Not searched by name in the one-by-one pass of 2026-12-15. '+t['notes']
real=[dict(slug=S(n),name=n,verdict='still_ils_only' if 'listing sites' in t else 'not_found',notes=t) for n,t in H.items() if n not in('903 N Lincoln Ave','Countrybrook Apartments')]
real.append(dict(slug='the-courtyard-on-randolph',name='The Courtyard on Randolph',verdict='found_local_source',url='https://nevesgroup.managebuilding.com/Resident/public/rentals',site_name='Neves Group (local manager)',page_kind='public rental list',identity_match=True,notes='also lists 306 W Hill and 2006-2008 Vawter St'))
json.dump(real,open('realtor_pass.json','w'),indent=1); json.dump(third,open('third_pass.json','w'),indent=1)
def md(f,t,L,x): c=collections.Counter(a['verdict'] for a in L); open(f,'w').write(f'# UIUC {t} (2026-12-15)\n\nCounts: '+', '.join(f'{k} {v}' for k,v in c.most_common())+f' ({len(L)} buildings).\n\n{x}\n\n'+'\n'.join(f"- {a['name']}: {a['verdict']}. {a.get('how_shown') or a.get('notes') or ''} {a.get('url','')}" for a in L)+'\n'); print(t,dict(c))
md('pricing_second_pass.md','second pricing pass',two,"103 buildings were checked one by one (deep_pass_a.json, deep_pass_b.json); 411 East Park and four held ones were not searched. Most no-rent verdicts rest on the manager's own site and feed, not on a search by building name. A later refresh prices them when units open.")
md('realtor_pass.md','realtor and local-manager pass',real,'One web search per held building. No local realtor page turned up; Neves Group was the one new local source.')
md('third_pass.md','third pass (manager and unit count)',third,'Unit counts come from the City of Champaign apartment layer. All rows here stay on publish_hold.')
