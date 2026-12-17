"""Read the public AppFolio listings page of each UMN-area manager once: address, beds, rent per vacant unit (evidence for address_match pins)."""
import sys,json,re
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import common, listing_adapters, listing_adapters_extra as X, lxml.html
out={}
for p in sys.argv[1:]:
    try:
        r=lxml.html.fromstring(X.HX.fetch(f"https://{p}.appfolio.com/listings")); L=[]
        for c in r.xpath(f"//div[{X._cls('listing-item')}]"):
            a=X._t(X._first(c,f".//*[{X._cls('js-listing-address')}]")); f={X._t(X._first(d,'.//dt')).lower():X._t(X._first(d,'.//dd')) for d in c.xpath(f".//div[{X._cls('detail-box__item')}]")}
            L.append([a,f.get('rent'),f.get('bed / bath'),f.get('available')])
        out[p]=L; print(p,len(L))
    except Exception as e: print(p,'ERR',str(e)[:80])
f=common.DATA/'minnesota'/'cache'/'appfolio_survey.json'; old=json.loads(f.read_text()) if f.exists() else {}; old.update(out); f.write_text(json.dumps(old,indent=0))
