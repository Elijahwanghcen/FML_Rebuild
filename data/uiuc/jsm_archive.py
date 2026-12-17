"""jsm_archived_rents.json: the Fall 2027 rents JSM printed on 2026-09-24 for ten buildings it now shows as leased without a rent (QUESTIONS.md 6, approved 2026-12-15).
Read from the archived copy of JSM's own unit list, saved as cache/jsm_archive_2026-09-24.html. merge_pins.py puts them into the pins."""
import json,re,lxml.html
from merge_pins_jsm import JSMQ
SRC='web.archive.org/web/20260924170303/https://jsmliving.com/search-available-units'
C={p['objectID']:p for p in json.load(open('cache/pins_manager.json'))}; node={C[s]['url'].rsplit('/',1)[1]:s for s in JSMQ}
r=lxml.html.fromstring(open('cache/jsm_archive_2026-09-24.html',errors='replace').read()); out={}
T=lambda a,c:' '.join(' '.join(a.xpath(f".//*[contains(@class,'{c}')]//text()")).split())
N=lambda s:[float(x.replace(',','')) for x in re.findall(r'\d[\d,]*(?:\.\d+)?',s)]
for a in r.xpath("//article[contains(@class,'unit-card')]"):
    href=a.xpath(".//a[contains(@class,'call-to-action')]/@href")[0]; n=re.search(r'/node/(\d+)',href)[1]
    if n not in node: continue
    code=re.search(r'unittype=([^&]*)',href)[1]; _,bd,ba,fp=code.split('-',3); pp,un=T(a,'rent_pp'),T(a,'rent_unit'); v=N(pp or un)
    assert v and (pp or '/Unit' in un) and N(T(a,'unit__card-bedrooms'))==[float(bd)]
    if N(T(a,'unit__card-bathrooms'))!=[float(ba)]: print('bath count differs, plan code used:',code,T(a,'unit__card-bathrooms'))
    out.setdefault(node[n],[]).append(dict(beds=bd,baths=ba,plan=' '.join(w if w[0].isdigit() and len(w)==1 else w.lower() if w[0].isdigit() else w.title() for w in fp.split('-')),lo=v[0],hi=v[-1] if v[-1]>v[0] else '',per='person' if pp else 'unit'))
assert set(out)==JSMQ,JSMQ-set(out)
json.dump(dict(date='2026-09-24',source=SRC,buildings=out),open('jsm_archived_rents.json','w'),indent=1); print(len(out),sum(map(len,out.values())))
