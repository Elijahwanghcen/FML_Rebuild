"""Last step of run_roster.sh: Reddit thread counts only where a thread names this building (decisions.THREADS)."""
import json
from pathlib import Path
from decisions import THREADS
f = Path(__file__).resolve().parent / "roster_enrich.json"; R = json.loads(f.read_text())
for b in R:
    if b["canonical_name"] in THREADS: b["reddit_threads"] = THREADS[b["canonical_name"]]
    elif "aPodment" in b["canonical_name"]: b["reddit_threads"] = None
f.write_text(json.dumps(R, indent=1))
