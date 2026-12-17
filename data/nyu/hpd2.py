"""hpd2.py: live HPD registration lookup for the buildings the first pull had no agent for. Company names only."""
import json,urllib.request,urllib.parse,collections
A={"Aria 7 Platt":("1","PLATT STREET","7"),"EHS 301 First":("1","1 AVENUE","301"),"St. Mary's Residence":("1","EAST 72 STREET","225"),"Webster Apartments":("3","DUFFIELD STREET","229"),"19 St. Marks":("1","ST MARKS PLACE","19"),"EHS East Village Residence":("1","EAST 12 STREET","135"),
"Dansar":("1","EAST 22 STREET","34"),"66 Second Avenue":("1","2 AVENUE","66"),"37-39 West 16th Street":("1","WEST 16 STREET","37"),"26-30 Greenwich Avenue":("1","GREENWICH AVENUE","26"),"231-235 West 13th Street":("1","WEST 13 STREET","231"),"FOUND Study Midtown East":("1","LEXINGTON AVENUE","569"),
"Pearl House":("1","WATER STREET","160"),"111 Worth":("1","WORTH STREET","111"),"The Murray":("1","3 AVENUE","509"),"The Howell":("1","WILLIAM STREET","84"),"The Adele":("1","EAST 2 STREET","310"),"The Liane":("1","EAST 21 STREET","315")}
def q(ds,w): return json.load(urllib.request.urlopen('https://data.cityofnewyork.us/resource/'+ds+'.json?'+urllib.parse.urlencode({'$where':w,'$limit':50}),timeout=60))
out={}
for n,(b,s,h) in A.items():
    r=[x for x in q('tesw-yqqr',f"boroid='{b}' and streetname='{s}'") if int(''.join(c for c in x['lowhousenumber'] if c.isdigit()) or 0)<=int(h)<=int(''.join(c for c in x['highhousenumber'] if c.isdigit()) or 0)] if False else q('tesw-yqqr',f"boroid='{b}' and streetname='{s}' and (housenumber='{h}' or lowhousenumber='{h}' or highhousenumber='{h}')")
    c=set()
    for i in {x['registrationid'] for x in r}:
        for y in q('feu5-w2e2',f"registrationid='{i}'"):
            if y.get('corporationname'): c.add((y['type'],y['corporationname'],y.get('businesshousenumber','')+' '+y.get('businessstreetname','')))
    out[n]=sorted(c); print(n,len(r),sorted(c))
json.dump(out,open('cache/hpd2.json','w'),indent=1)
