import sys,re,json; sys.path.insert(0,'.')
from concurrent.futures import ThreadPoolExecutor
from common import campus
from webtext import fetch_html,to_text,links
c=campus('florida'); D=c['dir']/'cache'/'pm'
M=json.load(open(c['dir']/'cand_manual.json')); L={o['url']:o for o in json.load(open(c['dir']/'leads.json'))}
A=re.compile(r'\b(\d{2,5}(?:-\d+)?\s+(?:N\.?\s?W\.?|S\.?\s?W\.?|N\.?\s?E\.?|S\.?\s?E\.?|Southwest|Northwest|Southeast|Northeast|West|East|North|South|N|S|E|W)\s+[\w .]{2,22}?\b(?:St|Street|Ave|Avenue|Pl|Place|Ter|Terr|Terrace|Rd|Road|Blvd|Boulevard|Dr|Drive|Ln|Lane|Ct|Court|Cir|Circle|Way))\b',re.I)
def f(x):
    if x['address']: return
    if x['url']:
        h=fetch_html(x['url'],c['dir']/'cache'/'pm'/'own') or ''
        m=re.search(r'"streetAddress"\s*:\s*"([^"]+)',h) or A.search(to_text(h,'',limit=60000)) or A.search(h)
        if m: x['address']=m.group(1)+', Gainesville, FL'
    print(x['name'],'|',x['address'])
with ThreadPoolExecutor(5) as ex: list(ex.map(f,M))
json.dump(M,open(c['dir']/'cand_manual.json','w'),indent=1)
for s in "allens-park archer-lane archer-place bivens-forest bivens-lake-estates-north bivens-south-condo campus-station campus-view-north campus-view-south emerson first-at-seventh-condominiums lofts-at-w-university-ave oakbrook pickwick-park regents-park taylor-square tumblin-creek union-street-station".split():
    h=fetch_html("https://www.condosingainesville.com/condo/"+s,D/'condosingainesville.com') or ''
    hs=sorted({a.split('/')[-1] for a,t in links(h,"https://www.condosingainesville.com/") if '/homes/' in a})
    t=to_text(h,'',limit=30000); i=t.find('Condos For Sale in'); 
    body=re.sub(r'\[[^\]]*\]\([^)]*\)','',t); k=[l for l in body.split('\n') if len(l)>120]
    print(s,'|',hs[:3],'|',(k[0][:300] if k else ''))
