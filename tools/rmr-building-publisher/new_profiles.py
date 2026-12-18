#!/usr/bin/env python3
"""Rebuild campus -> new Rate My Rent profile campus: the create_building + first update_building payload per building.

publish_buildings.py keeps an existing profile's floor plans fresh. This builds the whole first profile of a campus the
site has never had (rate-my-rent shared/profile-campuses.mjs): name, type, neighborhood and pin for create_building,
then address, website, amenities, cover + gallery, floor plans, management, aliases and sources for update_building.

Only live buildings (no publish_hold). Reddit is never a source: no Reddit-only aliases, no thread counts.
Pins: address points, parcels, footprints and Google pins (Elijah, 2026-12-17: include them; --no-google-pins leaves
them out). coord_review pins are always left out (the building is listed without a map pin).

  python3 new_profiles.py build <campus>|all     -> data/<campus>/publish/new_profiles.json + review_new.md
  python3 new_profiles.py approve <campus>|all --by NAME
                                                 -> data/<campus>/publish/approval_new.json (sha256 of new_profiles.json)
  RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 new_profiles.py load <campus>|all
      one building at a time (the site's writes share one revision, so parallel writes conflict): create_building, then
      get_building + update_building with the whole profile. Resumable: data/<campus>/publish/rmr_ids.json (objectID ->
      id) and new_applied.jsonl (done, held, errors). A name create_building finds on another building is held, never
      overwritten.

Checks that hold a field back (listed in review_new.md, never guessed):
  rent under $300 (dropped by scraped_plans), rents that fall as beds rise without a per-person tag (tagged, noted),
  one layout image shared by plans with different bed counts (images dropped), names shared by two buildings (held).
"""
import argparse, datetime as dt, hashlib, json, os, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from publish_buildings import (ROOT, PER_PERSON, MAX_PLANS, CONFIRM_ENV, scraped_plans, per_person_by_rents, slug, num,  # noqa: E402
                               mcp)

CAMPUSES = {   # FML slug -> site campus id (rate-my-rent shared/profile-campuses.mjs)
    "arizona_state": "asu", "ucf": "ucf", "ohio_state": "osu", "florida": "uf", "uiuc": "uiuc", "minnesota": "umn",
    "purdue": "purdue", "fiu": "fiu", "washington": "uw", "nyu": "nyu", "penn_state": "psu", "michigan_state": "msu",
}
TYPES = {"apartment": "apartment", "condo": "condo", "student_housing": "student_housing", "dorm": "student_housing",
         "house": "house", "townhome": "house", "duplex": "house", "co_op": "co_op", "coop": "co_op", "greek": "greek",
         "mixed_use": "mixed_use"}
GOOGLE_PIN = re.compile(r"^(places_pin|registration_or_google_point|mpls_licence_or_google_pin|pin_unverified|lead pin|directory_pin)")
TRACKING = re.compile(r"^(utm_|gclid|fbclid|switch_cls|y_source|mc_|_ga)", re.I)
BAD_ALIAS = re.compile(r"\b(near|student housing &|apartments? near|for rent|leasing office)\b", re.I)
MAX_GALLERY, MAX_AMENITIES, MAX_SOURCES = 40, 60, 20


def https(u):
    if not u or not isinstance(u, str) or not re.match(r"^https?://", u):
        return None
    p = urlsplit(re.sub(r"^http://", "https://", u.strip()))
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)]
    return urlunsplit((p.scheme, re.sub(r":443$", "", p.netloc), p.path or "/", urlencode(q), ""))


def listy(v):
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.startswith("["):
        try:
            import ast
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return []
    return [v] if v else []


def newest_units(d):
    files = sorted((d / "out").glob("units_20*.json"))
    return json.loads(files[-1].read_text()) if files else json.loads((d / "out" / "units.json").read_text())


def reddit_names(d):
    f = d / "cand_reddit.json"
    return {slug(x.get("name")) for x in json.loads(f.read_text())} if f.exists() else set()


