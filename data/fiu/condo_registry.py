"""Florida's official condominium registry (DBPR, public extract, free): project name + site address for Miami-Dade -> cache/condo_registry.json.
Managing entity is kept only when it reads as a company; contact people are never saved."""
import csv, io, json, re, sys, urllib.request
U = "https://www2.myfloridalicense.com/sto/file_download/extracts/Condo_MD.csv"
CO = re.compile(r"\b(LLC|INC|CORP|CO|COMPANY|MANAGEMENT|MGMT|MGT|REALTY|PROPERT(?:Y|IES)|SERVICES?|GROUP|ASSOCIATION|ASSN|ASSOC)\b", re.I)
t = urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("latin-1")
R = list(csv.reader(io.StringIO(t))); H = [h.strip() for h in R[0]]
if "--header" in sys.argv: print(len(R), H); sys.exit()
ix = {h.lower(): i for i, h in enumerate(H)}; g = lambda r, k: (r[ix[k]].strip() if k in ix and ix[k] < len(r) else "")
out = []
for r in R[1:]:
    m = g(r, "managing entity name")
    out.append({"project": g(r, "condo name"), "no": g(r, "project number"), "address": re.sub(r"\s+", " ", g(r, "street city state zip")), "units": g(r, "units"), "recorded": g(r, "recorded date"), "status": g(r, "primary status"), "manager": m if CO.search(m) else None})
json.dump(out, open("cache/condo_registry.json", "w"), indent=0); print(len(out))
