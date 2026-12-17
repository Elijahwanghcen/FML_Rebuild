"""City rental registration contact, kept only when it is a company (step 4 of the double check). People's names are never printed or saved."""
import json,re,urllib.request,urllib.parse,sys
sys.path.insert(0,'../../aggregator'); sys.path.insert(0,'.')
R=json.load(open('roster_enrich.json')) if len(sys.argv)<2 else [{'canonical_name':x.get('name') or x['address'],'address':x['address'].title()} for x in json.load(open('small_unsourced.json'))]
CO=re.compile(r"\b(LLC|L\.L\.C|INC|LLP|LP|CORP|COMPANY|CO|MANAGEMENT|MGMT|MGT|PROPERT(Y|IES)|REAL ESTATE|REALTY|GROUP|RENTALS?|APARTMENTS?|ASSOCIATES|INVESTMENTS?|LIVING|PARTNERS(HIP)?|HOUSING|TRUST|RESIDENTIAL|SERVICES|HOLDINGS|VENTURES|CAPITAL|ENTERPRISES?)\b",re.I)

def q(a):
    u="https://data.seattle.gov/resource/j2xh-c7vt.json?"+urllib.parse.urlencode({"$where":f"upper(originaladdress1) like '{a.upper()}%'","$limit":20})
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40))
out={}
for b in R:
    pass
    a=b['address'].split(',')[0]; a=re.sub(r"\bSt\b","ST",a)
    try: rows=q(a)
    except Exception as e: print('ERR',a,str(e)[:60]); continue
    c=set()
    for r in rows:
        for k,v in r.items():
            if 'contact' in k.lower() or 'owner' in k.lower() or 'agent' in k.lower():
                if isinstance(v,str): c.add(v.strip() if CO.search(v) else '(a person)')
    out[b['canonical_name']]=sorted(c); print(b['canonical_name'],'|',a,'|',len(rows),'|',sorted(c))
json.dump(out,open('licence_contacts'+('_small' if len(sys.argv)>1 else '')+'.json','w'),indent=1)
