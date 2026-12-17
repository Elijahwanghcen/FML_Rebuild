import sys,re,json; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from concurrent.futures import ThreadPoolExecutor
from common import campus,UA
import urllib.request,ssl
c=campus('florida'); R=json.load(open(c['dir']/'roster_ranked.json'))
skip=re.compile(r'gatorrentals|trimark|swamprentals|condosing|savvyg|aristar|dawnrealty|cmsflorida|bosshardtr|circaprop|buysell|celebrationp|shopatb|gainesvillesales|ufl\.edu')
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def f(b):
    u=b.get('website')
    if not u or skip.search(u): return None
    try:
        r=urllib.request.urlopen(urllib.request.Request(u.split('?')[0],headers={'User-Agent':UA,'Accept':'text/html'}),timeout=20,context=ctx); h=r.read(600000).decode('utf8','ignore'); fu=r.geturl(); st=r.status
    except Exception as e: h='';fu='';st=str(e)[:60]
    t=re.search(r'<title[^>]*>(.*?)</title>',h,re.S|re.I); a=re.search(r'"streetAddress"\s*:\s*"([^"]+)',h)
    return f"{b['rank']} {b['canonical_name'][:30]} | {b['address'][:24] if b['address'] else ''} | {st} {re.sub('https?://(www.)?','',fu)[:45]} | {re.sub(r'\s+',' ',t.group(1)).strip()[:80] if t else ''} | {a.group(1)[:30] if a else ''}"
with ThreadPoolExecutor(12) as ex:
    for x in ex.map(f,R):
        if x: print(x)
