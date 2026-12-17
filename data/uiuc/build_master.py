"""All leads -> cache/master.json: one entry per street address, with managers' own pages, directory/Places evidence and the city unit count."""
import json,re,sys,os,html,math
from collections import defaultdict
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html
from urllib.parse import unquote
H=os.path.dirname(os.path.abspath(__file__)); C=H+'/cache/'
ORD={'1st':'first','2nd':'second','3rd':'third','4th':'fourth','5th':'fifth','6th':'sixth','7th':'seventh'}
SUF={'street':'st','avenue':'ave','drive':'dr','road':'rd','court':'ct','lane':'ln','place':'pl','boulevard':'blvd','circle':'cir','terrace':'ter','parkway':'pkwy'}
SUFS=set(SUF)|set(SUF.values())
DIR={'north':'n','south':'s','east':'e','west':'w'}
def key(addr,city=''):
    """(number, street name without direction/suffix) ; numbers may be ranges -> first number"""
    a=html.unescape(unquote(addr or '')).lower().replace('½',' 1/2').replace('&',' & ')
    a=re.sub(r'[.,#]',' ',a); a=re.sub(r'\s+',' ',a).strip()
    R=r'(\d+)[a-c]?(?:\s*(?:-|&|and|/)\s*\d+)*(?: 1/2)?\s+(.*)'
    m=re.match(R,a) or re.search(r'(?:apts|residence|quarters|apartments) +'+R,a)
    if not m: return None
    w=[DIR.get(x,ORD.get(x,x)) for x in m.group(2).split()]
    w=[SUF.get(x,x) for x in w]
    d=''
    while w and w[0] in ('n','s','e','w') and len(w)>1: d=w[0]; w=w[1:]
    out=[]
    if w and w[0]=='colorado' : pass
    for x in w:
        if x in ('-','champaign','urbana','savoy','il','apt','unit','ste','suite'): break
        if x in SUFS and out: break
        if re.fullmatch(r'\d+\w*',x) and out: break
        out.append(x)
    return m.group(1)+' '+(d+' ' if d else '')+' '.join(out).replace('prarie','prairie') if out else None
def dist(a,b,c,d): 
    return math.hypot((a-c)*111320,(b-d)*111320*math.cos(math.radians(a)))
E={} # key|city -> entry
def city_of(c): 
    c=(c or '').lower()
    return 'Urbana' if 'urbana' in c else 'Savoy' if 'savoy' in c else 'Champaign' if 'champaign' in c else ''
def put(addr,city,src,**kw):
    k=key(addr); city=city_of(city)
    if not k: noaddr.append((addr,city,src,kw)); return
    e=E.setdefault(k+'|'+city,dict(key=k,city=city,address=addr.strip(),lat='',lng='',src=[]))
    if kw.get('lat') and not e['lat']: e['lat'],e['lng']=kw['lat'],kw['lng']
    e['src'].append(dict(src=src,**{a:b for a,b in kw.items() if a not in('lat','lng')}))
noaddr=[]
def num(x):
    m=re.search(r'\d+',str(x or '')); return int(m.group()) if m else 0
