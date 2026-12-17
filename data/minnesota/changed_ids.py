import json,sys
a={p['objectID']:p for p in json.load(open(sys.argv[1]))['properties']}; b=json.load(open('listing_config.json'))['properties']
print(','.join(p['objectID'] for p in b if p.get('locked') and (p['objectID'] not in a or any(a[p['objectID']].get(k)!=p.get(k) for k in('backend','url','params')))))
