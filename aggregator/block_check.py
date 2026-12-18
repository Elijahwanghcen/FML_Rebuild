"""Re-test blocked hosts with the UT failure ladder (GROKBOT_HANDBOOK §2.3, PLAYBOOK Part 2 §4 browser notes), 2026-12-17.

Most hosts in data/_orchestration/blocked_sites.json were marked blocked after ONE plain script request by a research
agent. The production pipeline never calls a site blocked that early: it tries, in order,
  1. plain HTTP with the full Chrome user-agent (common.UA)   - many "403"s were a stale or short UA
  2. curl                                                   - some hosts refuse Python's TLS but serve curl
  3. the shared scrape Chrome (render.js via shared_browser.js, profile ~/.fml_scrape_profile)
     - a normal browser that passes NON-interactive "just a moment" interstitials, as any visitor's browser does.
An interactive check (CAPTCHA, "verify you are human" checkbox) is never solved: the host is reported
`needs_person` (cookie handoff: Elijah clears it once in his own Chrome) or `ask_site` (the site allowlists us).
Hosts blocked only by robots.txt or terms are not fetched here: those need the owner's written OK, recorded in
off_limits_sites.json, before anything is read.

One request per step per host. Output data/_orchestration/block_check.json; blocked_sites.py shows the result.

  python3 block_check.py [--only host,host] [--workers 4]   # technical blocks (403 / bot check)
  python3 block_check.py --probe        # hosts switched off in data/site_permissions.json (robots/terms bans): one
                                        # feasibility request per step, nothing stored; writes scrape_possible + route
                                        # into site_permissions.json so turning a host on is one flag
  python3 block_check.py --pms          # for every host still blocked: run the buildings' own listing pins, or the
                                        # adapters detect() picks from the saved pages (the UT PMS readers: RentCafe,
                                        # Entrata, AppFolio, SightMap, RealPage ...), and record rows / priced rows
"""
import argparse, json, re, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import UA, http_get       # importing common also routes render.js through the shared scrape Chrome
from webtext import to_text

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
O = DATA / "_orchestration"
BLOCK = re.compile(r"just a moment|cf-challenge|attention required|access denied|captcha|are you a human|verify you are human|"
                   r"request blocked|pardon our interruption|px-captcha|datadome|incapsula", re.I)
POLICY_ONLY = re.compile(r"robots|terms|off_limits$", re.I)


def ok_page(h):
    return bool(h) and not BLOCK.search(h[:6000]) and len(to_text(h, "")) > 400


def url_for(row):
    for b in row["buildings"]:
        if "/" not in b:
            continue
        c, oid = b.split("/", 1)
        f = DATA / c / "out/buildings.json"
        if f.exists():
            for x in json.loads(f.read_text()):
                if x["objectID"] == oid and x.get("website_url") and row["host"].split()[0] in x["website_url"]:
                    return x["website_url"].split("?")[0]
    h = row["host"].split()[0]
    return f"https://{h}/" if "." in h else None


