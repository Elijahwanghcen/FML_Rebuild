"""addr.py: for every seed row with a URL, read the page (guarded fetch) and list the street addresses it prints -> cache/addr.json"""
import sys,re,json,collections,concurrent.futures as cf
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html,to_text
D='/Users/elijahwangchen/FML_rebuild/data/nyu/'
RX=re.compile(r"\b(\d{1,4}(?:-\d{1,4})?\s+(?:(?:North|South|East|West|N|S|E|W)\.?\s+)?(?:\d{1,3}(?:st|nd|rd|th)|[A-Z][A-Za-z'.]+(?:\s+[A-Z][A-Za-z'.]+){0,3})(?:\s+(?:Street|St|Avenue|Ave|Place|Pl|Broadway|Blvd|Boulevard|Drive|Dr|Square|Sq|Road|Rd|Court|Ct|Lane|Ln|Terrace|Ter|Slip|Plaza|Heights|Extension|Way))?\b\.?(?:\s+(?:South|North|East|West|S|N|W|E)\b)?)(?=[\s,|–-]{0,4}(?:\n\s*)?(?:New York|Manhattan|Brooklyn|NY\b|Jersey City|Hoboken|NJ\b))")
def rows():
    for l in open(D+'seed.tsv'):
        if l.strip() and l[0]!='#':
            p=(l.rstrip('\n').split('|')+['']*7)[:7]; yield p
def one(p):
    u=p[5]
    if not u.startswith('http'): return p,None
    h=fetch_html(u,D+'cache/pages') or ''
    t=re.sub(r'\(https?://[^)]*\)','',to_text(h,u)); m=re.search(r'(?is)<title[^>]*>(.*?)</title>',h)
    c=collections.Counter(re.sub(r'\s+',' ',x) for x in RX.findall(t)+re.findall(r'"streetAddress"\s*:\s*"([^"]+)"',h))
    return p,dict(len=len(h),txt=len(t),title=re.sub(r'\s+',' ',m[1]).strip()[:70] if m else '',adr=c.most_common(4),usd=len(re.findall(r'\$\d',t)))
if __name__=='__main__':
    out={}
    with cf.ThreadPoolExecutor(5) as ex:
        for p,r in ex.map(one,list(rows())): out[p[0]]=dict(seed=p[1],url=p[5],r=r); r and print(p[0],'|',p[1],'|',r['title'][:45],'|',r['len'],r['txt'],'$%d'%r['usd'],'|',[a for a,_ in r['adr'][:3]],flush=True)
    json.dump(out,open(D+'cache/addr.json','w'),indent=1)
