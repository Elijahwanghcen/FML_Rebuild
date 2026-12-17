"""Dry run of cache/pins_manager.json on cached pages (network only for pages not cached). usage: test_pins.py [backend|slug ...]"""
import sys, json, time
sys.path.insert(0, '../../aggregator')
import listing_adapters as LA, http_extractors as HX, listing_adapters_extra as X
from polite import dest
real, memo = HX.fetch, {}
def f(u, *a, **k):
    d = dest(u)
    if d.exists() and d.stat().st_size: return open(d, errors='replace').read()
    if 'arpm.com' in u or 'apartmentstore' in u: raise RuntimeError('not cached')
    if u not in memo: time.sleep(1); memo[u] = real(u, *a, **k)
    return memo[u]
HX.fetch = f; X._polite_fetch = lambda u, d: f(u)
P = json.load(open(sys.argv[1])) if sys.argv[1:] and sys.argv[1].endswith('.json') else json.load(open('cache/pins_manager.json'))
sel = [a for a in sys.argv[1:] if not a.endswith('.json')]
for s, p in P.items():
    if sel and s not in sel and p['backend'] not in sel: continue
    try: r = HX.EXTRACTORS[p['backend']](p['url'], LA._abs_params(p['params']))
    except Exception as e: print('##', s, 'ERR', str(e)[:90]); continue
    print('##', s, len(r), '; '.join(f"{x['unit_or_floorplan_label'][:38]}|{x['beds']}b|{x['base_rent']}|{(x['price_basis'] or '')[:12]}|{x['availability'][:40]}" for x in r)[:620])
