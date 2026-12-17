import sys,re,json,html
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, listing_adapters_extra as X, building_photos as BP
from webtext import links
from urllib.parse import urljoin
def go(a):
    s,u=a; o=[]
    try: t,h=X._page_text(u,{"fetch":"auto"})
    except Exception as e: return f'== {s} ERR {str(e)[:50]}'
    g=sorted({x for x,_ in links(h,u) if re.search('galler|photo|tour',x,re.I) and not re.search('facebook|insta|youtube',x)})[:5]
    im=[urljoin(u,html.unescape(x)) for x in re.findall(r'(?:src|href|data-src|data-image|content|data-lazy-src)=["\']([^"\']+\.(?:jpe?g|png|webp)[^"\']*)',h,re.I)]+re.findall(r'url\(["\']?([^"\')]+\.(?:jpe?g|png|webp))',h)
    im=[x for x in dict.fromkeys(im) if not re.search('logo|icon|svg|favicon|badge',x,re.I)]
    return f'== {s} {u} imgs {len(im)} gal {g} ex {[x[-70:] for x in im[:3]]}'
L=[l.split() for l in sys.stdin if l.strip()]
with ThreadPoolExecutor(4) as ex: print(*ex.map(go,L),sep='\n')
