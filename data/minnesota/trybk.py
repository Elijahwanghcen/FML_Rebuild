"""python3 trybk.py <url> <backend> ['{json params}'] : run one backend once and print its rows."""
import sys,json
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, listing_adapters_extra as X
a=sys.argv; 
for i in range(1,len(a),3):
    u,b,p=a[i],a[i+1],json.loads(a[i+2])
    try:
        r,st=LA._run(dict(backend=b,url=u,params=p)); print(st,end=" "); print('##',b,u[:90],len(r))
        for x in r[:int(__import__("os").environ.get("N","3"))]: print('   ',(x.get('unit_or_floorplan_label') or '')[:34],'|',x.get('beds'),x.get('baths'),x.get('sqft'),'|',x.get('base_rent'),x.get('max_rent') or x.get('rent_max') or '',x.get('price_basis'),'|',(x.get('availability') or '')[:50],'|',(x.get('concessions_raw') or '')[:40],'| img' if (x.get('floorplan_image_url') or x.get('image_url')) else '')
    except Exception as e: print('##',b,u[:90],'ERR',type(e).__name__,str(e)[:150])
