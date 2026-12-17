"""campus_completeness.py compares names; here the reference is the student paper's post titles. Adds the address-level answer."""
import re,json,collections
from common_key import key
M=json.load(open('cache/manual_full.json')); D=json.load(open('plex_dropped.json')); R=json.load(open('roster_final.json')); have=set(); names=set()
for x in M:
    have|=set(x['members']); names|={x['name'].lower()}|{a.lower() for a in x['aliases']}
    for a in [x['address'].split(',')[0]]+x['aliases']: have.add(key(a))
dr={key(x['address'].split(',')[0]) for x in D if x['address']}; t=open('completeness.md').read(); L=[re.match(r'- (.*?) \[',l)[1] for l in t.splitlines() if re.match(r'- .*? \[',l)]
c=collections.Counter(); miss=[]
for n in L:
    k=key(re.sub(r' 1/2','',re.sub(r',.*| Apt.*| Unit.*| #.*|- .*','',n))) or ''; w='in roster by address' if k in have else 'in roster by name' if any(n.lower().replace('3rd','third').startswith(z) for z in names) else 'dropped under the plex rule' if k in dr else 'not in roster'
    c[w]+=1
    if w=='not in roster': miss.append(n)
t=re.sub(r'Roster rows: \d+',f'Roster rows: {len(R)}',t); t=t.split('\n## By address')[0].rstrip()+'\n\n## By address (name misses above, matched again by street address)\n\n'+''.join(f'- {a}: {b}\n' for a,b in c.most_common())+'\nNot in roster (mostly Urbana, which has no public unit layer; our only source for these is a student paper post, which prints no unit count, so they were not kept):\n\n'+''.join(f'- {n}\n' for n in miss); open('completeness.md','w').write(t); print(dict(c))
