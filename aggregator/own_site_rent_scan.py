"""Re-check every unpriced building that has its OWN website: open the home page and up to 3 floor plan / availability pages and
look for rents or a known feed. Leads only: nothing is written into units.   python3 own_site_rent_scan.py <slug> [...]
-> data/<slug>/own_site_rent_scan.json. Skips closed hosts (blocked_hosts, off_limits_sites, verdict blocked), robots.txt disallows,
listing sites and manager sites shared by 3+ buildings. Stops on a site at the first bot check or refusal.
Why: at FIU "manager known, no rent" was wrong for 5 buildings whose floor plan page printed rents (2026-12-16)."""
import sys, re, json, glob, html, time, collections, os, urllib.robotparser as RP, urllib.request as UR
from urllib.parse import urlparse, urljoin
from concurrent.futures import ThreadPoolExecutor
import listing_adapters as LA
try: from common import is_ils
except Exception: is_ils = lambda u: False
ILS = re.compile(r'zillow|apartments\.com|zumper|rent\.com|rentcafe\.com/apartments|streeteasy|hotpads|trulia|apartmentlist|forrent|homes\.com|facebook|instagram|google\.')
BOT = re.compile(r'Just a moment|verifying your browser|Verify you are human|challenge-form|px-captcha|Access Denied|Attention Required', re.I)
PLAN = re.compile(r'(?i)floor-?_?\s?plan|availab|/apartments/?$|pricing|/rates?\b|units|residences|rentals?/?$')
FEED = re.compile(r'sightmap\.com/embed/(?!api)\w+|[\w-]+\.appfolio\.com|[\w-]+\.prospectportal\.com|[\w-]+\.securecafe\.com|doorway\.knck\.io|knockDoorway|[\w-]+\.managebuilding\.com|[\w-]+\.entrata\.com')
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
def L(f):
    if not os.path.exists(f): return []
    u = json.load(open(f)); return u if isinstance(u, list) else u.get('units') or u.get('rows') or u.get('results') or u.get('sites') or list(u.values())
host = lambda u: urlparse(u if '//' in u else 'http://' + u).netloc.lower().removeprefix('www.')
def text(h): return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|select)\b.*?</\1>', ' ', h, flags=re.S))))
def robots(h, scheme='https'):
    r = RP.RobotFileParser()
    try: r.parse(UR.urlopen(UR.Request(f'{scheme}://{h}/robots.txt', headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read().decode('utf8', 'replace').splitlines())
    except Exception: r.parse([])
    return r
def money(t):
    out = []
    for m in re.finditer(r'\$\s?(\d{1,2},?\d{3})(?![\d,]*\d{3})(?:\.\d\d)?', t):
        v = int(m[1].replace(',', '')); c = t[max(0, m.start() - 70):m.end() + 40]
        if 450 <= v <= 15000 and not re.search(r'(?i)\boff\b|gift|deposit|fee\b|special|parking|save |win |income|budget', c): out.append((v, c))
    return out
def one(b):
    u = b['w']; u = u if '//' in u else 'http://' + u; res = {'objectID': b['objectID'], 'name': b.get('canonical_name'), 'website': u, 'pages': [], 'rents': [], 'feeds': []}
    try:
        rb = robots(urlparse(u).netloc, urlparse(u).scheme); ok = lambda p: rb.can_fetch('ClaudeBot', p) and rb.can_fetch('*', p)
        if not ok(u): res['status'] = 'robots'; return res
        todo = [u]; seen = set(); feeds = set(); R = []
        while todo and len(seen) < 4:
            p = todo.pop(0)
            if p in seen or not ok(p): continue
            seen.add(p); h = LA._rendered(p)
            if len(h) < 400: res['pages'].append([p, 'empty']); continue
            if len(h) < 60000 and BOT.search(h): res['status'] = 'bot check or refusal'; res['pages'].append([p, 'closed']); break
            t = text(h); m = money(t); feeds |= set(FEED.findall(h)); R += [(v, c.strip(), p) for v, c in m]; res['pages'].append([p, len(m)])
            if len(seen) == 1:
                k = [urljoin(p, html.unescape(x)) for x in re.findall(r'href="([^"#]+)"', h) if PLAN.search(x)]
                k = [x for x in dict.fromkeys(k) if host(x) == host(u) and not re.search(r'\.(css|js|pdf|jpg|png)', x)]; todo += sorted(k, key=len)[:3]
            time.sleep(2)
        res['feeds'] = sorted(feeds); res['rents'] = [{'rent': v, 'text': c, 'page': p} for v, c, p in R][:12]; res['n_rents'] = len(R)
        res.setdefault('status', 'rent on page' if len(R) >= 2 else 'feed, no rent in text' if feeds else 'no rent seen')
    except Exception as e: res['status'] = 'error ' + str(e)[:80]
    return res
def run(s):
    b = L(f'{D}/{s}/out/buildings.json'); pr = {r['property_objectID'] for r in L(sorted(glob.glob(f'{D}/{s}/out/units_20??-??-??.json'))[-1]) if r.get('price_min')}
    bh = json.load(open(f'{D}/{s}/blocked_hosts.json')) if os.path.exists(f'{D}/{s}/blocked_hosts.json') else {}
    closed = {host(k) for k in (bh if isinstance(bh, dict) else [x.get('host', '') if isinstance(x, dict) else x for x in bh])} | {host(str(x.get('host') or '').split(' ')[0]) for x in L(f'{D}/{s}/off_limits_sites.json') if isinstance(x, dict) and x.get('status') != 'reopened'}
    V = {x.get('objectID'): x.get('verdict') for x in L(f'{D}/{s}/double_check_results.json') if isinstance(x, dict)}
    for x in b: x['w'] = x.get('website_url') or x.get('website') or ''
    n = collections.Counter(host(x['w']) for x in b if x['w']); todo = []; skip = collections.Counter()
    for x in b:
        if x['objectID'] in pr or not x['w']: continue
        h = host(x['w']); why = 'closed' if h in closed or V.get(x['objectID']) == 'blocked' else 'listing site' if ILS.search(x['w']) or is_ils(x['w']) else 'shared manager site' if n[h] > 2 else 'not a rental' if V.get(x['objectID']) == 'not_a_rental' else None
        if why: skip[why] += 1
        else: todo.append(x)
    with ThreadPoolExecutor(4) as ex: out = list(ex.map(one, todo))
    for r in out: r['verdict'] = V.get(r['objectID'])
    json.dump(out, open(f'{D}/{s}/own_site_rent_scan.json', 'w'), indent=1, ensure_ascii=False)
    print(s, 'checked', len(out), dict(collections.Counter(r['status'].split(' ')[0] if r['status'].startswith('error') else r['status'] for r in out)), '| skipped', dict(skip), flush=True)
    for r in out:
        if r['status'] == 'rent on page': print('  ', r['name'], '|', r['verdict'], '|', r['website'], '|', [x['rent'] for x in r['rents']][:6], flush=True)
if __name__ == '__main__':
    for s in sys.argv[1:]: run(s)
