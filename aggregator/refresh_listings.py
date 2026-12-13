"""Weekly listings refresh - deterministic, config-driven, no LLM, no crawling, no detection.

Modeled on FML_scraper/austin_leases_units/scraper/run.py (the most reliable part of the UT system):
  * reads only data/<campus>/listing_config.json (frozen by enrich_listings.py during the build phase)
  * a source shared by several buildings (source_id) is fetched once per run
  * polite delay between requests to the same host
  * a failed building keeps an explicit "(extraction failed)" stub with the status - never silently missing
  * writes fresh dated files: out/units_YYYY-MM-DD.json and out/refresh_YYYY-MM-DD.md (failures, blocked sites,
    buildings whose row count or prices moved a lot since the previous run - flagged for a human, not "fixed")
  * --only <objectID|source_id> re-scrapes one; --patch merges it into the latest dated units file

Do not write new extractors or debug sites from a refresh run (FML_scraper CLAUDE_WEEKLY.md). A building that keeps
failing goes back to the build phase (enrich_listings.py) or gets a hand-saved data/<campus>/rescues/<objectID>.json.

  python3 refresh_listings.py <campus> [--only X] [--patch]
"""
import argparse, glob, json, os, re, socket, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urlparse
ROOT = Path(__file__).resolve().parent.parent
from common import campus
import listing_adapters as LA
from enrich_listings import basis
from listing_post import saved_html_banned
from legacy_emit import property_record, scraped_stamps, unit_object_ids, write_legacy

POLITE_DELAY_S = 4
WORKERS = 4           # hosts scraped at once; one request at a time per host, POLITE_DELAY_S between them


