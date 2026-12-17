"""Page text exactly as text_rows sees it (raw files): flat.py <file> <regex> [before] [after] [max]"""
import sys, re; sys.path.insert(0, "../../aggregator"); from webtext import to_text
f, rx, b, a, n = sys.argv[1], sys.argv[2], *(int(x) for x in (sys.argv[3:] + ["60", "400", "1"][len(sys.argv)-3:])[:3])
t = " ".join(to_text(open(f, errors="ignore").read(), "x", keep_links=False, limit=400000).split()); print(f, len(t))
for m in list(re.finditer(rx, t))[:n]: print("  >>", t[max(0, m.start() - b):m.end() + a])
