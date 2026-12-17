"""reddit_threads on roster_enrich.json / roster_final.json from reddit_mentions.json by EXACT name or alias (after dropping 'the', 'apartments', city), never by partial words as select_roster does.
A mention that fits two buildings counts for none. Run after rebuild_roster.sh, before build_json."""
import json,re,sys
DROP={'the','apartments','apartment','apts','apt','gainesville','condominiums','condominium','condos','condo','at','uf','complex','student','living','fl'}
def k(s): return ' '.join(w for w in re.findall(r'[a-z0-9]+',s.lower().replace("'",'').replace('’','').replace('&',' and ')) if w not in DROP)
M=json.load(open('reddit_mentions.json'))
for m in M:
    if m['name']=='Midtown Apartments': m['threads']-=m['variants'].pop('Midtown',0); m['notes']=[]   # bare 'Midtown' is the district
def run(f,show=False):
    R=json.load(open(f)); ix={}
    for b in R:
        for n in [b['canonical_name']]+(b.get('aliases') or []):
            if k(n): ix.setdefault(k(n),set()).add(b['canonical_name'])
    T={}; C={}; none=[]
    for m in M:
        hit=ix.get(k(m['name'])) or set()
        for v in m.get('variants') or {}:
            if not hit: hit=ix.get(k(v)) or set()
        if len(hit)==1:
            n=next(iter(hit)); T.setdefault(n,set()).update(x['thread'] for x in m.get('notes') or [] if x.get('thread')); C[n]=max(C.get(n,0),m['threads'])
        else: none.append((m['threads'],m['name'],sorted(hit)))
    for b in R: b['reddit_threads']=max(len(T.get(b['canonical_name'],())),C.get(b['canonical_name'],0))
    json.dump(R,open(f,'w'),indent=1,ensure_ascii=False)
    if show:
        print('with threads',sum(b['reddit_threads']>0 for b in R),'of',len(R)); print('top',[(b['canonical_name'],b['reddit_threads']) for b in sorted(R,key=lambda b:-b['reddit_threads'])[:15]])
        print('not credited',len(none),sorted(none,reverse=True)[:60])
if __name__=='__main__':
    run('roster_final.json'); run('roster_enrich.json',True)
