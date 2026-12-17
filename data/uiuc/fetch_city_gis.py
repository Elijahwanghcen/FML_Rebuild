"""City of Champaign open GIS data (no login): address points (with units) and the 'Apartments' layer."""
import json,urllib.request,urllib.parse,time
from pathlib import Path
B="https://gisportal.champaignil.gov/ms/rest/services/Open_Data/Open_Data/MapServer"
def grab(l,fields):
    out,off=[],0
    while True:
        q=urllib.parse.urlencode({"where":"1=1","outFields":fields,"outSR":4326,"f":"geojson","resultOffset":off,"resultRecordCount":2000})
        d=json.load(urllib.request.urlopen(f"{B}/{l}/query?{q}",timeout=90)); f=d.get("features",[]); out+=f; off+=len(f)
        if len(f)<2000: return out
        time.sleep(.4)
c=Path(__file__).parent/'cache'
a=grab(8,"*"); (c/'champaign_apartments.json').write_text(json.dumps(a)); print('apts',len(a),a[0]['properties'])
p=grab(7,"AddNum,StreetPreDir,StreetName,StreetPostType,StreetAddress,CompSubAddress,City,ZipCode,Residential,Status,UIUC,Landmark,ParcelNumber"); (c/'champaign_addr.json').write_text(json.dumps(p)); print('addr',len(p),p[0]['properties'])
