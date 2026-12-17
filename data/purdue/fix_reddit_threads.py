"""reddit_threads credited by select_roster counts a thread when the mention is any subset of a building's name ("village" ->
8 buildings). Here a mention counts only for the one building it clearly names: same name / alias / small typo (reddit_aliases.match),
or a short form that fits one building alone. python3 fix_reddit_threads.py <roster file>... (offline; run_purdue_roster.sh calls it)"""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
from common import campus, norm_name
from reddit_aliases import match
cw = set(campus("purdue").get("city_words", [])); M = json.load(open(D / "reddit_mentions.json"))
DROP = {x for v in json.load(open(D / "reddit_aliases_skip.json")).values() for x in v}
# fits by words, but the threads mean something else (read 2026-12-15); "RiverWalk" in the threads is the Lafayette complex
NOT = {"Pearl apartments", "Waldron", "The Avenue", "Verve at Chauncey", "Weida", "Granite", "Granite Run", "Muinzer apartments", "Basham"}   # the last ones are managers
SAY = {"RiverWalk": "River Walk Apartments", "Hub": "Hub State Street"}   # Hub: Hub Chauncey opens in fall 2027
for f in [a for a in sys.argv[1:] if not a.startswith("-")]:
    R = json.load(open(f)); names = [(i, n) for i, b in enumerate(R) for n in [b["canonical_name"]] + (b.get("aliases") or [])]
    T = {i: 0 for i in range(len(R))}; amb = []
    for m in M:
        if m["name"] in NOT: continue
        m = dict(m, threads=m["threads"] - sum(v for k, v in m["variants"].items() if k in DROP))
        if m["threads"] < 1: continue
        who, how = match(m["name"], names, cw)
        if m["name"] in SAY: who, how = {i for i, b in enumerate(R) if b["canonical_name"] == SAY[m["name"]]}, "same"
        if how not in ("same", "word", "typo"):
            kt = set(norm_name(m["name"], cw).split()); who = {i for i, n in names if kt and kt <= set(norm_name(n, cw).split())}; how = "short"
        if len(who) == 1:
            i = next(iter(who)); T[i] = max(T[i], m["threads"])
            if "-v" in sys.argv and how == "short": print("short", m["name"], m["threads"], "->", R[i]["canonical_name"])
        elif who: amb.append((m["name"], m["threads"], [R[i]["canonical_name"] for i in who][:6]))
    ch = [(b["canonical_name"], b.get("reddit_threads") or 0, T[i]) for i, b in enumerate(R) if (b.get("reddit_threads") or 0) != T[i]]
    for i, b in enumerate(R): b["reddit_threads"] = T[i]
    json.dump(R, open(f, "w"), indent=1); print(f, "reddit_threads corrected on", len(ch))
    if "-v" in sys.argv: print("ambiguous, credited to nobody:", amb); print(ch)
