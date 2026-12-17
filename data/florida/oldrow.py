import re,sys,json; sys.path.insert(0,'../../aggregator')
from concurrent.futures import ThreadPoolExecutor
from common import campus
from webtext import fetch_html,to_text
c=campus('florida'); D=c['dir']/'cache'/'verify'
t=to_text(fetch_html('https://hackberrylane.com/old-row',D))
L=re.findall(r'\[(?:Coming Soon)?\s*([^\]]*?) university of florida\]\((https?://[^)]+)\)',t,re.I)
for x in ['camdencourt','cascades','savionpark','arborlofts','sawgrassrow','universityheights']:
    L+=[('? '+x,f'https://oldrow{x}.prospectportal.com/'),('? '+x,f'https://oldrowat{x}.prospectportal.com/')]
def f(x):
    n,u=x
    for i in range(3):
        try: h=fetch_html(u,D) or ''; break
        except Exception as e: h=''
    tx=re.sub(r'\s+',' ',to_text(h)) if h else ''
    ti=re.search(r'<title[^>]*>(.*?)</title>',h,re.S)
    a=sorted(set(re.findall(r'\d{2,5} (?:NW|SW|NE|SE|W|E|Northwest|Southwest)\.? [\w ]{2,18}?,? ?(?:Suite \d+|Ste \d+)?,? Gainesville',tx,re.I)))
    return n,u,len(h),(ti.group(1).strip()[:60] if ti else ''),a[:5],len(re.findall(r'rent: \$[\d,]+',tx)),re.findall(r'rent: \$[\d,]+',tx)[:3]
out=[]
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(f,L): print(r,flush=True); out.append(r)
json.dump(out,open('oldrow.json','w'),indent=1)
