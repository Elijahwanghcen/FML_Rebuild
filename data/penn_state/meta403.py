import json,os
A={"vairo-village":("https://www.vairovillage.com/state-college/vairo-village/","conventional"),"tremont-student-living":("https://www.tremontstudentliving.com/state-college/tremont/","student"),
"south-view-apartments-and-townhomes":("https://www.southviewstatecollege.com/state-college/south-view-apartments-and-townhomes/","conventional"),"southgate-apartments":("https://www.southgatestatecollege.com/state-college/southgate-apartments-and-townhomes/","conventional"),
"briarwood-apartments-and-townhomes":("https://www.morgan-properties.com/apartments/pa/state-college/briarwood/",None)}
for s,(u,f) in A.items():
    U={"home":u,"floorplans":u+(f or '')+"/","amenities":u+"amenities/","gallery":u+"photos/"}
    p={k:v for k,v in U.items() if os.path.exists(f'raw/{s}/{k}.html')}
    json.dump(dict(slug=s,seed=u,pages=p,platforms=["entrata"] if f else [],status="ok" if p else "no_website",read_with="shared scrape browser, plain load (site answers scripts with 403)"),open(f'raw/{s}/meta.json','w'),indent=1); print(s,list(p))
