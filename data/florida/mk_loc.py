import json,re,unpriced as X
nm={X.slugify(b['canonical_name']):b['canonical_name'] for b in X.R}
P=[{'name':nm['cabana-beach'],'backend':'text_rows','url':'https://www.cbgainesville.com/floor-plans/','params':{'fetch':'http','patterns':[{'pattern':r'(?P<name>\d×\d [A-Z][\w ]{2,28}?) (?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. Starting at (?:\$[\d,]+ )?\$(?P<price>[\d,]+)'}],'note':'current price; the crossed-out price is higher'}}]
json.dump(P,open('cand_cab.json','w'))
L=[{'name':nm[s],'backend':c['backend'],'url':c['url'],'params':c.get('params') or {},'source_type':'locator','note':'only a local locator publishes this building'} for s,c in X.C.items() if re.search('swamp|gatorr',c['url']) and s!='cabana-beach' and s in nm]
json.dump(L,open('pins_locator.json','w'),indent=1); print(len(L))
