"""Recount reddit_threads on whole names only (canonical name, aliases, accepted Reddit spellings) over the full text of cache/reddit_corpus.json.
select_roster credits partial names and the AI read finds about half. Short names that are also common words, halls, streets or a newspaper count
only with a housing word next to them. Threads about Penn State Harrisburg never count. usage: fix_reddit_threads.py [-v] roster files"""
import json,re,sys
sys.path.insert(0,"../../aggregator")
from enrich_site import slugify
C=json.load(open("cache/reddit_corpus.json")); X=json.load(open("reddit_aliases.json")) if __import__("os").path.exists("reddit_aliases.json") else {}
T=[t["title"]+" \n "+t["body"] for t in C]; T=[t for t in T if not re.search(r"harrisburg|middletown",t,re.I)]
SAY={"brexx-at-state-college":["The Retreat"],"yugo-echelon-state-college":["The Standard","Echelon"],"yugo-pinnacle-state-college":["The Met","The MET","the MET","Pinnacle"],"the-maxxen":["HERE State College","Maxxen"],"the-heights-at-state-college":["The Heights","the Heights","the heights"],
 "meridian-on-college-avenue":["The Meridian","the Meridian","Meridian"],"nittany-garden-apartments":["Nittany Gardens","nittany gardens"],"toftrees":["Toftrees","toftrees"],"turtle-creek-apartments":["Turtle Creek","turtle creek"],"rise-at-state-college":["The Rise","the Rise"],"the-yards-at-old-state":["The Yards","the Yards"],
 "alight-state-college":["Alight"],"aspen-state-college":["Aspen"],"tremont-student-living":["Tremont","tremont"],"the-pointe-state-college":["The Pointe","the Pointe","the pointe"]}
NO={"Penn State","Nittany","Continental","State College Collective","Penn State Apartments","Copper Beech Townhomes"}
WEAK={"Allen","Irvin","Penny","Homerella","The Collegian","Collegian","The Lion","The Edge","The G","The Graduate","The Lofts","Garden Apartments","Town Square","The View","The Valley","The Station","The Legacy","The Legend","The Porch","Park Place","The Towers","Campus View","South Allen","The Phoenix","Foster","Hampshire","Riviera","Parkview","University Court","University Terrace","Allegory","Aurum","Mount Nittany","Irvin Apartments","Barcroft"}
H=r"(?:apartments?|apts?|complex|lease|leasing|rent|sublet|live|living|lived|move|housing|townho)"
for f in [a for a in sys.argv[1:] if a!="-v"]:
    R=json.load(open(f)); ch=0; S=[]
    for b in R:
        o=slugify(b["canonical_name"]); N={n for n in [b["canonical_name"]]+b["aliases"]+[a["alias"] for a in X.get(o,[])]+SAY.get(o,[]) if len(n)>3 and n not in NO}
        sure=[n for n in N if n not in WEAK]; weak=[n for n in N if n in WEAK]; hit=0
        rs=re.compile(r"(?<![\w-])(?:"+"|".join((f"(?i:{re.escape(n)})" if " " in n else re.escape(n)) for n in sure)+r")(?![\w-])") if sure else None
        rw=re.compile("|".join(rf"(?<![\w-]){re.escape(n)}(?![\w-])[^.\n]{{0,40}}\b{H}|\b{H}[^.\n]{{0,40}}(?<![\w-]){re.escape(n)}(?![\w-])" for n in weak)) if weak else None
        hit=sum(bool((rs and rs.search(t)) or (rw and rw.search(t))) for t in T)
        ch+=hit!=(b.get("reddit_threads") or 0); b["reddit_threads"]=hit; S.append((hit,b["canonical_name"]))
    json.dump(R,open(f,"w"),indent=1,ensure_ascii=False); print(f,"corrected",ch,"named in any thread",sum(h>0 for h,_ in S))
    if "-v" in sys.argv: print(sorted(S,reverse=True)[:75])
