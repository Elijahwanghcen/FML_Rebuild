import sys,re,json,os
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from urllib.parse import urlparse
H=os.path.dirname(os.path.abspath(__file__))
def smap(base):
    b='{0.scheme}://{0.netloc}'.format(urlparse(base)); seen=set(); out=[]
    r=fetch_html(b+'/robots.txt',H+'/cache/pmprobe',render='never') or ''
    q=re.findall(r'(?i)sitemap:\s*(\S+)',r)+[b+'/sitemap.xml',b+'/sitemap_index.xml',b+'/wp-sitemap.xml']
    while q and len(seen)<30:
        u=q.pop(0)
        if u in seen: continue
        seen.add(u); t=fetch_html(u,H+'/cache/pmprobe',render='never') or ''
        for l in re.findall(r'<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)',t):
            if l.endswith('.xml') or 'sitemap' in l: q.append(l)
            elif l not in out: out.append(l)
    return out
if __name__=='__main__':
    for b in sys.argv[1:]:
        L=[u for u in smap(b) if not re.search(r'/(zh|ko|es-mx|pa|es|tag|category|blog|event|author|listings/detail|news-and)/',u)]
        print('##',b,len(L)); print(' '.join(urlparse(u).path for u in L)[:6000])