def other_names(d):
    """Names a non-Reddit source gave a place: an alias must be one of them to go on the site (aliases can't be removed)."""
    names = set()
    for f in ("cand_overture", "cand_places", "cand_pm_raw", "cand_rcp"):
        p = d / f"{f}.json"
        if p.exists():
            names |= {slug(x.get("name")) for x in json.loads(p.read_text())}
    return names


def plan_key(p):
    """Same plan twice: 'A1' and 'A1 — A1' (a unit-type row echoing its plan) with the same beds,
    baths, size, rent and image."""
    label = re.sub(r"\s*\[.*?\]", "", p.get("unit_label", "")).split(" — ")[0].strip().lower()
    return (label, p.get("beds"), p.get("baths"), p.get("sqft"), p.get("base_rent"), p.get("layout_image_url"))


def dedupe_plans(plans, notes=None):
    seen, out = set(), {}
    for k, p in plans.items():
        key = plan_key(p)
        if key in seen:
            continue
        seen.add(key)
        out[k] = p
    if notes is not None and len(out) < len(plans):
        notes.append(f"{len(plans) - len(out)} duplicate plan(s) dropped (same plan listed twice)")
    return out


def plans_of(rows, notes):
    plans = dedupe_plans(scraped_plans(rows), notes)
    if plans and PER_PERSON not in json.dumps(plans) and per_person_by_rents(plans):
        notes.append("rent falls at every step up in beds: plans tagged per person")
        for p in plans.values():
            p["unit_label"] = f"{p['unit_label']} {PER_PERSON}"
    by_img = defaultdict(set)
    for p in plans.values():
        if p.get("layout_image_url"):
            by_img[p["layout_image_url"]].add(p.get("beds"))
    shared = {u for u, beds in by_img.items() if len(beds) > 1}
    if shared:
        notes.append(f"{len(shared)} layout image(s) shown for different bed counts: those images left out")
        for p in plans.values():
            if p.get("layout_image_url") in shared:
                p.pop("layout_image_url")
    rents = defaultdict(list)
    for p in plans.values():
        if p.get("beds") is not None and p.get("base_rent"):
            rents[p["beds"]].append(p["base_rent"])
    if len(rents) >= 2 and PER_PERSON not in json.dumps(plans):
        meds = [sorted(v)[len(v) // 2] for _, v in sorted(rents.items())]
        if any(x > y for x, y in zip(meds, meds[1:])):
            notes.append("CHECK: a bigger layout advertises less than a smaller one, but plans are not per person")
    if len(plans) > MAX_PLANS:
        notes.append(f"{len(plans)} plans: kept the {MAX_PLANS} priced first")
        keep = sorted(plans, key=lambda k: (not plans[k].get("base_rent"), k))[:MAX_PLANS]
        plans = {k: plans[k] for k in keep}
    for p in plans.values():
        for f in ("layout_image_url", "source_url"):
            if p.get(f):
                p[f] = https(p[f]) or p.pop(f)
            if f in p and not p[f]:
                p.pop(f)
    for p in plans.values():          # the site's plan fields are numbers or text; beds/baths stay whole where they are
        for f in ("beds", "baths", "sqft", "base_rent"):
            if isinstance(p.get(f), float) and p[f].is_integer():
                p[f] = int(p[f])
    return plans


def build(campus, google_pins=True):
    d = ROOT / "data" / campus
    site = CAMPUSES[campus]
    buildings = [b for b in json.loads((d / "out" / "buildings.json").read_text()) if not b.get("publish_hold")]
    units = defaultdict(list)
    for u in newest_units(d):
        units[u["property_objectID"]].append(u)
    photos = json.loads((d / "out" / "photos.json").read_text())
    amen = {a["objectID"]: a for a in json.loads((d / "out" / "amenities.json").read_text())}
    reddit, sourced = reddit_names(d), other_names(d)
    names = Counter(slug(b["canonical_name"]) for b in buildings)
    out, held = [], []
    for b in buildings:
        oid, notes = b["objectID"], []
        if names[slug(b["canonical_name"])] > 1:
            held.append((oid, b["canonical_name"], "two live buildings share this name"))
            continue
        create = {"campus": site, "name": b["canonical_name"][:200],
                  "propertyType": TYPES.get(b.get("property_type"), "other")}
        if b.get("area"):
            create["area"] = b["area"]
        pin_ok = b.get("lat") is not None and b.get("lng") is not None and not b.get("coord_review")
        if pin_ok and GOOGLE_PIN.match(b.get("coord_method") or "") and not google_pins:
            pin_ok = False
            notes.append(f"pin from {b.get('coord_method')}: left off (Google-only)")
        elif b.get("coord_review"):
            notes.append("pin under review: left off")
        if pin_ok:
            create["lat"], create["lng"] = round(b["lat"], 6), round(b["lng"], 6)
        ch = {}
        if b.get("address"):
            ch["address"] = re.sub(r"[,\s]+$", "", b["address"])[:500]
        if https(b.get("website_url")):
            ch["website"] = https(b["website_url"])
        a = amen.get(oid)
        if a:
            names_a = [n for group in ("apartment", "community", "premium") for n in (a.get("features") or {}).get(group, [])]
            if names_a:
                ch["amenities"] = list(dict.fromkeys(names_a))[:MAX_AMENITIES]
        ph = photos.get(oid) or {}
        gallery = [{"src": https(g["src"]), "title": (" ".join((g.get("title") or "").split()) or b["canonical_name"])[:200]}
                   for g in ph.get("gallery") or [] if https(g.get("src"))][:MAX_GALLERY]
        if gallery:
            ch["gallery"] = gallery
        cover = https(ph.get("cover")) or (gallery[0]["src"] if gallery else None)
        if cover:
            ch["image"] = cover
        plans = plans_of(units.get(oid, []), notes)
        if plans:
            ch["floorPlans"] = plans
        facts = {}
        if b.get("management_company"):
            # A condo's association manager runs the building, not the leases: say so (management_role, 12-17).
            label = "Condo association" if b.get("management_role") == "association" else "Management"
            facts[label] = str(b["management_company"])[:200]
        priced = [p["base_rent"] for p in plans.values() if p.get("base_rent")]
        if priced and b.get("verifiedAt"):
            facts["Listed rents checked"] = b["verifiedAt"]
        if facts:
            ch["facts"] = facts
        if pin_ok:      # the site's map reads the profile's pin, not the one create_building stores
            ch["lat"], ch["lng"], ch["locationAccuracy"] = create["lat"], create["lng"], "approximate"
        aliases = []
        for al in b.get("aliases") or []:
            s = slug(al)
            if not s or s == slug(b["canonical_name"]) or len(al) > 60 or BAD_ALIAS.search(al):
                continue
            if s in reddit and s not in sourced:
                continue                                  # a name only Reddit used
            if names.get(s):
                notes.append(f"alias \"{al}\" is another building's name: left out")
                continue
            aliases.append(al)
        if aliases:
            ch["aliases"] = aliases
        srcs = [https(u) for u in [b.get("website_url"), *listy(b.get("source_urls")),
                                   *[p.get("source_url") for p in plans.values()], *[g.get("source_page") for g in ph.get("gallery") or []]]]
        srcs = [u for u in dict.fromkeys(srcs) if u and "reddit.com" not in u][:MAX_SOURCES]
        if ch and not srcs:
            notes.append("no https source for the profile: profile held, building still created")
            ch = {}
        out.append({"objectID": oid, "create": create, "changes": ch, "sourceUrls": srcs, "notes": notes})
    return site, out, held


def review(campus, site, out, held):
    n = len(out)
    c = Counter()
    for x in out:
        for k in x["changes"]:
            c[k] += 1
        if "lat" in x["create"]:
            c["pin"] += 1
    plans = sum(len(x["changes"].get("floorPlans", {})) for x in out)
    priced = sum(1 for x in out if any(p.get("base_rent") for p in x["changes"].get("floorPlans", {}).values()))
    lines = [f"# {campus} → {site}: {n} buildings to create", "",
             f"- with map pin {c['pin']}, address {c['address']}, website {c['website']}, cover {c['image']}, gallery {c['gallery']}",
             f"- amenities {c['amenities']}, floor plans {c['floorPlans']} bldgs / {plans} plans, priced {priced}, aliases {c['aliases']}",
             f"- held (not created): {len(held)}", ""]
    if held:
        lines += ["## Held", ""] + [f"- {o} — {nm}: {why}" for o, nm, why in held] + [""]
    flagged = [x for x in out if x["notes"]]
    if flagged:
        lines += ["## Notes", ""]
        for x in flagged:
            lines.append(f"- **{x['create']['name']}** ({x['objectID']}): " + "; ".join(x["notes"]))
    return "\n".join(lines) + "\n"


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"['‘’`.]", "", (s or "").lower().replace("&", " and "))).strip()


