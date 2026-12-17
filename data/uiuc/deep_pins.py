"""Pins from the one-by-one search of unpriced buildings (deep_pass_b.json, 12-15). Rewrites entries of cache/pins_manager.json; run after gen_config.py / new_pins.py, before merge_pins.py."""
import json,sys
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, http_extractors as HX, listing_adapters_extra
import gen_config as G
A=json.load(open('cache/pins_manager.json')); U=json.load(open('out/units_2026-12-15.json')); R={b['canonical_name']:b for b in json.load(open('roster_final.json'))}
priced={r['property_objectID'] for r in U if r['base_rent']}; force='--all' in sys.argv
try: PIN=set(json.load(open('cache/deep_pinned.json')))
except FileNotFoundError: PIN=set()
EX={'Rally Apartments':['303 E Clark','305 E Clark']}
ST=lambda n:R[n]['address'].split(',')[0].rsplit(' ',1)[0]
ROL='not available now; the Fall 2026 rate is still printed'
out=[]
for p in A:
    n=p['property_name']; m=p.get('_manager') or (R.get(n) or {}).get('manager')
    if n not in R: continue
    if p['objectID'] in priced and p['objectID'] not in PIN: continue
    bk,u,q=p['backend'],p['url'],p['params']; new=None
    if m=='Ramshaw' and bk=='text_rows':
        new=('feed_plus_page','https://ram.appfolio.com/listings',dict(feed=dict(backend='appfolio_plan_ads',url='https://ram.appfolio.com/listings',params=dict(address_match=EX.get(n,[ST(n)]),address_anywhere=True,per_person_title=True,city=R[n]['city'] if R[n].get('city') else R[n]['address'].split(', ')[1],no_page_images=True)),page=dict(backend=bk,url=u,params=q),no_page_images=True))
    elif m=='Moisson Properties' and (bk=='text_rows' or n=='506 W White St'):
        pat=dict(pattern=r'\) '+ST(n).replace(' ',r'\.? ')+r'\w* #?(?P<name>\w+) Champaign, IL \d{5} (?P<baths>[\d.]+) Bath .{0,25}?(?P<beds>\d) [Bb]edroom .{0,90}?\$(?P<price>[\d,]+) available',label='Unit {name}',price_basis='listed_unit')
        B='https://moissonproperties.managebuilding.com/Resident/public/rentals'
        new=('text_rows',B,dict(fetch='http',no_page_images=True,patterns=[pat],empty_label='no unit of this building is listed today')) if n=='506 W White St' else ('feed_plus_page',B,dict(feed=dict(backend='text_rows',url=B,params=dict(fetch='http',no_page_images=True,patterns=[pat],empty_label='no unit of this building is listed today')),page=dict(backend=bk,url=u,params=q),no_page_images=True))
    elif bk=='roland_unit_index': new=(bk,u,dict(q,keep_unavailable_rent=ROL))
    elif n=='Woodcrest Apartments': new=(bk,u,dict(q,address_match=['2003 W John'],address_anywhere=True))
    if not new: continue
    try: r,st=LA._run({'backend':new[0],'url':new[1],'params':new[2]})
    except Exception as e: r,st=[],repr(e)[:150]
    k=sum(bool(x['base_rent']) for x in r); print(n,'|',st[:80],len(r),k,[(x['unit_or_floorplan_label'][:28],x['base_rent'],x['availability'][:40]) for x in r][:6])
    if r: p.update(backend=new[0],url=new[1],params=new[2],source_id=G.sid(*new)); PIN.add(p['objectID']); out.append(p['objectID'])
json.dump(A,open('cache/pins_manager.json','w'),indent=1); json.dump(sorted(PIN),open('cache/deep_pinned.json','w')); open('cache/deep_slugs.txt','w').write(','.join(out)); print(len(out))
