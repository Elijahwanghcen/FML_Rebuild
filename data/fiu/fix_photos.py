"""Hand-checked photo set (every candidate looked at, 2026-12-15): out/photos.auto.json (automatic pick) -> out/photos.json."""
import json,shutil,os,re
P='out/photos.json'; A='out/photos.auto.json'
if not os.path.exists(A): shutil.copy(P,A)
auto=json.load(open(A)); out=json.loads(json.dumps(auto)); C={**json.load(open('photo_check/cand.json')),**json.load(open('photo_check/cand2.json'))}
SRC={'doral-west':'https://www.doralwestaptsfl.com/photos/','miline-miami':'https://www.milinemiami.com/photos/'}
PICK={'royal-palms':[(2, 'Entrance and building'), (3, 'Pool'), (8, 'Apartment kitchen'), (6, 'Fitness center'), (24, 'Bedroom')],
'international-club-apartments':[(3, 'Building exterior'), (2, 'Pool'), (13, 'Fitness center'), (7, 'Apartment interior'), (9, 'Picnic area and playground')],
'lago-club':[(12, 'Buildings on the lake'), (7, 'Pool'), (14, 'Fitness center'), (10, 'Apartment kitchen'), (9, 'Picnic area')],
'fontainebleau-milton-apartments':[(4, 'Pool and buildings'), (3, 'Entrance sign'), (9, 'Fitness center'), (35, 'Apartment kitchen'), (13, 'Billiards room')],
'advenir-at-university-park':[(10, 'Pool and buildings'), (2, 'Living room'), (4, 'Apartment kitchen'), (14, 'Fitness center'), (6, 'Bedroom')],
'art-88':[(14, 'Buildings and walkway'), (15, 'Pool'), (5, 'Apartment kitchen'), (12, 'Fitness center'), (8, 'Living room')],
'alameda-west':[(3, 'Building exterior'), (2, 'Pool'), (8, 'Resident lounge'), (17, 'Fitness center'), (30, 'Apartment kitchen')],
'waterford-point':[(30,'Building exterior'),(0,'Pool'),(21,'Poolside cabana'),(34,'Entrance sign'),(1,'Living room')],
'lapis':[(1,'Building exterior'),(17,'Pool and sun deck'),(28,'Two-story resident lounge'),(25,'Fitness center'),(32,'Apartment kitchen')],
'paraiso-at-fountain-square':[(11,'Entrance and sign'),(12,'Pool and building'),(21,'Fitness center'),(4,'Living room'),(2,'Apartment kitchen')],
'coral-haven-apartments':[(6,'Pool and building'),(16,'Tennis court'),(14,'Picnic area'),(8,'Laundry room'),(10,'Leasing office')],
'atala-apartments':[(2,'Building exterior'),(4,'Pool'),(24,'Resident lounge'),(30,'Fitness center'),(13,'Pickleball court')],
'275-fontaine-parc':[(8,'Building and pool at dusk'),(1,'Pool deck'),(26,'Living room and kitchen'),(30,'Bedroom'),(19,'Apartment kitchen')],
'identity-miami':[(2,'Building exterior'),(5,'Courtyard lounge'),(16,'Game room'),(17,'Living room'),(6,'Bedroom')],
'the-trail-lofts':[(7,'Pool and buildings'),(3,'Aerial view'),(6,'Living room'),(1,'Bedroom')],
'7-west':[(14,'Leasing office and mural'),(27,'Pool'),(22,'Fitness center'),(3,'Living and dining room'),(5,'Bedroom')],
'109-tower':[(28,'Towers and pool'),(26,'Game room'),(35,'Fitness center'),(1,'Living room'),(3,'Apartment kitchen')],
'the-one-at-university-city':[(18,'Building and pool'),(2,'Lobby'),(16,'Roof terrace'),(25,'Fitness center'),(10,'Game room')],
'amli-8800':[(19,'Building exterior'),(0,'Pool'),(13,'Clubroom'),(7,'Fitness center'),(25,'Living room and kitchen')],
'doral-view':[(17,'Building exterior'),(12,'Pool'),(15,'Apartment kitchen')],
'doral-west':[(0,'Entrance'),(2,'Pool and clubhouse'),(33,'Lake and buildings'),(16,'Fitness center'),(8,'Living room')],
'miline-miami':[(3,'Building exterior'),(18,'Pool'),(4,'Resident lounge'),(23,'Fitness center'),(8,'Living room')]}
ORDER={'4th-street-commons':[2,1,3,0,4],'four-quarters':[1,3,4,0],'terrazul':[4,0,2,1],'upland-park':[3,2,4,0,1],'sweetwater-house':[0]}
old={k:{g['src']:g for g in v['gallery']} for k,v in auto.items()}
for k,L in PICK.items():
    g=[]
    for i,t in L:
        u=re.sub('^http:','https:',C[k][i]); o=old.get(k,{}).get(u,{})
        pg=SRC.get(k) or o.get('source_page') or (json.load(open(f'raw/{k}/meta.json'))['pages'].get('gallery') or json.load(open(f'raw/{k}/meta.json'))['pages']['home'])
        g.append({'src':u,'title':t,'source_page':pg,**{x:o[x] for x in('w','h') if x in o}})
    out[k]['gallery']=g
