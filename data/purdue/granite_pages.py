"""Granite Student Living publishes one WordPress page per unit/layout. Read every Purdue page (curl, 3 at a time, cached) ->
cache/granite_units.json: url, title, address, city, rent, beds, baths, sqft, available, text."""
import html, json, re, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent / "cache"; C = D / "granite"; C.mkdir(exist_ok=True)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
def get(u):
    f = C / (hashlib.sha1(u.encode()).hexdigest()[:16] + ".html")
    if not f.exists() or f.stat().st_size < 5000:
        subprocess.run(["curl", "-sL", "-m", "60", "-A", UA, u, "-o", str(f)])
    return f.read_text(errors="ignore") if f.exists() else ""
urls = []
for n in range(1, 9):
    s = get(f"https://granitestudentliving.com/listings-sitemap{'' if n == 1 else n}.xml") or ""
    L = re.findall(r"<loc>\s*([^<\s]+/listings/[^<\s]+)\s*</loc>", s)
    if not L: break
    urls += L
if not urls:
    h = "".join(p.read_text(errors="ignore") for p in (D / "see/granite").glob("*.html"))
    urls = re.findall(r'https://granitestudentliving\.com/listings/[a-z0-9\-]+/', h)
urls = sorted(set(urls)); print("urls", len(urls))
def one(u):
    t = re.sub(r"<(script|style).*?</\1>", " ", get(u), flags=re.S)
    L = [html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", t).split("\n") if x.strip()]
    i = next((j for j, x in enumerate(L) if x == "Property Address"), None)
    ti = next((x for j, x in enumerate(L) if i and j + 1 < len(L) and re.search(r", [A-Z][a-z A-Z]+, (IN|VA) \d{5}", L[j + 1])), "")
    return {"url": u, "title": ti, "address": L[i + 1] if i else None, "city": L[i + 2] if i else None, "lines": L[:75]}
with ThreadPoolExecutor(3) as ex: R = list(ex.map(one, urls))
(D / "granite_units.json").write_text(json.dumps(R, indent=1)); print(len(R), sum(1 for r in R if r["address"]))
