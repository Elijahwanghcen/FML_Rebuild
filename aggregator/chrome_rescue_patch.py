"""Patch one building into today's refresh from rows captured in a real browser (Claude in Chrome), the LAST fallback
after --retry-failed and the cheap fixes (docs/GROKBOT_HANDBOOK.md §2.3).

The building's config is NOT changed: the rows are saved as data/<campus>/rescues/<objectID>.json (legacy row shape,
with how/when they were captured), the config is pointed at it for this one --only --patch run, then put back. Next
week's refresh tries the live adapter again.

Rows are either already in the extractor's legacy shape, or raw page rows run through FML_Data dom_extract.js's own
normalize(backend, data) (pass --raw-backend), so a capture gives the same rows a working scrape would.

  python3 chrome_rescue_patch.py ut_austin ion-austin rows.json --raw-backend ion_wp --how "..."
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOM_JS = ROOT / "reference" / "legacy_ut_scraper" / "extractors" / "dom_extract.js"
NORMALIZE = """
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = { console, process, require: (m) => m === 'playwright' ? {} : require(m) };
vm.createContext(ctx);
vm.runInContext(src.slice(0, src.lastIndexOf('(async () => {')) + '\\nthis.normalize = normalize;', ctx);
process.stdout.write(JSON.stringify(ctx.normalize(process.argv[2], JSON.parse(fs.readFileSync(process.argv[3], 'utf8')))));
"""


def normalize(backend, raw_file):
    out = subprocess.run(["node", "-e", NORMALIZE, str(DOM_JS), backend, str(raw_file)], capture_output=True, text=True,
                         check=True)
    return json.loads(out.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("objectID")
    ap.add_argument("rows", help="JSON: legacy rows, or {'rows': [raw page rows]} with --raw-backend")
    ap.add_argument("--raw-backend", help="run dom_extract.js normalize(<backend>, data) on the raw rows first")
    ap.add_argument("--how", default="Claude in Chrome capture (scraper blocked)")
    a = ap.parse_args()
    d = ROOT / "data" / a.campus
    rows = normalize(a.raw_backend, a.rows) if a.raw_backend else json.loads(Path(a.rows).read_text())
    if isinstance(rows, dict):
        rows = rows.get("rows", [])
    if not rows:
        sys.exit("no rows")
    cfg_f = d / "listing_config.json"
    cfg = json.loads(cfg_f.read_text())
    p = next(x for x in cfg["properties"] if x["objectID"] == a.objectID)
    resc = d / "rescues" / f"{a.objectID}.json"
    resc.parent.mkdir(exist_ok=True)
    resc.write_text(json.dumps({"source_url": p["url"], "backend": p["backend"], "captured_at": time.strftime("%Y-%m-%d"),
                                "how": a.how + "; config left on the live adapter (one-day patch)", "rows": rows},
                               indent=1, ensure_ascii=False))
    original = cfg_f.read_text()
    try:
        p.update(backend="headed_rescue", extractor_type="http",
                 params={"file": str(resc.relative_to(ROOT))})
        cfg_f.write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
        r = subprocess.run([sys.executable, "-u", "refresh_listings.py", a.campus, "--only", a.objectID, "--patch",
                            "--workers", "1"], cwd=Path(__file__).parent, capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines() if a.objectID in l or p["property_name"][:20] in l or
                        l.startswith("legacy")))
    finally:
        cfg_f.write_text(original)   # the config goes back to the live adapter whatever happened
    print(f"{len(rows)} rows from {resc.relative_to(ROOT)}; config unchanged")


if __name__ == "__main__":
    main()
