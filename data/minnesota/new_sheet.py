import json,runpy,sys
seen={g['src'] for v in json.load(open('cache/photos_round1.json')).values() for g in v['gallery']} | set(json.load(open('cache/photos_seen.json')) if __import__('os').path.exists('cache/photos_seen.json') else [])
P=json.load(open('out/photos.json')); Q={k:{'gallery':[g for g in v['gallery'] if g['src'] not in seen]} for k,v in P.items()}; Q={k:v for k,v in Q.items() if v['gallery']}
json.dump(Q,open('cache/photos_new.json','w')); s=open('photo_sheets.py').read().replace('out/photos.json','cache/photos_new.json').replace('"sheet_','"new_').replace('f"sheet_','f"new_').replace('"index.json"','"new_index.json"'); exec(compile(s,'photo_sheets.py','exec'),{'__file__':__import__('os').path.abspath('photo_sheets.py'),'__name__':'x'})