def stay_awake():
    """macOS: hold an idle-sleep assertion for this process's lifetime. A closed lid on battery still sleeps the Mac
    (2026-12-06: a 25-minute UT run took 85 because the lid closed), so say so up front."""
    if sys.platform != "darwin":
        return
    try:
        subprocess.Popen(["caffeinate", "-ims", "-w", str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if "Battery Power" in subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout:
            print("NOTE on battery: keep the lid open (or plug in) until the run ends; a closed lid sleeps the Mac "
                  "and stalls the scrape.", flush=True)
    except OSError:
        pass


def fetch_one(p, cand):
    """Raw rows and status for one config, exactly as the sequential loop did."""
    if saved_html_banned(p):
        return [], "error: saved_html_banned"
    if p.get("locked"):
        from locked_scrape import scrape_property
        raw, status, _ok = scrape_property(p)
        return raw, status
    return LA._run(cand)


def server_of(host):
    """The server a host lives on. Several property sites share one shared-hosting box (2026-12-11: Ion Austin, Lark
    Austin, Noble 2500 and Redpoint San Marcos are all 35.209.150.94 on SiteGround, which blocked this Mac after four
    parallel requests), so the per-host queue is per IP address, not per name."""
    try:
        return socket.gethostbyname(host)
    except OSError:
        return host


def prefetch(conf, workers):
    """Scrape every distinct source once, hosts in parallel, each host's sources in config order with the polite delay
    between them (FML_Data run.py only waits between consecutive same-host requests, so this is never less polite).
    Returns {key: (raw, status, finished_at)}."""
    jobs, seen = {}, set()
    for p in conf:
        key = (p["source_id"], json.dumps(p.get("params") or {}, sort_keys=True), bool(p.get("locked")))
        if key in seen:
            continue
        seen.add(key)
        host = urlparse(p["url"] or "").hostname or ""
        server = server_of(host) if host else f"_nohost_{p['source_id']}"
        jobs.setdefault(server, []).append((key, p, {"backend": p["backend"], "url": p["url"], "params": p.get("params") or {}}))
    out, lock = {}, threading.Lock()

    def run_host(items):
        for i, (key, p, cand) in enumerate(items):
            if i:
                time.sleep(POLITE_DELAY_S)
            t = time.time()
            try:
                raw, status = fetch_one(p, cand)
            except Exception as e:  # noqa: BLE001  (the sequential loop never raised either: adapters catch)
                raw, status = [], f"error: {str(e)[:120]}"
            with lock:
                out[key] = (raw, status, time.time(), time.time() - t)
                print(f"    fetched {p['property_name'][:36]:36} {time.time() - t:5.1f}s  [{len(out)}/{len(seen)}]", flush=True)

    # longest host queues first so the tail of the run is not one long host on its own
    order = sorted(jobs.values(), key=len, reverse=True)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        list(ex.map(run_host, order))
    return out
SWING = 0.15          # flag a building whose median rent moved more than 15%


def median(xs):
    xs = sorted(x for x in xs if x)
    return xs[len(xs) // 2] if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--only", help="objectID or source_id; several comma-separated")
    ap.add_argument("--patch", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 2 when any building was skipped as saved-HTML")
    ap.add_argument("--workers", type=int, default=WORKERS, help="hosts scraped at once (1 = the old sequential run)")
    ap.add_argument("--retry-failed", action="store_true",
                    help="re-run only the buildings that failed in the latest units file, merged into it (implies --patch)")
    a = ap.parse_args()
    cfg = campus(a.campus)
    conf = all_conf = json.load(open(cfg["dir"] / "listing_config.json"))["properties"]
    if a.only:
        want = set(a.only.split(","))   # one id, or several comma-separated
        conf = [p for p in conf if want & {p["objectID"], p["source_id"]}]
    today = time.strftime("%Y-%m-%d")
    out_dir = cfg["dir"] / "out"
    prev_files = sorted(glob.glob(str(out_dir / "units_20*.json")))
    prev = json.load(open(prev_files[-1])) if prev_files else []
    if a.retry_failed:
        a.patch = True
        failed = {u["property_objectID"] for u in prev if u.get("name") == "(extraction failed)"}
        conf = [p for p in conf if p["objectID"] in failed]
        print(f"retrying {len(conf)} failed buildings from {Path(prev_files[-1]).name}", flush=True)
    prev_by = defaultdict(list)
    for u in prev:
        prev_by[u["property_objectID"]].append(u)

    units, log = [], []
    run_log = []   # FML_Data run_log.txt lines; discrepancy_updater --run-log reads "scraping X [", "FAILED: X:", "wrote N rows for X"
    legacy_records, legacy_flat, legacy_ids = [], [], []
    banned = []
    scraped_at, scraped_ts, _day = scraped_stamps()
    stay_awake()
    t_run = time.time()
    raw_cache = prefetch(conf, a.workers)
    print(f"fetched {len(raw_cache)} sources in {(time.time() - t_run) / 60:.1f} min ({a.workers} hosts at once)", flush=True)
    for p in conf:
        params = p.get("params") or {}
        cand = {"backend": p["backend"], "url": p["url"], "params": params}
        key = (p["source_id"], json.dumps(params, sort_keys=True), bool(p.get("locked")))
        raw, status, done_at, took = raw_cache[key]
        if status == "error: saved_html_banned" and p.get("property_name") not in banned:
            print(f"ERROR saved-html adapter banned for production: {p.get('property_name')} backend={p.get('backend')}", flush=True)
            banned.append(p.get("property_name"))
        if p.get("locked"):
            rec, csv_rows = property_record(p, raw, scraped_at, scraped_ts)
            legacy_records.append(rec)
            legacy_flat.extend(csv_rows)
            made = unit_object_ids(rec["objectID"], rec["units"])
            for item in made:
                item["source_type"] = rec["source_type"]
                item["property_name"] = rec["property_name"]
            legacy_ids.extend(made)
            rows = [LA.convert(r, cand, basis, p.get("building_type") or "apartment") for r in raw if (r.get("unit_or_floorplan_label") or "").strip()]
        else:
            raw = [r for r in raw if (r.get("unit_or_floorplan_label") or "").strip() and not str(r.get("unit_or_floorplan_label")).startswith("(")]
            rows = [LA.convert(r, cand, basis, p.get("building_type")) for r in raw]
        if rows and any(not r.get("layout_image_url") for r in rows):
            # plan images from the build phase's saved pages (no new crawling, no plan-page follow-ups here)
            rd = cfg["dir"] / "raw" / p["objectID"]
            htmls = {f.stem: f.read_text(errors="replace") for f in rd.glob("*.html")} if rd.exists() else {}
            mp = rd / "meta.json"
            try:
                LA.attach_images({"website": p["url"]}, p["objectID"], rows, htmls,
                                 json.loads(mp.read_text()) if mp.exists() else {}, cfg, fetch=False)
            except Exception:
                pass
        if not rows:
            rows = [{"name": "(extraction failed)", "availability": f"extractor status: {status}", "price_min": None,
                     "price_status": "not_publicly_listed", "adapter": p["backend"], "source_url": p["url"]}]
        for i, r in enumerate(rows):
            units.append({"objectID": f"{p['objectID']}__{i}", "property_objectID": p["objectID"], **r, "scraped_at": today})
        ok = rows[0]["name"] != "(extraction failed)"
        pm_new = median([r.get("price_min") for r in rows])
        pm_old = median([u.get("price_min") for u in prev_by.get(p["objectID"], [])])
        swing = pm_new and pm_old and abs(pm_new - pm_old) / pm_old > SWING
        log.append({"objectID": p["objectID"], "backend": p["backend"], "status": status, "ok": ok, "fetch_s": round(took, 1), "rows": len(rows) if ok else 0,
                    "rows_before": len(prev_by.get(p["objectID"], [])), "median_now": pm_new, "median_before": pm_old,
                    "swing": bool(swing)})
        print(f"  {p['property_name'][:36]:36} {p['backend']:20} {status[:28]:28} rows={len(rows) if ok else 0}", flush=True)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(done_at))
        run_log.append(f"[{stamp}] scraping {p['property_name']} [{p['backend']}] {p['url']}")
        run_log.append(f"[{stamp}]   wrote {len(rows)} rows for {p['property_name']}" if ok else
                       f"[{stamp}]   FAILED: {p['property_name']}: {status if status != 'ok' else 'no rows extracted'}")

    if legacy_records and a.patch:
        # merge into the day's legacy file instead of overwriting it with the re-run subset
        prev_legacy = sorted(out_dir.glob("advertised_prices_20*-[0-9][0-9].json"))
        if prev_legacy:
            day = prev_legacy[-1].stem.replace("advertised_prices_", "")
            redo = {r["property_name"] for r in legacy_records}
            keep = [r for r in json.loads(prev_legacy[-1].read_text()) if r["property_name"] not in redo]
            legacy_records = keep + legacy_records
            legacy_flat, legacy_ids = [], []
            for rec in legacy_records:
                for u in rec["units"]:
                    legacy_flat.append({**{k: rec.get(k) for k in ("property_name", "address", "source_url", "source_type",
                                                                     "scraped_at")}, **u})
                made = unit_object_ids(rec["objectID"], rec["units"])
                for item in made:
                    item["source_type"] = rec["source_type"]
                    item["property_name"] = rec["property_name"]
                legacy_ids.extend(made)
            today = day
    if legacy_records:
        write_legacy(legacy_records, legacy_flat, legacy_ids, out_dir, today)
        print(f"legacy CSV+JSON: {len(legacy_records)} locked properties, {len(legacy_flat)} rows")
    if banned:
        print(f"ERROR {len(banned)} saved-html adapters refused: {', '.join(banned[:8])}", flush=True)
    target = out_dir / f"units_{today}.json"
    if a.patch and prev_files:
        ids = {p["objectID"] for p in conf}
        units = [u for u in prev if u["property_objectID"] not in ids] + units
        target = prev_files[-1]
    json.dump(units, open(target, "w"), indent=1)
    # The report covers the whole day: a --patch / --retry-failed run replaces its buildings' lines in the day's log
    # instead of overwriting refresh_<day>.md with the subset (UT 12-11's report had shrunk to the last patched building).
    rday = re.search(r"(\d{4}-\d{2}-\d{2})", Path(target).name).group(1)
    logf = out_dir / f"refresh_{rday}.log.json"
    if a.patch and logf.exists():
        mine = {x["objectID"]: x for x in log}
        old = json.loads(logf.read_text())
        log = [mine.pop(x["objectID"], x) for x in old] + list(mine.values())
    logf.write_text(json.dumps(log, indent=0))
    today = rday
    # a config set to no_public_pricing (condo, realtor-only, "call for pricing") has no rows by design: not a failure
    nopub = [x for x in log if x.get("backend") == "no_public_pricing"]
    fails = [x for x in log if not x["ok"] and x.get("backend") != "no_public_pricing"]
    md = [f"# Listings refresh {today} ({cfg['name']})", "",
          f"- buildings: {len(log)}  ok: {len(log) - len(fails) - len(nopub)}  failed: {len(fails)}  "
          f"no public pricing (by config): {len(nopub)}  rows: {sum(x['rows'] for x in log)}",
          f"- statuses: {dict(Counter(x['status'].split(' (')[0].split(chr(10))[0][:70] for x in log))}", "",
          "## Failed (back to the build phase, or save a rescue file)", ""] + \
         [f"- {x['objectID']}: {x['status'].split(chr(10))[0][:160]}" for x in fails] + \
         ["", "## Big moves since last run (check by hand, do not 'fix' in a refresh)", ""] + \
         [f"- {x['objectID']}: median ${x['median_before']} -> ${x['median_now']}" for x in log if x["swing"]] + \
         [f"- {x['objectID']}: rows {x['rows_before']} -> {x['rows']}" for x in log
          if x["ok"] and x["rows_before"] and abs(x["rows"] - x["rows_before"]) > max(3, 0.5 * x["rows_before"])]
    # A frozen rescue reports "ok" with the same rows every week, so the publisher sees no change and the site keeps
    # stale prices (A&M 2026-12-13: 13 rescues from 11-17 were still live). Name them with their age.
    stale = []
    for p in all_conf:
        if p.get("backend") == "headed_rescue" and (p.get("params") or {}).get("file"):
            try:
                cap = json.loads((ROOT / p["params"]["file"]).read_text()).get("captured_at") or ""
                age = (time.mktime(time.strptime(today, "%Y-%m-%d")) - time.mktime(time.strptime(cap[:10], "%Y-%m-%d"))) // 86400
            except (OSError, ValueError):
                cap, age = "?", 999
            if age > 14:
                stale.append(f"- {p['objectID']}: captured {cap} ({int(age)} days ago)")
    if stale:
        md += ["", f"## Frozen rescues older than 14 days ({len(stale)}): move to a live adapter or re-capture in Chrome", ""] + stale
    (out_dir / f"refresh_{today}.md").write_text("\n".join(md))
    with (out_dir / f"run_log_{today}.txt").open("a" if a.patch else "w") as f:   # later lines win in the updater
        f.write("\n".join(run_log) + "\n")
    print("\n".join(md[:4]), f"\n-> {target}")
    if banned:
        print(f"WARNING {len(banned)} buildings skipped (saved-HTML adapters need a live adapter or rescue); "
              f"outputs written. --strict makes this exit 2.", flush=True)
        if a.strict:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
