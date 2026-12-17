"""cache/websearches.json = every WebSearch of this session and whether it was really answered (from the transcript)."""
import json
T='/Users/elijahwangchen/.claude/projects/-Users-elijahwangchen/a1021f7e-2a73-4bbf-9bd0-f9d78d9f7640/subagents/agent-ae0980e6af47fda1e.jsonl'
Q={};R={}
for l in open(T):
    try: c=(json.loads(l).get('message') or {}).get('content')
    except Exception: continue
    for b in c if isinstance(c,list) else []:
        if b.get('type')=='tool_use' and b['name']=='WebSearch': Q[b['id']]=b['input'].get('query')
        if b.get('type')=='tool_result' and b.get('tool_use_id') in Q: R[b['tool_use_id']]='search was not performed' not in json.dumps(b.get('content')) and not b.get('is_error')
json.dump([{'q':Q[i],'ran':r} for i,r in R.items()],open('cache/websearches.json','w'),indent=1,ensure_ascii=False); print(len(R),'asked',sum(R.values()),'answered',len({Q[i] for i,r in R.items() if r}),'different')
