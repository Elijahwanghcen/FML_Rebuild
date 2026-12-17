"""Minneapolis writes the quadrant last (1015 8th St SE); Google often writes it first (1015 SE 8th St) and norm_addr keeps
the prefix, so licences, Google and the directory do not merge. Rewrites the address line in the cand_* files (idempotent)."""
import json, re
from pathlib import Path
D = Path(__file__).resolve().parent
TYPE = r"(?:St|Street|Ave|Avenue|Blvd|Boulevard|Dr|Drive|Rd|Road|Ln|Lane|Ct|Court|Pl|Place|Pkwy|Parkway|Ter|Terrace|Way)"
RX = re.compile(rf"^(\d[\w/&-]*)\s+(SE|NE|S|N|E|W|South|North|East|West)\.?\s+(.+?\b{TYPE})\b\.?(?!\s+(?:SE|NE|S|N|E|W)\b)(.*)$", re.I)
AB = {"south": "S", "north": "N", "east": "E", "west": "W"}
def fix(a):
    if not a: return a
    a = re.sub(r"\s*\n\s*", ", ", a); a = re.sub(r"(Ave|St) SE\.?\s*M", r"\1 SE, M", a)
    a = re.sub(r"\bSoutheast\b", "SE", a); a = re.sub(r"^[A-Z][^,\d]+,\s*(?=\d)", "", a)
    if re.search(r"St\.? Paul|Saint Paul|Lauderdale|Roseville|Falcon", a, re.I): return a
    m = RX.match(a)
    return f"{m[1]} {m[3]} {AB.get(m[2].lower(), m[2].upper())}{m[4]}" if m else a
if __name__ == "__main__":
    for f in ("cand_places.json", "cand_overture.json", "cand_rcp.json", "cand_pm_raw.json", "cand_reddit.json"):
        p = D / f
        if not p.exists(): continue
        r = json.loads(p.read_text()); n = 0
        for x in r:
            y = fix(x.get("address"))
            if y != x.get("address"): x["address"] = y; n += 1
        p.write_text(json.dumps(r, indent=1)); print(f, "rewritten", n)
