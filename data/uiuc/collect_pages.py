"""building pages from sitemaps -> cache/mgr_pages.json : manager,url,title,first local street address found, short text"""
import re,json,sys,os
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from smaps import smap,H
from concurrent.futures import ThreadPoolExecutor
import lxml.html
G={'Smile Student Living':('https://www.smilestudentliving.com/',r'/property/[^/]+$|/mosaic$'),
'Ramshaw':('https://ramshaw.com/',r'/properties/[^/]+/?$'),
'MHM Properties':('https://www.mhmproperties.com/',r'/property/[^/]+/?$'),
'Royse + Brinkmeyer':('https://www.roysebrinkmeyer.com/',r'\.com/property-page/'),
'Wampler':('https://wamplerapartments.com/',r'/listings/[^/]+'),
'Bailey':('https://baileyapartments.com/',r'/apartment/[^/]+'),
'TLT Properties':('https://www.tltproperties.com/',r'/properties/[^/]+'),
'Tri-County':('https://www.tricountymg.com/',r'/property/[^/]+'),
'Colony':('https://www.colony-property.com/',r'/properties/[^/]+$'),
'Neves':('https://www.nevesgroup.com/',r'/property/[^/]+'),
'Prime Property':('https://www.primepropertymgmtgroup.com/',r'/listings/'),
'Roland Realty':('https://www.roland-realty.com/',r'/for-rent/'),
'JSJ Management':('https://www.jsjmanagement.com/',r'^$')}
EXTRA={'JSJ Management':['https://www.jsjmanagement.com/'+s for s in 'u-301 luxe-district 305-lofts 2414-neil 707---luxe garden-court state-cedar the-foundry 512-clark 302-w-clark-st copy-of-302-w-clark-st'.split()]}
ST=r'(?:St|Street|Ave|Avenue|Dr|Drive|Rd|Road|Ct|Court|Ln|Lane|Blvd|Way|Pl|Place|Pkwy|Cir|Circle)\b'
AD=re.compile(r'\b(\d{1,5}(?:\s*[-&]\s*\d{1,5})?(?:\s+1/2)?\s+(?:[NSEW]\.?\s+|North\s+|South\s+|East\s+|West\s+)?[A-Z0-9][\w.\' ]{2,25}?(?:\s+'+ST+r')?\.?)\s*,?\s*(?:#?\w+,\s*)?(Champaign|Urbana|Savoy)\b',re.I)
def one(a):
    m,u=a; h=fetch_html(u,H+'/cache/mgrpages',render='never') or ''
    if not h: return dict(manager=m,url=u,title='',addrs=[],n=0)
    r=lxml.html.fromstring(h.encode('utf8','replace'),parser=lxml.html.HTMLParser(encoding='utf-8'))
    t=(r.xpath('//title/text()') or [''])[0].strip()
    for b in r.xpath('//script|//style|//nav|//footer|//noscript'): b.drop_tree()
    x=re.sub(r'\s+',' ',r.text_content()); ads=[]
    for a_ in AD.finditer(x):
        s=a_.group(1).strip()+', '+a_.group(2)
        if s not in ads: ads.append(s)
    return dict(manager=m,url=u,title=t,addrs=ads[:6],n=len(x),money=re.findall(r'\$\s?\d[\d,]{2,5}',x)[:6])
J=[]
for m,(b,rx) in G.items():
    L=[u for u in smap(b) if re.search(rx,u) and not re.search(r'/(hi|zh|ko|pa|es-mx|es)/',u)]+EXTRA.get(m,[]); print(m,len(L)); J+=[(m,u) for u in L]
with ThreadPoolExecutor(6) as ex: R=list(ex.map(one,J))
json.dump(R,open(H+'/cache/mgr_pages.json','w'),indent=0)
for r in R: print(r['manager'][:8],'|',r['url'].split('/',3)[3][:60],'|',r['title'][:45],'|',r['addrs'][:2],r.get('money',[])[:2])
