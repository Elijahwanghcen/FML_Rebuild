import sys,re,glob,os,json; sys.path.insert(0,'../../aggregator')
from webtext import to_text
import unpriced as X
H=set(json.load(open('held.json'))); W=re.compile(r'(?i)pool|fitness|gym|washer|laundry|dishwasher|patio|balcon|granite|stainless|parking|pet.friendly|furnished|clubhouse|grill|air condition|closet|hardwood|vinyl')
few=[];go=[]
for b in X.R:
    if b['canonical_name'] in H: continue
    s=X.slugify(b['canonical_name']); f=f'raw/{s}/amenities.json'; a=json.load(open(f)) if os.path.exists(f) else {}; 
    if a.get('n',0)>=5: continue
    m=json.load(open(f'raw/{s}/meta.json')).get('pages',{}) if os.path.exists(f'raw/{s}/meta.json') else {}; w=set()
    for k,u in m.items():
        p=f'raw/{s}/{k}.html'
        if os.path.exists(p) and not re.search('swamprent|gatorrent|condosingaines|savvygaines|dawnrealty|bexrealty',u or ''): w|={x.lower() for x in W.findall(to_text(open(p,errors='replace').read(),keep_links=False))}
    few.append((s,a.get('n',0),len(w))); 
    if len(w)>=4: go.append(s)
print('under 5:',len(few),'| with amenity words on own pages:',len(go)); print(go); print('no text:',[x[0] for x in few if x[2]<4]); open('llm_ids.txt','w').write('\n'.join(go))
