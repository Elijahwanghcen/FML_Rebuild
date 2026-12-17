"""Name+address leads from local pages (locator index, Collier, CMC, condo realtor) -> leads.json"""
import sys,re,json; sys.path.insert(0,'.')
from common import campus
from webtext import fetch_html,to_text,links
c=campus('florida'); D=c['dir']/'cache'/'pm'
A=re.compile(r'\b(\d{2,5}\s+(?:N\.?W\.?|S\.?W\.?|N\.?E\.?|S\.?E\.?|N|S|E|W|West|East|North|South|Southwest|Northwest|Southeast|Northeast)?\.?\s*[\w .]{2,28}?\b(?:St|Street|Ave|Avenue|Pl|Place|Ter|Terr|Terrace|Rd|Road|Blvd|Boulevard|Dr|Drive|Ln|Lane|Ct|Court|Cir|Circle|Way|Pkwy))\b\.?',re.I)
out=[]
u="https://www.swamprentals.com/gainesville-apartments"
h=fetch_html(u,D/'swamprentals.com')
seen={}
for a,t in links(h,u):
    t=t.strip(); p=a.split('/',3)[-1]
    if '/' in p or 'From $' in t or not t or len(t)>40 or p in seen or re.search(r'guide|deals|about|neighborhood|help|contact|blog|sitemap|privacy|terms|International',p,re.I): continue
    seen[p]=t
for p,t in seen.items():
    x=fetch_html("https://www.swamprentals.com/"+p,D/'swamprentals.com') or ''
    m=A.search(to_text(x,'',limit=40000)) or A.search(x)
    out.append(dict(name=t,address=m.group(1) if m else None,src='swamprentals',url="https://www.swamprentals.com/"+p))
h=fetch_html("https://colliercompanies.com/our-portfolio/",D/'colliercompanies.com')
for m in re.finditer(r'\[([^\]]+?)\s+Gainesville, FL\]\(([^)]+)\)',to_text(h,'',limit=60000)): out.append(dict(name=re.sub(r'\s+',' ',m.group(1)),address=None,src='collier',url=m.group(2)))
h=fetch_html("https://www.cmcapt.com/apartments-in-gainesville-area/",D/'cmcapt.com')
for m in re.finditer(r'\[([^\]]+?)\s+(\d[^\n]*?) Gainesville, FL \d+[^\]]*\]\(([^)]+)\)',to_text(h,'',limit=60000)): out.append(dict(name=re.sub(r'\s+',' ',m.group(1)),address=m.group(2),src='cmc',url=m.group(3)))
for pg in open(D.parent/'condo_slugs.txt').read().split():
    x=fetch_html("https://www.condosingainesville.com/"+pg,D/'condosingainesville.com') or ''
    t=to_text(x,'',limit=30000); n=re.search(r'<title>(.*?)</title>',x,re.S); m=A.search(t)
    out.append(dict(name=(n.group(1).split('|')[0].strip() if n else pg),address=m.group(1) if m else None,src='condosingainesville',url="https://www.condosingainesville.com/"+pg))
json.dump(out,open(c['dir']/'leads.json','w'),indent=1)
for o in out: print(o['src'][:5],'|',o['name'],'|',o['address'],'|',o['url'][-50:])
