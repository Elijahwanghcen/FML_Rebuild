"""Public NYC data for the NYU area: PLUTO lots with 20+ homes and HPD registrations + managing agents. Company names only; no persons stored."""
import json,urllib.request,urllib.parse,time
from pathlib import Path
D=Path(__file__).parent/'cache'
B='https://data.cityofnewyork.us/resource/'
def q(ds,**k):
    out=[];o=0
    while 1:
        u=B+ds+'.json?'+urllib.parse.urlencode({**{'$'+a:b for a,b in k.items()},'$limit':50000,'$offset':o})
        r=json.loads(urllib.request.urlopen(u,timeout=120).read());out+=r
        if len(r)<50000:return out
        o+=50000
Z_M="10001 10002 10003 10004 10005 10006 10007 10009 10010 10011 10012 10013 10014 10016 10017 10018 10019 10036 10038 10280 10282".split()
Z_B="11201 11205 11206 11211 11217 11222 11238 11249 11231 11215 11101 11109".split()
z=",".join(f"'{x}'" for x in Z_M+Z_B)
pl=q('64uk-42ks',select='bbl,borough,block,lot,address,zipcode,bldgclass,unitsres,yearbuilt,numfloors,ownername,latitude,longitude,bldgarea,condono',where=f"zipcode in({z}) and unitsres>=20")
json.dump(pl,open(D/'pluto.json','w'));print('pluto',len(pl))
rg=q('tesw-yqqr',where=f"zip in({z})",select='registrationid,buildingid,boro,housenumber,lowhousenumber,highhousenumber,streetname,zip,block,lot,bin,registrationenddate')
print('hpd reg',len(rg))
blk={(p['borough'],str(int(p['block'])),str(int(p['lot']))) for p in pl}
bm={'MANHATTAN':'MN','BROOKLYN':'BK','QUEENS':'QN'}
rg=[r for r in rg if (bm.get(r['boro']),r.get('block'),r.get('lot')) in blk]
ids=sorted({r['registrationid'] for r in rg});print('matched regs',len(rg),len(ids));C={}
for i in range(0,len(ids),400):
    for c in q('feu5-w2e2',where="type in('Agent','CorporateOwner') and registrationid in("+",".join(f"'{x}'" for x in ids[i:i+400])+")",select='registrationid,type,corporationname,contactdescription'):
        if c.get('corporationname'): C.setdefault(c['registrationid'],{})[c['type']]=c['corporationname']; C[c['registrationid']].setdefault('desc',c.get('contactdescription'))
for r in rg: r['contacts']=C.get(r['registrationid'],{})
json.dump(rg,open(D/'hpd.json','w'));print('contacts',len(C))