# 2026-12-16 wide pass: new buildings, every automatic pick looked at by eye; indexes kept (stock people/pets/flowers, logos, a neighbour (IKEA) dropped)
KEEPNEW={'the-point-at-lakeside':[0,1,3],'advenir-at-ludlam-trail':[0,1,2],'ludlam-plaza-apartments':[0],'sanctuary-doral':[1,2,3,4],'sunset-gardens':[0,2,3,4],
'camden-doral-apartments':[0],'windsor-at-doral':[0,2],'palma-downtown-doral':[],'the-landmark-south':[1,2,3,4],'leksa-at-cityplace':[2,3,4],'windsor-ludlam-trail-apartments':[0],'palms-of-doral':[1,2,3,4]}
for k,ix in KEEPNEW.items(): out[k]['gallery']=[auto[k]['gallery'][i] for i in ix]
# wave 2 (2026-12-16): every automatic pick looked at by eye; stock people/pets, logos, duplicates, renderings of unbuilt phases, a video thumbnail dropped
KEEP2={'crest-at-pinecrest-apartments':[1,2,3,4],'the-atlantic-doral':[2,3,4],'hyve-dadeland':[0,1,3,4],'avalon-south-miami':[0,4],'alexan-roxy':[0,1,2,3],'alexan-kendall':[1,2,3,4],
'the-plaza-coral-gables':[0],'the-reserve-at-the-plaza':[1,2,4],'grand-at-doral':[],'the-henry':[0,1,2,4],'gibson-plaza-apartments':[0,2,3,4],'las-terrazas-hialeah':[],
'zoi-house-grove':[0,1,3],'grove-central-residences':[0,2,3,4],'legacy-meadowgreen':[0,2,3,4],'legacy-las-palmas':[0,1,2,3],'residences-at-grove-station':[0,1,2,4],
'pine-park-villas':[0,1,3],'regency-parc':[],'gables-galiano':[0,1,2],'avalon-kendall':[0,4],'lago-paradiso-at-the-hammocks':[0,1,2,4],'ecco-lofts':[1,2,3]}
for k,ix in KEEP2.items():
    if k in auto: out[k]['gallery']=[auto[k]['gallery'][i] for i in ix]
# last photo step 2026-12-16 (own home pages, one clean load each, looked at by eye): stock people/pets/beach, swimmers, maps, neighbours dropped
KEEP3={'pearl-dadeland':[0,1,2,3,4],'colony-at-dadeland-apartments':[0,1,2,3,4],'vista-lago-at-the-hammocks':[0,1,2,3,4],'green-house-at-dadeland-apartments':[1,2,4],'pura-vida-hialeah':[0,4],
'the-point-at-coral-gables':[0,1,2,3,4],'palma-downtown-doral':[],'las-terrazas-hialeah':[],'aciano-hialeah':[]}
for k,ix in KEEP3.items():
    if k in auto: out[k]['gallery']=[auto[k]['gallery'][i] for i in ix]
for k,o in ORDER.items(): out[k]['gallery']=[auto[k]['gallery'][i] for i in o]
out['iberia-plaza-apartments']['gallery']=[{'src':'https://www.southmiamirentals.com/image/127828255.jpg','title':'Iberia Plaza Entrance','source_page':'https://www.southmiamirentals.com/gallery.html'}]
out['springtree-apartments']={'candidates':3,'gallery':[{'src':'https://www.pmiflorida.com/wp-content/uploads/2025/08/SpringtreeApt.jpg','title':'Building exterior','source_page':'https://pmiflorida.com/property/springtree/'}]}
out['giovanna-apartments']={'candidates':3,'gallery':[{'src':f'https://static.wixstatic.com/media/{u}~mv2.jpg','title':'Giovanna Apartments photo','source_page':'https://www.thebefelergroup.com/portfolio/giovanna-apartments'} for u in('2f41a2_ab0fd05dc5ec42cfb5bc1ea3291295b8','2f41a2_7836b689f04149d096031c93e75dd2b2','2f41a2_0c34ccac7e724e359bc14de83345567c')]}
WHY={'aciano-hialeah':'site_has_no_photos: only map tiles on its pages','las-terrazas-hialeah':'site_has_no_photos: only stock family and pet photos','cherry-grove-village':'site_blocked: the property host shows a Cloudflare bot check, not opened for photos','cherry-grove-village':'site_blocked: the property host shows a Cloudflare bot check, not opened for photos','palma-downtown-doral':'site_has_no_photos: only stock lifestyle shots (people, leaves), none of the building','windsor-ludlam-trail-apartments':'site_has_no_photos: one building photo, the rest stock people and pets','springtree-apartments':'site_has_no_photos: one photo on the manager page','iberia-plaza-apartments':'site_has_no_photos: the manager gallery covers 12 communities and has one photo of this one','westwood-apartments':'site_has_no_photos: one photo on the manager page','sweetwater-house':'site_has_no_photos: one usable exterior'}
NEW_IDS={k for k in out if k not in set(json.load(open('private/before_wide_2026-12-16/out/photos.json')))}
B={b['canonical_name']:b for b in json.load(open('roster_enrich.json'))}
for b in json.load(open('out/buildings.json')):
    k=b['objectID']; v=out.setdefault(k,{'candidates':0,'gallery':[]}); v['cover']=v['gallery'][0]['src'] if v['gallery'] else None; v['checked_by_eye']='2026-12-16' if k in NEW_IDS else '2026-12-15'; v.pop('check_by_eye',None)
    if len(v['gallery'])<3:
        h=(B.get(b['canonical_name']) or {}).get('publish_hold') or ''
        v['fewer_than_3']=WHY.get(k) or ('site_blocked' if ('bot check' in h or 'refuses automated' in h) else 'site_has_no_photos' if b['website_url'] else 'no_site_found')
json.dump(out,open(P,'w'),indent=1,sort_keys=True); n=[len(v['gallery']) for v in out.values()]
print('3+',sum(x>=3 for x in n),'1-2',sum(0<x<3 for x in n),'none',sum(x==0 for x in n)); from collections import Counter; print(Counter(v.get('fewer_than_3','').split(':')[0] for v in out.values()))
