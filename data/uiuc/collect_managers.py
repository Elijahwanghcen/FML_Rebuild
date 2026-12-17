#!/usr/bin/env python3
"""Local managers' own building lists -> cache/mgr_rows.json
One row per building page: manager, name, address, city, lat, lng, url, units (manager's own count, else ""), kind, extra.
Feeds: Green Street (JSON in page), University Group (its public JSON), everything else = sitemap building pages."""
import json,re,sys,html,os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from common import http_get
import lxml.html
H=os.path.dirname(os.path.abspath(__file__)); C=H+'/cache/mgr'; os.makedirs(C,exist_ok=True)
rows=[]
def add(manager,name,address,city,url,lat='',lng='',units='',kind='',extra=None):
    rows.append(dict(manager=manager,name=html.unescape(name or '').strip(),address=html.unescape(address or '').strip(),city=(city or '').strip().title(),lat=lat,lng=lng,url=url,units=units,kind=kind,extra=extra or {}))
# Green Street
h=fetch_html('https://greenstrealty.com/properties/search/student',H+'/cache/peek',render='never')
for x in re.findall(r'class="property-info-json">(.*?)</script>',h,re.S):
    p=json.loads(x); add('Green Street Realty',p['address_1'],p['address_1'],p['city'],p['url'],float(p['latitude'] or 0) or '',float(p['longitude'] or 0) or '','',p['type_of_property'] or '',{'subtitle':p['subtitle'],'nplans':len(p['fplans']),'sfh':p['single_family_home']})
# University Group
for p in json.load(open(C+'/ug_getallproperties.json'))['properties']:
    u=sum(int(d['units']) for d in p['property_details'] if str(d['units']).isdigit())
    add('University Group',p['page_heading'],p['streat_address'],p['city'],'https://ugroupcu.com/property-details/'+p['seo_url'],float(p['latitude'] or 0) or '',float(p['longitude'] or 0) or '',u,'House' if p['property_type']=='1' else 'Apartment',{'nplans':len(p['property_details'])})
SITES={ # manager: (sitemap urls, url filter)
 'Smile Student Living':(['https://www.smilestudentliving.com/sitemap.xml'],r'/property/[^/]+$'),
 'Ramshaw':(['https://ramshaw.com/sitemap_index.xml','https://ramshaw.com/wp-sitemap.xml','https://ramshaw.com/sitemap.xml'],r'/properties/[^/]+/$'),
 'MHM Properties':(['https://mhmproperties.com/sitemap_index.xml','https://mhmproperties.com/wp-sitemap.xml','https://mhmproperties.com/sitemap.xml'],r'/property/[^/]+/$'),
 'JSJ Management':(['https://www.jsjmanagement.com/sitemap.xml'],r'.'),
 'Royse + Brinkmeyer':(['https://www.roysebrinkmeyer.com/sitemap.xml'],r'.'),
 'Wampler':(['https://www.wamplerapartments.com/sitemap.xml'],r'/listings/'),
 'TLT Properties':(['https://www.tltproperties.com/sitemap.xml'],r'/properties/[^/]+'),
 'PPM':(['https://www.ppmrent.com/sitemap.xml'],r'/properties/'),
}
if __name__=='__main__':
    probe=json.load(open(H+'/cache/pmprobe.json')); P=list(probe.values()) if isinstance(probe,dict) else probe
    json.dump(rows,open(H+'/cache/mgr_rows.json','w'),indent=0)
    from collections import Counter; print(Counter(r['manager'] for r in rows))
    for v in P: print(v[0], v[4], v[5][:4])
