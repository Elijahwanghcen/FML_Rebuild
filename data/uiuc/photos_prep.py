"""raw/<slug>/gallery.html for manager buildings whose saved page is a script shell: image URLs from University Group's and Green Street's own property JSON."""
import json,re,os,sys
sys.path.insert(0,'../../aggregator')
from webtext import fetch_html
U={p['seo_url']:p for p in json.load(open('cache/mgr/ug_getallproperties.json'))['properties']}; PH=set(json.load(open('cache/ug_not_plans.json')))
G={}
for x in re.findall(r'class="property-info-json">(.*?)</script>',fetch_html('https://greenstrealty.com/properties/search/student','cache/peek',render='never'),re.S): p=json.loads(x); G[p['slug']]=p
pl=json.load(open('cache/greenst_plan_images.json')); ids=set()
def walk(v):
    if isinstance(v,dict): [walk(z) for z in v.values()]
    elif isinstance(v,list): [walk(z) for z in v]
    elif str(v).isdigit(): ids.add(str(v))
walk(pl); n=0
for p in json.load(open('listing_config.json'))['properties']:
    I=[]; pa=p['params']
    if p['backend']=='ugroup_property_json':
        B='https://admin.ugroupcu.com/property_images/'
        for s in ([pa['seo_url']] if isinstance(pa['seo_url'],str) else pa['seo_url']):
            q=U.get(s); 
            if not q: continue
            if q['fileupload']: I.append((B+'property/'+q['fileupload'],''))
            I+=[(B+'floor_plan/'+d['floor_plan'].replace(' ','%20'),'') for d in q['property_details'] if d['floor_plan'] in PH]
    elif p['backend']=='greenst_property_json':
        for s in ([pa['slug']] if isinstance(pa['slug'],str) else pa['slug']):
            q=G.get(s)
            if not q: continue
            I+=[(str(z.get('img') or z.get('id')),z.get('caption') or '') for z in ([{'img':q['img']}] if q.get('img') else [])+q['photos']+[a for f in q['fplans'] for a in f['album']]]
        I=[(f'https://greenstrealty.com/image/{i}/1200',c) for i,c in dict.fromkeys(I) if i not in ids]
    if not I: continue
    d='raw/'+p['objectID']; os.makedirs(d,exist_ok=True); n+=1
    open(d+'/gallery.html','w').write('<html><body>'+''.join(f'<img src="{u}" alt="{re.sub(chr(34),"",c)}">' for u,c in list(dict.fromkeys(I))[:25])+'</body></html>')
print('gallery pages',n)
