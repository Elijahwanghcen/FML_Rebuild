"""claimed searches in double_check_results.json vs WebSearch calls really made in the agents' transcripts"""
import json,glob,re,sys
T='/private/tmp/claude-501/-Users-elijahwangchen/a1021f7e-2a73-4bbf-9bd0-f9d78d9f7640/tasks/'
nz=lambda s: re.sub(r'\W+',' ',str(s).lower()).strip()
ran,failed=set(),set()
for f in glob.glob(T+'a*.output'):
    use={}
    for l in open(f,errors='replace'):
        try: j=json.loads(l)
        except Exception: continue
        c=(j.get('message') or {}).get('content')
        for b in c if isinstance(c,list) else []:
            if b.get('type')=='tool_use' and b['name']=='WebSearch': use[b['id']]=b['input'].get('query')
            elif b.get('type')=='tool_result' and b.get('tool_use_id') in use:
                t=json.dumps(b.get('content')); q=nz(use[b['tool_use_id']])
                (failed if b.get('is_error') or ('Links:' not in t and re.search(r'budget|limit',t[:600],re.I)) else ran).add(q)
print('searches answered',len(ran),'| refused only',len(failed-ran))
for s in sys.argv[1:]:
    try: R=json.load(open(f'data/{s}/double_check_results.json'))
    except FileNotFoundError: continue
    bad=[]; tot=0
    for x in R:
        if x['verdict'] not in('not_found','manager_known_no_rent'): continue
        qs={nz(q) for q in x.get('searches') or []}; tot+=1; ok=len(qs&ran)
        if ok<3: bad.append((x['name'],x['verdict'],'answered',ok,'of',len(qs),'refused',len(qs&failed-ran)))
    print(s,'verdicts',tot,'| fewer than 3 answered searches:',len(bad)); [print('    ',b) for b in bad[:45]]