def check(row):
    url = url_for(row)
    res = {"host": row["host"], "url": url, "steps": {}}
    if not url:
        res["result"] = "no_url"
        return res
    try:
        h = http_get(url, None, timeout=25)
        res["steps"]["http_ua"] = "ok" if ok_page(h) else "challenge_or_empty"
    except Exception as e:
        res["steps"]["http_ua"] = str(e)[:60]
        h = None
    if ok_page(h):
        res["result"] = "works_plain_http"
        return res
    r = subprocess.run(["curl", "-sL", "--compressed", "-A", UA, "--max-time", "25", "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = r.stdout.decode("utf-8", "ignore").rpartition("\n")
    res["steps"]["curl"] = f"{code} {'ok' if ok_page(body) and code == '200' else 'blocked'}"
    if code == "200" and ok_page(body):
        res["result"] = "works_curl"
        return res
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "p.html"
        npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        try:
            subprocess.run(["node", str(HERE / "render.js"), url, str(out)], capture_output=True, timeout=150,
                           env={**__import__("os").environ, "NODE_PATH": npm})
        except subprocess.TimeoutExpired:
            pass
        page = out.read_text(errors="ignore") if out.exists() else ""
    if ok_page(page):
        res["result"] = "works_scrape_chrome"
    elif BLOCK.search(page[:6000] or ""):
        m = BLOCK.search(page[:6000])
        res["result"] = "needs_person"          # interactive check: Elijah clears it once in his Chrome, or the site allowlists us
        res["steps"]["chrome"] = f"challenge: {m.group(0)}"
    else:
        res["result"] = "dead_or_empty"
        res["steps"]["chrome"] = f"{len(page)} bytes"
    return res


def pms_try(row):
    """The UT readers: a building's pinned adapter (locked_scrape), else detect() on its saved pages, top 2 tries."""
    import os
    os.environ.setdefault("FML_SOLVE_WAIT_S", "25")
    import listing_adapters as LA
    import locked_scrape as LS
    out = []
    for b in row["buildings"][:3]:
        if "/" not in b:
            continue
        c, oid = b.split("/", 1)
        d = DATA / c
        cfgf = d / "listing_config.json"
        pin = next((p for p in json.loads(cfgf.read_text())["properties"] if p["objectID"] == oid), None) if cfgf.exists() else None
        tries = []
        if pin:
            rows, status, ok = LS.scrape_property(pin)
            tries.append({"how": f"pin {pin['backend']}", "status": status, "rows": len([r for r in rows if r.get("unit_label") or r.get("beds") is not None]),
                          "priced": sum(1 for r in rows if r.get("price_min"))})
        else:
            rd = d / "raw" / oid
            if (rd / "meta.json").exists():
                from common import campus
                meta = json.loads((rd / "meta.json").read_text())
                html = {k: (rd / f"{k}.html").read_text(errors="ignore") for k in meta.get("pages", {}) if (rd / f"{k}.html").exists()}
                bb = next((x for x in json.loads((d / "out/buildings.json").read_text()) if x["objectID"] == oid), {})
                for cand in LA.detect({**bb, "website": bb.get("website_url")}, meta, html, campus(c))[:2]:
                    rows, status = LA._run(cand)
                    tries.append({"how": f"detect {cand['backend']}", "status": status, "rows": len(rows or []),
                                  "priced": sum(1 for r in rows or [] if r.get("price_min") or r.get("base_rent"))})
        out.append({"building": b, "tries": tries})
    best = max((t for x in out for t in x["tries"]), key=lambda t: (t["priced"], t["rows"]), default=None)
    return {"pms": out, "pms_result": ("pms_feed_works" if best and best["priced"] else
                                       "pms_layouts_only" if best and best["rows"] else "pms_no_rows" if best else "no_pin_or_pages")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--pms", action="store_true")
    a = ap.parse_args()
    import os
    from common import site_enabled
    perm_p = DATA / "site_permissions.json"
    if a.probe:
        doc = json.loads(perm_p.read_text())
        hosts = [h for h, e in doc["hosts"].items() if not e.get("enabled") and (not a.only or h in a.only.split(","))]
        os.environ["FML_PERMISSION_PROBE"] = "1"
        def probe(h):
            e = doc["hosts"][h]
            r = check({"host": h, "buildings": e.get("buildings") or []})
            return h, r
        with ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(probe, hosts))
        for h, r in res:
            e = doc["hosts"][h]
            e["scrape_possible"] = {"works_plain_http": "yes", "works_curl": "yes", "works_scrape_chrome": "yes"}.get(r["result"], "no" if r["result"] == "needs_person" else r["result"])
            e["route"] = {"works_plain_http": "plain HTTP", "works_curl": "curl", "works_scrape_chrome": "shared scrape Chrome (render.js)",
                          "needs_person": "interactive check: Elijah clears it once in his Chrome, or the site allowlists our UA"}.get(r["result"], r["result"])
            e["probe_url"] = r.get("url")
            e["checked"] = time.strftime("%Y-%m-%d")
        perm_p.write_text(json.dumps(doc, indent=1))
        from collections import Counter
        print("probe:", Counter(doc["hosts"][h]["scrape_possible"] for h, _ in res))
        return
    if a.pms:
        prev = {x["host"]: x for x in json.loads((O / "block_check.json").read_text())}
        rows = {r["host"]: r for r in json.loads((O / "blocked_sites.json").read_text())}
        todo = [h for h, x in prev.items() if x.get("result") in ("needs_person", "dead_or_empty") and h in rows
                and (not a.only or h in a.only.split(",")) and site_enabled("https://" + h.split()[0])[0]]
        with ThreadPoolExecutor(2) as ex:      # browser readers share one scrape Chrome
            res = list(ex.map(lambda h: (h, pms_try(rows[h])), todo))
        for h, r in res:
            prev[h].update(r)
        (O / "block_check.json").write_text(json.dumps(sorted(prev.values(), key=lambda x: x["host"]), indent=1))
        from collections import Counter
        print("pms:", Counter(r["pms_result"] for _, r in res))
        return
    rows = json.loads((O / "blocked_sites.json").read_text())
    only = set(a.only.split(",")) if a.only else None
    def policy_only(r):   # robots.txt or terms ban with no technical refusal: needs the owner's OK, not a test
        notes = " ".join(r["notes"]).lower()
        tech = re.search(r"403|bot check|challenge|cloudflare|captcha|429|refus|blocked", notes + " " + " ".join(r["what"]).lower())
        return all(POLICY_ONLY.search(w) for w in r["what"]) and not (tech and not re.search(r"robots|terms", notes))
    todo = [r for r in rows if (only is None or r["host"] in only) and not policy_only(r) and "registry" not in r["host"]
            and site_enabled("https://" + r["host"].split()[0])[0]]
    skipped = [r["host"] for r in rows if r not in todo and (only is None or r["host"] in only)]
    with ThreadPoolExecutor(a.workers) as ex:
        out = list(ex.map(check, todo))
    prev = {x["host"]: x for x in json.loads((O / "block_check.json").read_text())} if (O / "block_check.json").exists() else {}
    prev.update({x["host"]: {**x, "checked": time.strftime("%Y-%m-%d")} for x in out})
    for h in skipped:
        prev.setdefault(h, {"host": h, "result": "policy_only_not_fetched"})
    (O / "block_check.json").write_text(json.dumps(sorted(prev.values(), key=lambda x: x["host"]), indent=1))
    from collections import Counter
    print(Counter(x["result"] for x in out), "| not fetched (robots/terms only):", len(skipped))


if __name__ == "__main__":
    main()
