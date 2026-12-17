"""Why a building has fewer than 3 photos -> photo_reasons.json"""
import json,collections
P=json.load(open('out/photos.json')); Q=json.load(open('cache/photos_pool.json')); D=json.load(open('cache/photo_drop.json'))
B={b['objectID']:b for b in json.load(open('out/buildings.json'))}; V={x['objectID']:x for x in json.load(open('double_check_results.json'))}
hold=json.load(open('holds.json')); out={}
for k,v in P.items():
    n=len(v['gallery']); b=B[k]; m=b.get('management_company') or ''
    if n>=3: continue
    if not b.get('website_url'): r='no site or manager page found'
    elif V.get(k,{}).get('verdict')=='blocked': r='manager site not readable (bot check or robots.txt)'
    elif 'Hendricks' in m: r='photos on the manager page are under 300 px'
    elif k in('peppermill',): r='photos on the site are 225 px'
    elif k=='park-forest-villas': r='the page has only 150 px thumbnails'
    elif k in('beaver-gardens','the-porch','the-allenway','fraser-house','houseasaurus'): r='no usable photo on the site'
    elif 'Canyon' in m or k in('turtle-creek-apartments','cooper-s-pond-townhomes','allegory','penny') or 'aaron-i' in k: r='the manager uses one set of photos for several buildings; only own shots kept'
    elif len(D.get(k,[]))and n==0: r='only photos with a banner, a logo or people; removed by eye'
    elif len(Q.get(k,{}).get('gallery',[]))>n: r='the rest were repeats, other buildings or removed by eye'
    elif not Q.get(k,{}).get('candidates'): r='manager page has no photo of this building'
    else: r='the manager page has no more usable photos'
    out[k]=dict(photos=n,reason=r)
json.dump(out,open('photo_reasons.json','w'),indent=1)
c=collections.Counter((o['photos']==0,o['reason']) for o in out.values())
for a,b in sorted(c.items(),key=lambda x:-x[1]): print(a,b)
n=[len(v['gallery']) for v in P.values()]; print('total',sum(n),'3+',sum(x>=3 for x in n),'1-2',sum(0<x<3 for x in n),'0',n.count(0), 'dropped',sum(map(len,D.values())))
