import json,re,unpriced as X
P=[]; nm={X.slugify(b['canonical_name']):b['canonical_name'] for b in X.R}
def t(s,u,pats,fetch='http',**k): P.append({'name':nm[s],'backend':'text_rows','url':u,'params':dict({'fetch':fetch,'patterns':pats},**k)})
t('aspen-ridge-apartments',X.C['aspen-ridge-apartments']['url'],[{'pattern':r'(?P<name>Alpine|Belmont) (?P<beds>\d) Bedrooms? (?P<baths>[\d.]+) bath (?P<sqft>[\d,]+) sq ft From \$(?P<price>[\d,]+)/mo'}])
t('the-continuum',X.C['the-continuum']['url'],[{'pattern':r'(?P<beds>\d)BR/(?P<baths>\d)BA from \$(?P<price>[\d,]+) per bed','label':'{beds} Bed {baths} Bath'},{'pattern':r'(?P<name>Studios?) from \$(?P<price>[\d,]+)','beds':'0'}])
t('third-place-at-midtown',X.C['third-place-at-midtown']['url'],[{'pattern':r'(?P<name>(?P<beds>\d) Bedrooms?) From \$(?P<price>[\d,]+) / month'}])
for s in('highbranch-gainesville','alight-gainesville','canopy-apartments'):
    c=X.C[s]; P.append({'name':nm[s],'backend':'filtered_source','url':c['url'],'params':{'backend':c['backend'],'source_params':c.get('params') or {},'label_match':r'^(?!\d bed / )'}})
json.dump(P,open('cand_last.json','w'),indent=1); done={p['name'] for p in P}; D=[]; skip=[]
for s,c in X.C.items():
    if c.get('locked') or nm.get(s) in done or s not in nm: continue
    if re.search('swamprentals|gatorrentals',c['url']) or not X.by.get(s) or all(str(x.get('name','')).startswith('(') for x in X.by[s]): skip.append(s); continue
    D.append({'name':nm[s],'backend':c['backend'],'url':c['url'],'params':c.get('params') or {},'extractor_type':c.get('extractor_type')})
json.dump(D,open('pins_detected.json','w'),indent=1); print(len(D),'reviewed configs to lock; left unlocked',skip)
