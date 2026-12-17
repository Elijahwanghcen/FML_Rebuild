"""CCM's own unit feed (RentManager web service behind ccmleasing.com/property-listings): every page -> cache/ccm_units.json"""
import re,json,html,sys; from pathlib import Path
from get import get
D=Path(__file__).parent; B="https://crmc.ua.rentmanager.com/search_result?command=search_result&template=default&page={p}&start={s}&corpid=crmc&mode=javascript&locations=1&orderby=aunituserdef_street%20name"
out=[];n=1;p=1
while p<=n:
    h=get(f'ccm_p{p}',B.format(p=p,s=(p-1)*10)).replace('\\"','"'); n=int(re.search(r'Page \d+ of (\d+)',h)[1])
    for b in h.split('<div class="listing">')[1:]:
        a=re.search(r'listingAddress"> <a href="([^"]+)"> ?(.*?)</a>',b,re.S); d=re.search(r'listingDetails">(.*?)</div>',b,re.S)
        t=lambda x: re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',x or ''))).strip()
        pr=re.search(r'listingPrice">(.*?)</div>',b,re.S); de=re.search(r'listingDescription">(.*?)</div>',b,re.S)
        out.append({'id':re.search(r'unitID=(\d+)',a[1])[1],'addr':t(a[2]),'det':t(d[1]),'price':t(pr and pr[1]),'desc':t(de and de[1])[:400]})
    p+=1
(D/'cache/ccm_units.json').write_text(json.dumps(out,indent=1)); print(n,'pages',len(out),'units',len({x['id'] for x in out}))
