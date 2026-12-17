import json,math
from collections import Counter
m=json.load(open('cache/master.json')); c=(40.1080,-88.2280)
LEAD={'DailyIllini','Places'}
def d(e): return math.hypot((float(e['lat'])-c[0])*111320,(float(e['lng'])-c[1])*85100) if e['lat'] else None
B=Counter(); 
for e in m['entries']:
    fp=sorted({s['src'].replace(' (AppFolio)','') for s in e['src'] if s['src'] not in LEAD}); u=e.get('gis',{}).get('units'); dd=d(e)
    e['fp']=fp; e['d']=dd; 
    band='?' if dd is None else '<1.7k' if dd<1700 else '<2.6k' if dd<2600 else '<5k' if dd<5000 else '<9k' if dd<9000 else 'far'
    B[(e['city'],band,'fp' if fp else 'lead','5+' if u and u>=5 else '<5' if u else 'nounits')]+=1
for k,v in sorted(B.items(),key=str): print(k,v)
