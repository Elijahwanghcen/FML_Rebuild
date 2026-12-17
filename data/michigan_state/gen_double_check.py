"""Build double_check_results.json. Searches come only from cache/websearches.json entries that really ran; a step is claimed only if all of it
was done (brief 2026-12-15-double-check). Partly done = not_searched, notes kept."""
import json, collections
L = json.load(open("double_check.json")); U = json.load(open("out/units_2026-12-15.json")); H = json.load(open("holds.json"))
P = {p["objectID"]: p for p in json.load(open("listing_config.json"))["properties"]}
RAN = {}
for r in json.load(open("cache/websearches.json")):
    if r["ran"]: RAN[r["q"]] = 1
rows = collections.defaultdict(list)
for x in U: rows[x["property_objectID"]].append(x)
# id: (substrings of the queries run for it, steps done in full, verdict, manager / owner, note)
X = json.load(open("double_check_notes.json"))
out, used = [], set()
for t in L:
    i = t["objectID"]; p = P.get(i); r = rows.get(i, []); n = X.get(i, {})
    q = [s for s in RAN if any(k.lower() in s.lower() for k in n.get("q", []))]; used |= set(q)
    e = {"objectID": i, "name": t["name"], "verdict": None, "url": (p or {}).get("url") or t["website"], "source_type": None, "platform": (p or {}).get("backend"), "address_on_source": None, "price_samples": [], "per": "not stated",
         "unit_count": t["units_est"], "manager": n.get("manager") or t["manager"], "new_name": None, "how_to_read": None, "price_is_current": False if "price_is_current false" in (n.get("note") or "") else None, "steps_done": n.get("steps", []), "searches": q, "searched": bool(q), "notes": n.get("note")}
    if n.get("verdict"): e["verdict"] = n["verdict"]
    elif p and r:
        e.update(verdict="layouts_only", source_type="own site" if "greystar" not in p["url"] else "manager", how_to_read="pin in listing_config.json")
        e["notes"] = e["notes"] or "Own or manager site read in full today: %d layout or unit rows, no rent printed." % len(r)
        if e["manager"] == "DTN Management" or i in X["_dtn"]: e["notes"] += " DTN's lease portal (securecafe.com) shows a bot check, so it was not read; DTN's 2026 living guide prints no rent."
    else: e["verdict"] = "not_searched"
    if e["verdict"] == "blocked" and not n.get("noblock"): e["notes"] = (e["notes"] or "") + " Own site showed a bot check to one plain request; not retried or opened another way."
    e["notes"] = (e["notes"] or "").strip() or None
    out.append(e)
json.dump(out, open("double_check_results.json", "w"), indent=1, ensure_ascii=False)
print(len(out), collections.Counter(e["verdict"] for e in out)); print("no note:", [e["objectID"] for e in out if not e["notes"]]); print("ran but unused:", [q for q in RAN if q not in used])
