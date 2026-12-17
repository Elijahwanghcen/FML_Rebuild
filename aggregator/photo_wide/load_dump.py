"""Read exported image rows back from a Claude Code session transcript.
The browser tool cannot hand long text to a file, so the export (google_sheet_tab.js gPart2, or any page) prints blocks
  <MARKER> <part>\n i|n|flag|page|src|w|h ...\n<END> <part>
which get_page_text puts into the transcript. This collects every block into a rows JSON for merge_picks.py.
python3 aggregator/photo_wide/load_dump.py <session.jsonl> <MARKER> <END> <out.json> [drop i:n ...]"""
import json, glob, re, sys, os
tr, MK, END, out = sys.argv[1:5]
DROP = {tuple(map(int, x.split(':'))) for x in sys.argv[5:]}
rows = {}
def eat(s):
    for m in re.finditer(re.escape(MK) + r' (\d+)\n(.*?)\n' + re.escape(END) + r' \1', s, re.S):
        for l in m[2].split('\n'):
            p = [x.strip() for x in l.split('|')]
            if len(p) != 7 or not p[0].isdigit() or not p[4].startswith('http'): continue
            k = (int(p[0]), int(p[1]))
            if k in DROP: continue
            rows[k] = dict(i=k[0], n=k[1], listing_flag=p[2] == 'L', page=p[3], src=p[4], w=int(p[5] or 0), h=int(p[6] or 0))
def walk(o):
    if isinstance(o, str): eat(o)
    elif isinstance(o, dict): [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
for f in [tr] + glob.glob(os.path.splitext(tr)[0] + '/tool-results/*'):
    for l in open(f, errors='ignore'):
        if MK in l:
            try: walk(json.loads(l))
            except ValueError: eat(l)
R = sorted(rows.values(), key=lambda r: (r['i'], r['n']))
json.dump(R, open(out, 'w'), indent=0)
print('rows', len(R), 'buildings', len({r['i'] for r in R}))
