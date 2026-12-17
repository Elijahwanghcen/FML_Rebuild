"""pricing_second_pass / realtor_pass / third_pass (.json + .md) from the refresh, the holds and the searches of 2026-12-15."""
import json,collections,sys; sys.path.insert(0,'../../aggregator'); from enrich_site import slugify
B={b['objectID']:b for b in json.load(open('out/buildings.json'))}; U=collections.defaultdict(list)
for u in json.load(open('out/units.json')): U[u['property_objectID']].append(u)
C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}; H=json.load(open('holds.json'))
G={a.split(',')[0]:g['units'] for g in json.load(open('cache/gis_parcels.json')) for a in g['addr']}
NAME_SEARCHED={'501-w-college-ave':1,'203-225-w-hamilton-ave':1,'131-w-park-ave':1,'720-728-w-college-ave':1,'333-s-allen-st':1,'129-locust-lane':1,'108-w-beaver-ave':0,'101-e-beaver-ave':0,
 **dict.fromkeys(('university-court','the-towers','1006-1007-golfview-ave','duckpond-apartments','imperial-townhomes','fraser-centre-apartments','the-willows','manorway','870-940-cricklewood-dr','950-w-aaron-dr','1000-w-aaron-dr'),0)}
two=[];real=[];third=[]; DC={x['objectID']:x for x in json.load(open('double_check_results.json'))}
F={'the-villas-at-happy-valley':'own site found by search','309-w-beaver-ave':'manager Hendricks Investments, found through a Reddit name','marvin-gardens':'manager Hendricks Investments, found through a Reddit name'}
for o,h in F.items(): two.append(dict(slug=o,name=B[o]['canonical_name'],verdict='found_prices',url=C[o]['url'],source_type='first_party',identity_match=True,how_shown=h,price_samples=[[u['name'],u['price_min']] for u in U[o] if u.get('price_min')][:3]))
for o,b in B.items():
    if any(u.get('price_min') and not str(u['availability']).startswith('Leased, was') for u in U[o]): continue
    h=H.get(o,''); mgr=b['management_company']; row=dict(slug=o,name=b['canonical_name'],url=b['website_url'] or None)
    if not mgr and o!='park-hill-apartments':
        v=DC[o]['verdict']; note=DC[o]['notes']+f" ({len(DC[o]['searches'])} web searches)"
        u=next((n for a,n in G.items() if a==b['address'].split(',')[0].upper()),None)
        real.append({**row,'verdict':v,'notes':note}); third.append({**row,'verdict':v,'units':u,'units_source':'county parcel and address points','notes':note})
        two.append({**row,'verdict':v,'how_shown':note}); continue
    v='site_refused_bot_check' if 'bot check' in h else 'robots_disallow' if 'robots' in h else 'manager_source_no_openings' if 'no unit here' in h else 'manager_portfolio_price_only' if 'price range' in h else 'member_coop' if 'co-op' in h else 'layout_no_price' if U[o] and any(u['beds'] is not None for u in U[o]) else 'manager_source_no_price'
    two.append({**row,'verdict':v,'how_shown':h[19:-21] if h else 'the site or manager prints layouts without a rent'})
for f,t,L,x in(('pricing_second_pass','second pricing pass',two,'Every building without a listed rent after the refresh, with the reason.'),('realtor_pass','realtor and local-manager pass',real,'Three or more different web searches per building; queries are in double_check_results.json. The other managers came from Reddit names and the manager lists.'),('third_pass','third pass (manager and unit count)',third,'All rows stay on publish_hold.')):
    json.dump(L,open(f+'.json','w'),indent=1); c=collections.Counter(a['verdict'] for a in L)
    open(f+'.md','w').write(f'# Penn State {t} (2026-12-15)\n\nCounts: '+', '.join(f'{k} {v}' for k,v in c.most_common())+f' ({len(L)} buildings).\n\n{x}\n\n'+'\n'.join(f"- {a['name']}: {a['verdict']}. {a.get('how_shown') or a.get('notes') or ''}" for a in L)+'\n'); print(f,dict(c))
