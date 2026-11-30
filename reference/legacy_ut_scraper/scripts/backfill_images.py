#!/usr/bin/env python3
"""One-off backfill: scrape image columns for every property in properties_config.json.

Writes output/image_backfill_YYYY-MM-DD.csv with one row per property:
canonical_name, layout_image_url, price_image_url, concessions_image_url, source_url
(each *_image_url is the first non-blank value across that property's extracted rows).

Resumable: already-written properties are skipped on re-run.
"""
import csv
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "extractors"))
import http_extractors  # noqa: E402

CONFIG = os.path.join(HERE, "properties_config.json")
NODE_SCRIPT = os.path.join(HERE, "extractors", "dom_extract.js")
OUT = os.path.join(HERE, "output", f"image_backfill_{datetime.date.today().isoformat()}.csv")
FIELDS = ["canonical_name", "layout_image_url", "price_image_url",
          "concessions_image_url", "source_url"]
POLITE_DELAY_S = 4


def log(msg):
    print(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {msg}", flush=True)


def node_path():
    try:
        return subprocess.check_output(["npm", "root", "-g"], text=True).strip()
    except Exception:
        return "/opt/homebrew/lib/node_modules"


def run_dom(backend, url, npath, params=None):
    env = dict(os.environ, NODE_PATH=npath)
    try:
        out = subprocess.check_output(
            ["node", NODE_SCRIPT, backend, url, json.dumps(params or {})],
            env=env, text=True, timeout=180)
        return json.loads(out.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {"status": "error: extractor timeout", "rows": []}
    except (subprocess.CalledProcessError, json.JSONDecodeError, IndexError) as e:
        return {"status": f"error: {e}", "rows": []}


def first(rows, key):
    for r in rows:
        v = r.get(key, "")
        if v:
            return v
    return ""


def main():
    with open(CONFIG) as f:
        cfg = json.load(f)
    backends = cfg["backends"]
    props = cfg["properties"]

    done = set()
    if os.path.exists(OUT):
        with open(OUT) as f:
            done = {r["canonical_name"] for r in csv.DictReader(f)}
        log(f"resuming; {len(done)} properties already written")

    npath = node_path()
    dom_cache = {}
    failures = []
    mode = "a" if done else "w"
    with open(OUT, mode, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if mode == "w":
            writer.writeheader()

        last_host = None
        for i, p in enumerate(props, 1):
            name = p["property_name"]
            if name in done:
                continue
            backend = p["backend"]
            btype = backends[backend]["type"]
            url = p["url"]
            log(f"[{i}/{len(props)}] {name} [{backend}/{btype}]")

            host = url.split("/")[2]
            if host == last_host:
                time.sleep(POLITE_DELAY_S)
            last_host = host

            rows, status = [], "ok"
            try:
                if btype == "http":
                    rows = http_extractors.EXTRACTORS[backend](url, p.get("params", {}))
                else:
                    sid = p["source_id"]
                    if sid not in dom_cache:
                        dom_cache[sid] = run_dom(backend, url, npath, p.get("params"))
                    status = dom_cache[sid]["status"]
                    rows = dom_cache[sid]["rows"]
            except Exception as e:
                status = f"error: {e}"

            if status != "ok" or not rows:
                failures.append((name, status if status != "ok" else "no rows"))
                log(f"  FAILED: {status if status != 'ok' else 'no rows extracted'}")

            writer.writerow({
                "canonical_name": name,
                "layout_image_url": first(rows, "layout_image_url"),
                "price_image_url": first(rows, "price_image_url"),
                "concessions_image_url": first(rows, "concessions_image_url"),
                "source_url": url,
            })
            f.flush()

    log(f"DONE → {OUT}")
    if failures:
        log(f"{len(failures)} failures:")
        for n, s in failures:
            log(f"  {n}: {s}")


if __name__ == "__main__":
    main()
