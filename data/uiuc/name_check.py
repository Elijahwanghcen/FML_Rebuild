"""Where do we already know a name? python3 name_check.py 'regex' ... -> roster, drops, rejects, city apartment layer, merged leads."""
import json,re,sys
R=json.load(open('roster_final.json')); D=json.load(open('plex_dropped.json')); J=json.load(open('rejected_rows.json')); M=json.load(open('cache/master.json'))
A=lambda x:' '.join(str(x.get(k) or '') for k in('name','original_name','canonical_name','address'))+' '+' '.join(x.get('aliases') or [])
for rx in sys.argv[1:]:
    c=re.compile(rx,re.I); o=[('ROSTER',b['canonical_name'],b['address'],(b.get('aliases') or [])[:4]) for b in R if c.search(A(b))]
    for t,L in(('DROP',D),('REJ',J)): o+=[(t,x.get('name') or x.get('original_name'),x.get('address'),(x.get('reason') or '')[:80]) for x in L if c.search(A(x))]
    if not any(x[0]=='ROSTER' for x in o):
        o+=[('CITY',k,v['units'],v['names'][:2],v['mgr']) for k,v in M['gis'].items() if c.search(k+' '+' '.join(v['names']))][:4]
        o+=[('LEAD',e['key'],e.get('city'),[(s['src'],(s.get('name') or '')[:40]) for s in e['src']][:2]) for e in M['entries'] if c.search(e['key']+' '+' '.join(s.get('name') or '' for s in e['src']))][:3]
    print('##',rx); [print('  ',str(x)[:200]) for x in o[:6]]
