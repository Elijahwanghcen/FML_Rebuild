import json,sys
r=json.load(open('roster_ranked.json')); a,b=int(sys.argv[1]),int(sys.argv[2])
for i,x in enumerate(sorted(r,key=lambda x:x['canonical_name'].lower())):
    if a<=i<b: print(x['canonical_name'][:38],'|',(x['address'] or '').split(', MI')[0].replace(', East Lansing',' EL').replace(' East Lansing',' EL').replace(', Lansing',' LAN')[:36],'|',x['building_type'][:4],x['dist_campus_m'],'u',x.get('units_est'),'r',x['rating_count'],''.join(f[0] for f in x['source_families']),'|',';'.join(q for q in x['aliases'] if q!=x['canonical_name'])[:60],'|',(x['website'] or '').split('//')[-1].replace('www.','').split('?')[0][:30])