def approve(campus, by):
    pub = ROOT / "data" / campus / "publish"
    digest = hashlib.sha256((pub / "new_profiles.json").read_bytes()).hexdigest()
    (pub / "approval_new.json").write_text(json.dumps({"campus": campus, "new_profiles_sha256": digest, "approved_by": by,
                                                       "approved_at": dt.date.today().isoformat()}, indent=1))
    print(f"{campus}: approved {digest[:12]} by {by}")


def retrying(m, name, args, write=True, tries=5):
    """A write the site refused because another write moved its revision first (CONFLICT) is read and sent again."""
    for i in range(tries):
        try:
            return m.call(name, args, allow_write=write)
        except RuntimeError as e:
            busy = "unavailable" in str(e).lower()      # the site shedding load: back off longer
            if not ("CONFLICT" in str(e) or busy) or i == tries - 1:
                raise
            time.sleep((10 if busy else 1.5) * (i + 1))


def load(campus, limit=None):
    if os.environ.get(CONFIRM_ENV[0]) != CONFIRM_ENV[1]:
        sys.exit(f"set {CONFIRM_ENV[0]}={CONFIRM_ENV[1]} after the campus is approved")
    pub = ROOT / "data" / campus / "publish"
    raw = (pub / "new_profiles.json").read_bytes()
    appr = json.loads((pub / "approval_new.json").read_text())
    if appr.get("new_profiles_sha256") != hashlib.sha256(raw).hexdigest() or not appr.get("approved_by"):
        sys.exit(f"{campus}: approval_new.json does not match new_profiles.json: approve again")
    plan = json.loads(raw)
    site = plan["campus"]
    ids_f, log_f = pub / "rmr_ids.json", pub / "new_applied.jsonl"
    ids = json.loads(ids_f.read_text()) if ids_f.exists() else {}
    done = set()
    if log_f.exists():
        done = {json.loads(l)["objectID"] for l in log_f.read_text().splitlines() if json.loads(l).get("status") == "done"}
    m = mcp()
    reason = f"New {site} campus profile from FML_Rebuild (verified {dt.date.today().isoformat()}), approved by {appr['approved_by']}"

    def log(rec):
        with log_f.open("a") as f:
            f.write(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds"), **rec}) + "\n")

    n = {"done": 0, "held": 0, "error": 0, "skipped": 0}
    for b in plan["buildings"]:
        oid = b["objectID"]
        if oid in done:
            n["skipped"] += 1
            continue
        if limit is not None and n["done"] + n["held"] + n["error"] >= limit:
            break
        try:
            if not ids.get(oid):
                r = retrying(m, "create_building", {**b["create"], "reason": reason})
                if r.get("created"):
                    bid = r["building"]["id"]
                else:
                    ex = r.get("existing") or {}
                    if ex.get("status") != "active" or norm(ex.get("name")) != norm(b["create"]["name"]):
                        log({"objectID": oid, "status": "held", "why": f"name belongs to {ex}"})
                        n["held"] += 1
                        continue
                    bid = ex["id"]
                ids[oid] = bid
                ids_f.write_text(json.dumps(ids, indent=1, sort_keys=True))
            bid = ids[oid]
            if b["changes"]:
                changes = dict(b["changes"])
                for attempt in range(3):
                    g = m.call("get_building", {"campus": site, "id": bid})
                    try:
                        retrying(m, "update_building", {"campus": site, "id": bid, "expectedRevision": g["revision"],
                                                        "reason": reason, "sourceUrls": b["sourceUrls"], "changes": changes}, tries=1)
                        break
                    except RuntimeError as e:
                        msg = str(e)
                        if "CONFLICT" in msg and attempt < 2:
                            time.sleep(2)
                            continue
                        if "alias" in msg.lower() and "aliases" in changes:
                            changes.pop("aliases")       # an alias another building holds: the profile goes on without it
                            log({"objectID": oid, "id": bid, "status": "note", "why": "aliases dropped: " + msg[:200]})
                            continue
                        raise
            log({"objectID": oid, "id": bid, "status": "done", "fields": sorted(b["changes"])})
            snap_f, loaded = _loaded(campus)    # so a later diff/update sees what this building got
            snap_f.parent.mkdir(exist_ok=True)
            loaded[oid] = b["changes"]
            snap_f.write_text(json.dumps(loaded))
            n["done"] += 1
        except Exception as e:            # one building's error never stops the campus; the log keeps it for a rerun
            log({"objectID": oid, "id": ids.get(oid), "status": "error", "why": str(e)[:500]})
            n["error"] += 1
    print(f"{campus:15} {site:7} {n}")


# ---- updates to buildings already loaded ---------------------------------------------------------------------------
# private/loaded_profiles.json is what each loaded building last got (git-ignored: it holds Google pins). A rebuild
# that changes a loaded building is sent as a patch of only its changed fields: `diff` shows them, `update` sends them.

def _loaded(campus):
    f = ROOT / "data" / campus / "private" / "loaded_profiles.json"
    return f, (json.loads(f.read_text()) if f.exists() else {})


def patch_of(old, new):
    """The update_building changes that turn `old` into `new`; merge-patch fields (facts, floorPlans) send only the
    keys that changed, with null for removed ones. Aliases only ever add."""
    out = {}
    for f in sorted(set(old) | set(new)):
        a, b = old.get(f), new.get(f)
        if a == b:
            continue
        if f in ("facts", "floorPlans"):
            a, b = a or {}, b or {}
            d = {k: b.get(k) for k in set(a) | set(b) if a.get(k) != b.get(k)}
            if d:
                out[f] = d
        elif f == "aliases":
            add = [x for x in (b or []) if x not in (a or [])]
            if add:
                out[f] = add
        elif f in ("lat", "lng", "locationAccuracy"):
            out.update({k: new.get(k) for k in ("lat", "lng", "locationAccuracy") if k in new})
        elif b is not None:              # a field the rebuild no longer has is left as it is on the site
            out[f] = b
    return out


def plan_updates(campus):
    pub = ROOT / "data" / campus / "publish"
    plan = json.loads((pub / "new_profiles.json").read_text())
    ids = json.loads((pub / "rmr_ids.json").read_text())
    _, loaded = _loaded(campus)
    todo = []
    for b in plan["buildings"]:
        oid = b["objectID"]
        if not ids.get(oid) or oid not in loaded:
            continue
        p = patch_of(loaded[oid], b["changes"])
        if p:
            todo.append((b, ids[oid], p))
    return plan, todo


def diff(campus):
    plan, todo = plan_updates(campus)
    fields = Counter(f for _, _, p in todo for f in p)
    lines = [f"# {campus} ({plan['campus']}): {len(todo)} loaded buildings change", "",
             "Fields: " + ", ".join(f"{f} {n}" for f, n in fields.most_common()), ""]
    for b, bid, p in todo:
        lines.append(f"- {b['create']['name']} (#{bid}): " + "; ".join(
            f"{f} {len(v) if isinstance(v, (list, dict)) else v!r}"[:160] for f, v in p.items()))
    (ROOT / "data" / campus / "publish" / "update_review.md").write_text("\n".join(lines) + "\n")
    print(f"{campus:15} {plan['campus']:7} {len(todo)} buildings change: {dict(fields)}")


def update(campus):
    if os.environ.get(CONFIRM_ENV[0]) != CONFIRM_ENV[1]:
        sys.exit(f"set {CONFIRM_ENV[0]}={CONFIRM_ENV[1]} after the campus is approved")
    pub = ROOT / "data" / campus / "publish"
    raw = (pub / "new_profiles.json").read_bytes()
    appr = json.loads((pub / "approval_new.json").read_text())
    if appr.get("new_profiles_sha256") != hashlib.sha256(raw).hexdigest() or not appr.get("approved_by"):
        sys.exit(f"{campus}: approval_new.json does not match new_profiles.json: approve again")
    plan, todo = plan_updates(campus)
    site = plan["campus"]
    snap_f, loaded = _loaded(campus)
    log_f = pub / "new_updates.jsonl"
    m = mcp()
    reason = f"FML_Rebuild gap fill (verified {dt.date.today().isoformat()}), approved by {appr['approved_by']}"
    n = Counter()
    for b, bid, p in todo:
        rec = {"at": dt.datetime.now().isoformat(timespec="seconds"), "objectID": b["objectID"], "id": bid}
        try:
            for attempt in range(3):
                g = m.call("get_building", {"campus": site, "id": bid})
                try:
                    retrying(m, "update_building", {"campus": site, "id": bid, "expectedRevision": g["revision"],
                                                    "reason": reason, "sourceUrls": b["sourceUrls"], "changes": p}, tries=4)
                    break
                except RuntimeError as e:
                    if "CONFLICT" in str(e) and attempt < 2:
                        time.sleep(2)
                        continue
                    if "alias" in str(e).lower() and "aliases" in p:
                        p.pop("aliases")
                        continue
                    raise
            loaded[b["objectID"]] = b["changes"]
            snap_f.write_text(json.dumps(loaded))
            rec.update(status="done", fields=sorted(p))
            n["done"] += 1
        except Exception as e:
            rec.update(status="error", why=str(e)[:500])
            n["error"] += 1
        with log_f.open("a") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"{campus:15} {site:7} {dict(n)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "approve", "load", "diff", "update"])
    ap.add_argument("campus")
    ap.add_argument("--no-google-pins", action="store_true")
    ap.add_argument("--by")
    ap.add_argument("--limit", type=int, help="load: stop after this many buildings (a smoke test)")
    a = ap.parse_args()
    for campus in (CAMPUSES if a.campus == "all" else [a.campus]):
        if a.cmd == "approve":
            approve(campus, a.by or sys.exit("--by NAME"))
            continue
        if a.cmd == "load":
            load(campus, a.limit)
            continue
        if a.cmd in ("diff", "update"):
            (diff if a.cmd == "diff" else update)(campus)
            continue
        site, out, held = build(campus, not a.no_google_pins)
        pub = ROOT / "data" / campus / "publish"
        pub.mkdir(exist_ok=True)
        (pub / "new_profiles.json").write_text(json.dumps({"campus": site, "buildings": out, "held": held}, indent=1))
        (pub / "review_new.md").write_text(review(campus, site, out, held))
        print(f"{campus:15} {site:7} {len(out):4} buildings, {len(held)} held, "
              f"{sum(1 for x in out if x['changes'].get('floorPlans'))} with plans")


if __name__ == "__main__":
    main()