if __name__=='__main__':
    for r in json.load(open(C+'mgr_rows.json')): put(r['address'],r['city'],r['manager'],name=r['name'],url=r['url'],units=r['units'],kind=r['kind'],lat=r['lat'],lng=r['lng'],**({'subtitle':r['extra'].get('subtitle')} if r['extra'].get('subtitle') else {}))
    URB=re.compile(r'lincoln|gregory|stoughton|clark|springfield|green|illinois|nevada|oregon|busey|elm|euclid|mccullough|goodwin|main|coler|birch|harvey|western|california|iowa',re.I)
    for p in json.load(open(C+'mgr_pages.json')):
        m,u,t=p['manager'],p['url'],p['title']; s=u.rstrip('/').rsplit('/',1)[1]
        if m in('Roland Realty','Wampler','Prime Property','JSJ Management','Royse + Brinkmeyer','Colony'): continue
        a=re.sub(r'-',' ',unquote(s)); ci=''
        if m=='Smile Student Living':
            if s in('mosaic',): continue
            if s.startswith('busey-court'): a='303 S Busey Ave'
            put(a,(p['addrs'] or ['x, Champaign'])[0].rsplit(',',1)[1],m,name=t.split('|')[0].strip()[:80],url=u); continue
        good=[x for x in p['addrs'] if key(x) and key(x).split()[0]==a.split()[0]]
        if good: ad=max(good,key=len); a,ci=ad.rsplit(',',1)
        elif m in('MHM Properties','TLT Properties'): ci='Champaign'
        elif m in('Bailey','Neves'): ci='Urbana'
        elif p['addrs'] and m!='MHM Properties': a,ci=p['addrs'][-1].rsplit(',',1)
        if m=='TLT Properties' and re.search('balmoral|bell|center|livingston|buchanan|market|broadway|reynolds|pease|second|garrard|washington$|elm$',s) and 'w-washington' not in s: continue
        full=re.match(r'(?:[\w ]+- ?)?(\d[^,]*?)(?:, (Champaign|Urbana|Savoy)| (Urbana|Champaign))',t) if m=='Ramshaw' else None
        if full: a=full.group(1); ci=full.group(2) or full.group(3)
        put(a,ci,m,name=t.split(' - ')[0][:80],url=u)
    h=fetch_html('https://jsmliving.com/buildings',H+'/cache/peek',render='never')
    import lxml.html
    for a in lxml.html.fromstring(h.encode()).xpath('//a[contains(@href,"/node/")]'):
        n=a.text_content().strip()
        if re.match(r'\d',n): put(n.split(' - ')[0],'Urbana' if re.search('Gregory$|Lincoln|Oregon|Nevada',n) and '102 E' not in n else 'Champaign','JSM Living',name=n,url='https://jsmliving.com'+a.get('href') if a.get('href').startswith('/') else a.get('href'))
    for n in '112 E. Green St|202 E. John St|519 E. Green St|410 E. Green St|509 E. Green St|403 E. Green St|406 E. Green St|408 E. Green St|621 E. Green St|624 S. Fifth St'.split('|'): put(n,'Champaign','Bankier',name=n,url='https://bankierapartments.com/')
    from smaps import smap
    for u in smap('https://www.roland-realty.com/'):
        if '/unit-listings/' not in u: continue
        s=u.rsplit('/',1)[1]; s=re.sub(r'-5-','-',s,1); k=s.replace('-',' ')
        put(k,'Urbana' if re.search(r'illinois|w-high',s) else 'Champaign','Roland Realty',name=s,url=u)
    import lxml.html as LH
    for af,m in dict(fairlawn='Fairlawn',ram='Ramshaw',jsjproperty='JSJ Management',roysebrinkmeyer='Royse + Brinkmeyer',weinercompanies='Weiner Companies',campuspm='CPM').items():
        r=LH.parse(C+f'mgr/{af}.html').getroot()
        for c in r.xpath('//div[contains(@class,"listing-item")]'):
            ad=c.xpath('.//*[contains(@class,"js-listing-address")]/text()')
            if ad and re.search('Champaign|Urbana|Savoy',ad[0],re.I): put(ad[0],ad[0].rsplit(',',2)[-2],m+' (AppFolio)',name=ad[0],url=f'https://{af}.appfolio.com/listings')
    for n in '404 S Prairie|303 E Main|205 S Lynn|507 W Springfield|108 W Charles|708 W Springfield|803 W Springfield|606 W Healey|403 W White|311 W Springfield|507 W White|309 W Springfield|506 W White'.split('|'):
        put(n,'Urbana' if n.startswith('303 E') else 'Champaign','Moisson Properties',name=n,url='https://www.moissonproperties.net/'+{'506 W White':'copy-of-506-w-white','311 W Springfield':'311-w-springfield-1bdr'}.get(n,n.lower().replace(' ','-')))
    for n,u in {'1010 S Anderson St':'1010anderson','1804 S Vine St':'1804vine','1004 S Anderson St':'1004anderson','1009 S Webber St':'1009webber','1007 S Webber St':'1007webber','511 W Nevada St':'511nevada','705 W High St':'705high','2010 S Race St':'2010race','801 S Elm St':'801elm'}.items(): put(n,'Urbana','CMT Apartments',name=n,url='https://cmtapartments.com/'+u)
    for k,u in {'301 W University Ave':'u-301','305 W Washington St':'305-lofts','2414 N Neil St':'2414-neil','707 W Springfield Ave':'707---luxe','512 W Clark St':'512-clark','302 W Clark St':'302-w-clark-st'}.items():
        put(k,'Urbana' if k.startswith('707') else 'Champaign','JSJ Management',name=k,url='https://www.jsjmanagement.com/'+u)
    for k,u in {'520 N Neil St':'520','17 E University Ave':'inman','408 S Prairie St':'property-page/408-s-prairie'}.items(): put(k,'Champaign','Royse + Brinkmeyer',name=k,url='https://www.roysebrinkmeyer.com/'+u)
    put('217 S Neil St','Champaign','CPM',name='217 Neil',url='https://www.cpm-apts.com/communities.html')
    for x in [('309 E Green St','Champaign','309 Green'),('707 S Third St','Champaign','Suites at Third'),('302 E John St','Champaign','Tower at Third')]: put(x[0],x[1],'American Campus',name=x[2],url='https://www.americancampus.com/student-apartments/il/champaign')
    for p in json.load(open(C+'di_rows.json')): put(p['street'],p['city'],'DailyIllini',name=p['name'],url=p['url'],lat=p['lat'],lng=p['lng'])
    for p in json.load(open(H+'/cand_places.json')):
        put(p.get('address',''),p.get('address','').split(',')[1] if p.get('address','').count(',')>1 else '','Places',name=p['name'],url=p.get('url',''),lat=p.get('lat'),lng=p.get('lng'))
    G=defaultdict(lambda:dict(units=0,n=0,stories=0,types=set(),names=set(),mgr=set()))
    for f in json.load(open(C+'champaign_apartments.json')):
        q=f['properties']; k=key(q.get('Address') or '')
        if not k: continue
        g=G[k]; g['units']+=num(q.get('Units')); g['n']+=1; g['stories']=max(g['stories'],num(q.get('Stories'))); g['types'].add(q.get('Building_Type')); g['names']|={q.get('Building_Name'),q.get('Complex_Name')}; g['mgr'].add(q.get('Managing_Company'))
        c=f['geometry']['coordinates']
        while isinstance(c[0],list): c=c[0]
        g['lat'],g['lng']=c[1],c[0]; g['parcel']=q.get('Parcel'); g['addr']=q.get('Address')
    for k,g in G.items(): 
        for a in('types','names','mgr'): g[a]=sorted(str(x).strip() for x in g[a] if x and str(x).strip())
    def nod(k): p=k.split(); return ' '.join([p[0]]+(p[2:] if len(p)>2 and p[1] in 'nsew' else p[1:]))
    bare=defaultdict(list)
    for k in G: bare[nod(k)].append(k)
    # entries without a direction, or whose city was missing: adopt the only city match
    for kk,e in list(E.items()):
        if e['city']!='Urbana' and e['key'] not in G and len(bare[nod(e['key'])])==1 and nod(e['key'])==e['key']:
            n=bare[e['key']][0]; t=E.get(n+'|Champaign')
            if t: t['src']+=e['src']; del E[kk]
            else: e['key']=n; e['city']='Champaign'
    # city rows typed without a direction: attach to the nearby entry with the same number and street
    for k in [k for k in G if nod(k)==k]:
        c=[e for e in E.values() if e['city']!='Urbana' and nod(e['key'])==k and e['key'] not in G and (not e['lat'] or dist(float(e['lat']),float(e['lng']),G[k]['lat'],G[k]['lng'])<250)]
        if len(c)==1: G[c[0]['key']]=G.pop(k)
    U={key(r['property_address']):r for r in json.load(open(C+'urbana_rental.json')) if key(r.get('property_address') or '')}
    for e in E.values():
        if e['city']!='Urbana' and e['key'] in G: e['gis']=G[e['key']]; 
        if e['city']!='Champaign' and e['key'] in U: e['urbana_grade']=U[e['key']].get('grade') or 'listed'; g=U[e['key']].get('georeference') or {}; 
        if 'gis' in e and not e['lat']: e['lat'],e['lng']=e['gis']['lat'],e['gis']['lng']
    json.dump(dict(entries=list(E.values()),noaddr=noaddr,gis=G),open(C+'master.json','w'),indent=0,default=list)
    L=list(E.values()); print(len(L),'addresses;',len(noaddr),'without'); from collections import Counter
    print(Counter(e['city'] for e in L)); print('gis matched',sum('gis' in e for e in L),'>=5 units',sum(e.get('gis',{}).get('units',0)>=5 for e in L))
    c0=(40.1080,-88.2280); have={e['key'] for e in L if e['city']!='Urbana'}
    miss=[(g['units'],round(dist(*c0,g['lat'],g['lng'])),g['addr'],g['names'],g['types'],g['mgr']) for k,g in G.items() if g['units']>=5 and k not in have and dist(*c0,g['lat'],g['lng'])<2500]
    miss.sort(reverse=True); print(len(miss),'city buildings >=5 units within 2.5 km with no lead'); json.dump(miss,open(C+'gis_missing.json','w'),indent=0)
    for x in miss[:70]: print(x)
