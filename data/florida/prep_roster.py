"""roster_ranked.json -> roster_final.json with unique names, over-merged rows split, ad titles stripped from aliases.
Re-runnable after a Reddit re-merge. Then: apply_resolutions.py florida roster_final.json"""
import json,re,copy
R=json.load(open('roster_ranked.json')); out=[]; seen={}
AD=re.compile(r'sublease|sublet|relet|takeover|\broom|furnish|close to|near uf|apartment \w{0,3}\d|apt\b|unit |building|condo\.|bedroom|bus route|available|looking for|summer 20|\$|private|complex$|multi unit|hugh house|court$|pool$|house of|hyper legends|renovated|[^\x00-\x7f’–°é+®]|^\d+ |#',re.I)
for b in R:
    b=copy.deepcopy(b); n=b['canonical_name']; a=b.get('address') or ''
    b['aliases']=[x for x in b.get('aliases') or [] if not AD.search(x)]
    if n=='Casablanca West' and '502 NW 16th' in a: n="AMJ Group office (502 NW 16th Ave)"; b['aliases']=[]
    if n=='Bivens Cove': b['website']=None; b['place_id']=json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'private','place_overrides.json')))['Bivens Cove']; b['aliases']=[x for x in b['aliases'] if 'Tivoli' not in x]
    if n=='Greenwich Green': b['aliases']=[]
    if n=='Holly Heights': b['aliases']=[x for x in b['aliases'] if x!='Holly Heights Apartments']   # that name and site are Linton Oaks
    if n.startswith('Hub'): b['aliases']=[x for x in b['aliases'] if x.lower() not in('hub on campus','hub','the hub')]   # two Hubs here
    if n=='The Standard Private Room': b['aliases']=['The Standard']
    if n=='Oxford Terrace I Condominiums': n='Oxford Terrace Condominiums'; b['aliases']=['Oxford Terrace I','Oxford Terrace II']
    if n=='Kensington North Condominiums': b['aliases']=['Kensington North']
    if n=='Theory Gainesville': b['aliases']=[]
    b['canonical_name']=b['name']=n; out.append(b)
json.dump(out,open('roster_final.json','w'),indent=1); print(len(out))
