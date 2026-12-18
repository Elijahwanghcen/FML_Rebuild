#!/usr/bin/env python3
"""Rebuild refresh -> Rate My Rent building profiles (floor plans), for every campus that is not a UT listing catalog.

UT's Find My Lease catalog is updated by tools/rmr-discrepancy-updater (get_listing / update_listing). Every other
campus (Texas A&M, Michigan, the next one) keeps its floor plans on the building profile: get_building /
update_building(changes.floorPlans), a merge patch keyed by plan id. This tool is that campus's updater. Same policy as
the UT one (Elijah, 2026-10-30): dry run by default, plans no longer advertised are never removed (availability set to
"No longer advertised"), images are refreshed but never blanked, one building per write, every write needs an approval
file whose sha256 matches that building's batch.

Steps
  1. map      python3 publish_buildings.py map <campus>        -> data/<campus>/publish/rmr_ids.json
              objectID -> RMR building id by exact name/alias (search_buildings). Unclear ones are listed, never guessed:
              fill them by hand ("objectID": 1234, or null to skip).
  2. plan     python3 publish_buildings.py plan <campus> [--units data/<campus>/out/units_DATE.json]
              re-reads every mapped profile (get_building), writes runs/<campus>/<date>/{review.md, plan.json,
              approvals/<objectID>.TEMPLATE.json}. Nothing is written to the site.
  3. apply    RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 publish_buildings.py apply <campus> \
                --plan runs/<campus>/<date>/plan.json --only <objectID> --approval runs/<campus>/<date>/approvals/<objectID>.json
              re-reads the profile; refuses if its floor plans changed since the plan; one update_building call.

The campus id on the site is in campuses/<campus>.json as "rmr_campus" (falls back to the slug with dashes).
Auth: ../rmr-discrepancy-updater/mcp_client.py reads ~/.claude.json in-process and never prints the key.
"""
import argparse, datetime as dt, hashlib, json, os, re, statistics, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "rmr-discrepancy-updater"))
sys.path.insert(0, str(ROOT / "aggregator"))

NLA = "No longer advertised"
MIN_SANE_RENT, MAX_PRICE_JUMP = 300, 0.45
FLIP_CAP_ABS, FLIP_CAP_FRAC = 8, 0.40
MAX_PLANS = 100
CONFIRM_ENV = ("RMR_APPLY_CONFIRM", "I_REVIEWED_THE_PLAN")
PER_PERSON = "[Per Installment/Person]"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def core(label):
    return slug(re.sub(r"\[[^\]]*\]", "", label or ""))


def num(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def campus_ids(campus):
    cfg = json.loads((ROOT / "campuses" / f"{campus}.json").read_text())
    return cfg.get("rmr_campus") or campus.replace("_", "-"), ROOT / "data" / campus


def mcp():
    from mcp_client import MCP
    m = MCP()
    m.READ_ONLY_TOOLS = set(m.READ_ONLY_TOOLS) | {"get_building"}
    m.init()
    return m


def sha(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()


_MERGED = re.compile(r"\bmerged\b", re.I)


def fetch_profile(m, campus, bid):
    """get_building for a plan or apply step.

    A building id that the site has already merged into another raises RuntimeError. That one building is skipped
    (the message is the diagnostic). Any other error still raises, so a blip does not skip the rest of the campus
    by looking like a merge."""
    try:
        return m.call("get_building", {"campus": campus, "id": bid}), None
    except RuntimeError as e:
        msg = str(e)
        if _MERGED.search(msg):
            return None, msg
        raise


# ------------------------------------------------------------------ 1. map
def held(d):
    """objectIDs that build_json marked publish_hold (resolutions.json): kept in the data, never published."""
    f = d / "out" / "buildings.json"
    return {b["objectID"]: b["publish_hold"] for b in (json.loads(f.read_text()) if f.exists() else []) if b.get("publish_hold")}


def cmd_map(a):
    rmr, d = campus_ids(a.campus)
    hold = held(d)
    conf = [p for p in json.loads((d / "listing_config.json").read_text())["properties"] if p["objectID"] not in hold]
    if hold:
        print(f"skipping {len(hold)} held buildings (publish_hold)")
    out = d / "publish" / "rmr_ids.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    known = json.loads(out.read_text()) if out.exists() else {}
    m, unclear = mcp(), []
    for p in conf:
        oid = p["objectID"]
        if oid in known:
            continue
        name = p.get("property_name") or oid
        res = m.call("search_buildings", {"campus": rmr, "query": name, "limit": 10})
        hits = res.get("buildings") if isinstance(res, dict) else res
        exact = [h for h in hits or [] if slug(name) in {slug(h.get("name"))} | {slug(x) for x in h.get("aliases") or []}]
        if len(exact) == 1:
            known[oid] = exact[0]["id"]
        else:
            unclear.append((oid, name, [(h.get("id"), h.get("name")) for h in (hits or [])[:4]]))
        time.sleep(0.2)
    out.write_text(json.dumps(known, indent=1, sort_keys=True))
    print(f"{len(known)} mapped -> {out.relative_to(ROOT)}")
    for oid, name, c in unclear:
        print(f"  UNCLEAR {oid} ({name}): candidates {c}  -> add by hand, or null to skip")


# ------------------------------------------------------------------ 2. plan
UNIT_SUFFIX = re.compile(r"\s+[—-]\s+(unit|apt\.?|apartment|home|#)\s*[\w-]+\s*$", re.I)
JSON_NAME = re.compile(r'^\{[^{}]*"name"\s*:\s*"([^"]+)"[^{}]*\}')        # Parcside feed: '{"name":"B2","provider_id":"2"}'
JUNK_LABEL = re.compile(r"^(the home|in every home|every home|all homes|our homes?|features|amenities)\b", re.I)
CODE = re.compile(r"^\s*([A-Z]{1,3}\d{1,2}[A-Z]?)\b")
UPTO = re.compile(r"up to \$([\d,]+)", re.I)


ADDR_UNIT = re.compile(r"^\d+\s+\S.*[—-]\s*(\d+|studio)\s*(bd|bed)", re.I)   # AppFolio vacancy rows: "1402 Holleman Dr 2 - 202 — 2 bd, 1 ba, 800 Sq. Ft."
VARIANT = re.compile(r"\s*\((?:[^()]*)\)\s*$")


def clean_label(label):
    label = re.sub(r"\s+", " ", label or "").strip()
    label = JSON_NAME.sub(lambda m: m.group(1), label)
    if JUNK_LABEL.search(label):
        return ""
    parts = [x.strip() for x in label.split(" — ")]
    if len(parts) == 2 and parts[0] == parts[1]:       # sightmap "X — X"
        label = parts[0]
    return UNIT_SUFFIX.sub("", label).strip()


def base_label(label, beds=None, baths=None):
    """The plan a scraped row belongs to. Rate tiers and room options the leasing feed appends in parentheses
    ("A1 (Private)", "The Pecos (Signature, Walk-In Closet)", "Two BR/One Bath (Premium) [whole apartment]") are one
    plan on the site, shown as a price range. Vacancy lists (one row per address) become "N Bed / M Bath"."""
    label = clean_label(label)
    if ADDR_UNIT.search(label):
        b = "Studio" if beds == 0 else f"{int(beds) if beds is not None else '?'} Bed"
        return f"{b} / {('%g' % baths) if baths is not None else '?'} Bath"
    label = re.sub(r"\s*\[(?![Pp]er [Ii]nstallment)[^\]]*\]", "", label).strip()
    while VARIANT.search(label):
        label = VARIANT.sub("", label).strip()
    return label


def plan_code(label):
    m = CODE.match(label or "")
    return m.group(1) if m else None


def avail_text(raw, lo, hi):
    """Site availability: a price range when the page gives one, else the UT updater's class, else None (keep live)."""
    from discrepancy_updater import avail_class
    m = UPTO.search(raw or "")
    if m and lo:
        hi = max(hi or 0, float(m.group(1).replace(",", "")))
    if lo and hi and hi > lo:
        return f"advertised range ${int(lo)}-${int(hi)}"
    return avail_class(raw) if raw else None


def scraped_plans(rows, live_tagged=False, live_cores=()):
    """Rebuild unit rows -> {plan id: plan fields} in the site's floor-plan shape. Unit-level rows ("A1 — Unit 1123")
    are rolled up into their plan: lowest rent, price range in availability."""
    groups = {}
    for r in rows:
        if (r.get("name") or "").strip().startswith("("):
            continue
        beds, baths = num(r.get("beds")), num(r.get("baths"))
        if not baths:
            # American Campus (acc_lightning) feeds say baths 0 for "2 Bed - 2 Bath": 0 is unknown, the name knows
            m = re.search(r"(\d(?:\.5)?)\s*-?\s*bath", r.get("name") or "", re.I)
            baths = float(m.group(1)) if m else None
            r = dict(r, baths=baths)
        label = clean_label(r.get("name"))
        if core(label) not in live_cores:      # the site keeps this variant as its own plan: keep it separate
            label = base_label(r.get("name"), beds, baths)
        if not label:
            continue
        pid = f"{int(beds) if beds is not None else 'x'}x{int(baths) if baths is not None else 'x'}-{core(label)}"[:80]
        groups.setdefault(pid, []).append((label, r))
    out = {}
    for pid, items in groups.items():
        label, r0 = items[0]
        los = [num(r.get("price_min")) for _, r in items if (num(r.get("price_min")) or 0) >= MIN_SANE_RENT]
        his = [num(r.get("price_max")) or num(r.get("price_min")) for _, r in items
               if (num(r.get("price_min")) or 0) >= MIN_SANE_RENT]
        lo, hi = (min(los), max(his)) if los else (None, None)
        r = min(items, key=lambda x: num(x[1].get("price_min")) or 1e9)[1]
        per_bed = any(x.get("rent_basis") == "per_bed" for _, x in items) or live_tagged
        full = f"{label} {PER_PERSON}" if per_bed and PER_PERSON not in label else label
        imgs = [x.get("layout_image_url") for _, x in items if x.get("layout_image_url")
                and not re.search(r"coming[-_ ]?soon|placeholder|no[-_]?image", x["layout_image_url"], re.I)]
        plan = {"unit_label": full, "beds": num(r.get("beds")), "baths": num(r.get("baths")), "sqft": num(r.get("sqft")),
                "base_rent": lo, "availability": avail_text(r.get("availability"), lo, hi),
                "layout_image_url": imgs[0] if imgs else None,
                "source_url": re.sub(r"^http://", "https://", r.get("source_url") or "") or None}   # the site takes https only
        if len(items) > 1 and plan["availability"] is None:
            plan["availability"] = "Available"
        out[pid] = {k: v for k, v in plan.items() if v is not None}
    return out


def match(live, pid, plan, taken):
    if pid in live and pid not in taken:
        return pid, "id"
    free = {k: lp for k, lp in live.items() if k not in taken}
    for k, lp in free.items():
        if core(lp.get("unit_label")) == core(plan["unit_label"]) and num(lp.get("beds")) == plan.get("beds"):
            return k, "label"
    c = [k for k, lp in free.items() if core(lp.get("unit_label")) == core(plan["unit_label"])]
    if len(c) == 1:         # same name, beds recorded differently (a studio as 0 or 1 bed)
        return c[0], "label"
    code = plan_code(plan["unit_label"])
    if code:
        c = [k for k, lp in free.items() if plan_code(lp.get("unit_label")) == code
             and num(lp.get("beds")) in (None, plan.get("beds"))]
        if len(c) > 1:      # duplicates on the site (same plan pushed twice): same sqft first, then the oldest id
            c = sorted(c, key=lambda k: (num(free[k].get("sqft")) != plan.get("sqft"), len(k), k))[:1]
        if c:
            return c[0], "plan code"
    c = [k for k, lp in free.items() if num(lp.get("beds")) == plan.get("beds") and plan.get("sqft")
         and num(lp.get("sqft")) == plan.get("sqft")]
    if len(c) > 1:      # a plan beats a single open unit of that plan ("Unit 1902 (2 Bedroom/2 bath Large)")
        c = [k for k in c if not re.match(r"\s*(unit|apt\.?)\s*#?\d", free[k].get("unit_label") or "", re.I)] or c
    if len(c) > 1:      # "B1" and "B1 Premium" share a size: the word premium / deluxe / xl must agree
        tag = lambda s: frozenset(re.findall(r"premium|deluxe|platinum|elite|prime|penthouse|xl|large|balcony|loft|"
                                             r"townhome|corner", (s or "").lower()))
        c = [k for k in c if tag(free[k].get("unit_label")) == tag(plan["unit_label"])]
    if len(c) == 1:
        return c[0], "beds+sqft"
    sc = core(plan["unit_label"])
    c = [k for k, lp in free.items() if num(lp.get("beds")) == plan.get("beds") and core(lp.get("unit_label"))
         and (core(lp.get("unit_label")).startswith(sc + "-") or sc.startswith(core(lp.get("unit_label")) + "-"))]
    return (c[0], "label prefix") if len(c) == 1 else (None, None)


def dup_key(lp):
    return (core(lp.get("unit_label")), num(lp.get("beds")), num(lp.get("baths")), num(lp.get("sqft")), num(lp.get("base_rent")))


def per_person_by_rents(scraped):
    """Student buildings price per bed: the 4-bed plan advertises less than the 1-bed. When the medians fall at every
    step up in beds (at least three bed counts), the feed is per person even if it did not say so."""
    by = {}
    for p in scraped.values():
        if p.get("beds") is not None and p.get("base_rent"):
            by.setdefault(p["beds"], []).append(p["base_rent"])
    meds = [statistics.median(v) for _, v in sorted(by.items())]
    return len(meds) >= 3 and all(x > y for x, y in zip(meds, meds[1:]))


def building_ops(oid, live_plans, scraped, failed, vacancy_list=False, hand=None):
    # hold_reason, not `held`: cmd_plan also calls the module function held() (publish_hold pins).
    # A local named held makes that call raise UnboundLocalError.
    ops, notes, hold_reason = {}, [], None
    if failed:
        return {}, [f"scrape failed ({failed}): left as is"], "scrape_failed"
    live_tagged = any(PER_PERSON in (lp.get("unit_label") or "") for lp in live_plans.values())
    if PER_PERSON not in json.dumps(scraped) and not live_tagged and not vacancy_list and per_person_by_rents(scraped):
        notes.append("rent falls at every step up in beds: tagged per person")
        for p in scraped.values():
            p["unit_label"] = f"{p['unit_label']} {PER_PERSON}"
    # the same plan pushed twice (identical label, size, rent): keep the oldest id, drop the copies before matching
    seen, dups = {}, []
    for k in sorted(live_plans, key=lambda k: (len(k), k)):
        if live_plans[k].get("availability") == NLA:
            continue
        if dup_key(live_plans[k]) in seen:
            dups.append(k)
            ops[k] = None
            notes.append(f"duplicate of {seen[dup_key(live_plans[k])]} removed: {live_plans[k].get('unit_label')}")
        else:
            seen[dup_key(live_plans[k])] = k
    used = set(dups)
    exact = lambda pid: pid in live_plans or any(core(lp.get("unit_label")) == core(scraped[pid]["unit_label"])
                                                 for lp in live_plans.values())
    pairs, unmatched = [], []
    for pid in list(scraped):       # data/<campus>/publish/plan_matches.json: {objectID: {scraped plan label: live plan id}}
        k = (hand or {}).get(clean_label(scraped[pid]["unit_label"]).replace(PER_PERSON, "").strip())
        if k in live_plans and k not in used:
            used.add(k)
            pairs.append((pid, k, "hand match"))
    for pid in sorted(scraped, key=lambda x: not exact(x)):      # exact ids / labels first, fuzzy matches after
        if any(pid == x[0] for x in pairs):
            continue
        k, how = match(live_plans, pid, scraped[pid], used)
        if k is None:
            unmatched.append(pid)
        else:
            used.add(k)
            pairs.append((pid, k, how))
    # leftovers: one renamed plan per bed count ("2A" -> "2 Bedroom, 2 Bathroom") when the sizes agree or one is unknown
    for beds in {scraped[x].get("beds") for x in unmatched}:
        sp = [x for x in unmatched if scraped[x].get("beds") == beds]
        lv = [k for k, lp in live_plans.items() if k not in used and num(lp.get("beds")) == beds
              and lp.get("availability") != NLA and not re.match(r"\s*(unit|apt\.?)\s*#?\d", lp.get("unit_label") or "", re.I)]
        if len(sp) == 1 and len(lv) == 1:
            a, b = scraped[sp[0]].get("sqft"), num(live_plans[lv[0]].get("sqft"))
            if not a or not b or abs(a - b) <= 0.1 * b:
                used.add(lv[0])
                unmatched.remove(sp[0])
                pairs.append((sp[0], lv[0], "only plan left with these beds"))
    for pid in unmatched:
        if scraped[pid].get("beds") is None and not scraped[pid].get("base_rent"):
            notes.append(f"not added (no beds, no rent): {scraped[pid]['unit_label']}")
            continue
        ops[pid] = scraped[pid]
    for pid, k, how in pairs:
        p = scraped[pid]
        lp, ch = live_plans[k], {}
        for f in ("base_rent", "sqft", "baths", "availability", "source_url"):
            if f in p and p[f] != lp.get(f):
                if (f == "availability" and p[f] == "Available" and lp.get(f)
                        and not re.search(r"sold out|no longer|wait ?list|unavailable|not available", str(lp[f]), re.I)
                        and p.get("base_rent") == num(lp.get("base_rent"))):
                    continue      # a bare "Available" never replaces a more specific live note (range, "2 left") at the same rent
                if f == "availability" and p[f] and str(lp.get(f) or "").startswith(p[f] + ";"):
                    continue      # same range, the live text also carries the special: keep it
                if f in ("baths", "sqft") and not p[f]:
                    continue      # 0 / blank is "unknown" in the feeds (acc_lightning baths 0): never written over a value
                if f == "sqft" and num(lp.get(f)) and p[f] < 0.6 * num(lp[f]):
                    notes.append(f"kept sqft {lp.get('unit_label')}: {lp[f]} (feed says {p[f]}, looks like one bedroom's share)")
                    continue
                if f == "baths" and num(lp.get(f)) and num(lp[f]) % 1 == 0.5 and abs(p[f] - num(lp[f])) == 0.5:
                    continue      # feeds round 2.5 baths down to 2; keep the half bath the marketing page shows
                if f == "base_rent" and num(lp.get(f)) and abs(p[f] - num(lp[f])) / num(lp[f]) > MAX_PRICE_JUMP:
                    notes.append(f"held price {lp.get('unit_label')}: ${lp[f]} -> ${p[f]} (over {int(MAX_PRICE_JUMP*100)}%)")
                    continue
                ch[f] = p[f]
        if p.get("layout_image_url") and p["layout_image_url"] != lp.get("layout_image_url"):
            ch["layout_image_url"] = p["layout_image_url"]
        if PER_PERSON in p["unit_label"] and PER_PERSON not in (lp.get("unit_label") or "") and not vacancy_list:
            ch["unit_label"] = f"{lp.get('unit_label')} {PER_PERSON}"
        if ch:
            ops[k] = ch
        if how != "id" and core(lp.get("unit_label")) != core(p["unit_label"]):
            notes.append(f"matched by {how}: live \"{lp.get('unit_label')}\" = scraped \"{p['unit_label']}\"")
    flips = [k for k, lp in live_plans.items() if k not in used and lp.get("availability") != NLA]
    if vacancy_list and flips:
        notes.append(f"vacancy list (one row per open unit): {len(flips)} plans not in it left as they are")
        flips = []
    live_priced = sum(1 for lp in live_plans.values() if num(lp.get("base_rent")))
    if live_priced >= 3 and not any(p.get("base_rent") for p in scraped.values()):
        return {}, notes + ["scrape has no prices but the site has; left as is"], "no_prices"
    unit_rows = [k for k in flips if re.match(r"\s*(unit|apt\.?)\s*#?\d", live_plans[k].get("unit_label") or "", re.I)]
    n_flip = len(flips) - len(unit_rows)        # one open unit that was rented is normal churn, not a sign of a bad scrape
    if n_flip and (n_flip > FLIP_CAP_ABS or n_flip > FLIP_CAP_FRAC * max(1, len(live_plans) - len(unit_rows))):
        hold_reason = "too_many_flips"
        notes.append(f"{len(flips)} of {len(live_plans)} live plans would become '{NLA}'; flips and adds held")
        ops = {k: v for k, v in ops.items() if k in live_plans}
    else:
        for k in flips:
            ops[k] = {"availability": NLA}
    if len(live_plans) + sum(1 for k in ops if k not in live_plans) > MAX_PLANS:
        notes.append(f"over {MAX_PLANS} plans: adds trimmed")
        room = MAX_PLANS - len(live_plans)
        adds = [k for k in ops if k not in live_plans][max(0, room):]
        for k in adds:
            ops.pop(k)
    rents = sorted((p["beds"], p["base_rent"]) for p in scraped.values() if p.get("beds") and p.get("base_rent"))
    if len({b for b, _ in rents}) >= 2 and PER_PERSON not in json.dumps(scraped) and not live_tagged:
        by = {}
        for b, r in rents:
            by.setdefault(b, []).append(r)
        meds = [statistics.median(v) for _, v in sorted(by.items())]
        if all(x > y for x, y in zip(meds, meds[1:])):
            notes.append("rent falls as beds rise but plans are not tagged per person: check the basis before approving")
    return ops, notes, hold_reason


def cmd_plan(a):
    rmr, d = campus_ids(a.campus)
    ids = json.loads((d / "publish" / "rmr_ids.json").read_text())
    units_f = Path(a.units).resolve() if a.units else sorted((d / "out").glob("units_20*.json"))[-1]
    units = json.loads(units_f.read_text())
    day = re.search(r"(\d{4}-\d{2}-\d{2})", units_f.name).group(1)
    rows, failed = {}, {}
    for u in units:
        rows.setdefault(u["property_objectID"], []).append(u)
        if u.get("name") == "(extraction failed)":
            failed[u["property_objectID"]] = u.get("availability") or "failed"
    photos_f = d / "out" / "photos.json"
    photos = json.loads(photos_f.read_text()) if photos_f.exists() and not a.no_photos else {}
    hand_f = d / "publish" / "plan_matches.json"
    hand = json.loads(hand_f.read_text()) if hand_f.exists() else {}
    run = HERE / "runs" / a.campus / day
    (run / "approvals").mkdir(parents=True, exist_ok=True)
    m = mcp()
    batches, review = [], [f"# {rmr} floor-plan and photo update from {units_f.name}", "",
                           "Dry run. Nothing was written. Approve per building (see README).", ""]
    hold = held(d)
    for oid, bid in sorted(ids.items()):
        if a.only and oid not in a.only.split(","):
            continue
        if oid in hold:
            review.append(f"- held, not published: {oid} ({hold[oid]})")
            continue
        if not bid or (oid not in rows and not (photos.get(oid) or {}).get("gallery")):
            continue
        g, merged = fetch_profile(m, rmr, bid)
        if merged:
            review.append(f"- skipped, merged building: {oid} (id {bid}): {merged[:300]}")
            continue
        prof = g.get("profile") or {}
        live = prof.get("floorPlans") or {}
        live_state = {"floorPlans": live, "gallery": prof.get("gallery") or [], "image": prof.get("image")}
        # photos: only fill an empty gallery / cover, never replace what is there (checked by eye first: review.md)
        pg = (photos.get(oid) or {}).get("gallery") or []
        photo_ch = {}
        if pg and not prof.get("gallery"):
            photo_ch["gallery"] = [{"src": x["src"], "title": x["title"][:200]} for x in pg[:8]]
        if pg and not prof.get("image"):
            photo_ch["image"] = photos[oid].get("cover") or pg[0]["src"]
        rows.setdefault(oid, [])
        tagged = sum(PER_PERSON in (lp.get("unit_label") or "") for lp in live.values()) > len(live) / 2
        live_cores = {core(clean_label(lp.get("unit_label"))) for lp in live.values()} | {core(k) for k in hand.get(oid) or {}}
        vac = sum(bool(ADDR_UNIT.search(clean_label(r.get("name")))) for r in rows[oid]) > len(rows[oid]) / 2
        ops, notes, hold_reason = building_ops(oid, live, scraped_plans(rows[oid], tagged, live_cores), failed.get(oid), vac,
                                               hand.get(oid)) \
            if rows[oid] else ({}, [], None)
        name = (g.get("building") or {}).get("name") or oid
        if ops or photo_ch:
            changes = dict(photo_ch, **({"floorPlans": ops} if ops else {}))
            srcs = sorted({p.get("source_url") for p in ops.values() if p and p.get("source_url")}) + \
                sorted({x["source_page"] for x in pg if (x.get("source_page") or "").startswith("https://")} if photo_ch else set())
            b = {"objectID": oid, "id": bid, "name": name, "changes": changes, "live_sha": sha(live_state),
                 "sourceUrls": srcs[:20] or [u for u in [re.sub(r"^http://", "https://", (rows[oid] or [{}])[0].get("source_url") or "")]
                                             if u.startswith("https://")]}   # the site takes https only (Gateway Villas 12-13)
            b["batch_sha256"] = sha({k: b[k] for k in ("id", "changes", "live_sha")})
            batches.append(b)
            (run / "approvals" / f"{oid}.TEMPLATE.json").write_text(json.dumps(
                {"objectID": oid, "batch_sha256": b["batch_sha256"], "approved_by": None, "approved_at": None}, indent=1))
        adds = [k for k in ops if k not in live]
        flips = [k for k, v in ops.items() if v == {"availability": NLA}]
        dups = [k for k, v in ops.items() if v is None]
        review.append(f"## {name} (`{oid}`, id {bid}): {len(adds)} add, {len(ops) - len(adds) - len(flips) - len(dups)} update, "
                      + (f"{len(dups)} duplicate removed, " if dups else "") + 
                      f"{len(flips)} no longer advertised" + (f" — HELD: {hold_reason}" if hold_reason else ""))
        for k in adds:
            p = ops[k]
            review.append(f"- **Add** {p['unit_label']}: {p.get('beds')} bd / {p.get('baths')} ba, {p.get('sqft')} sqft, "
                          f"${p.get('base_rent')}{', image' if p.get('layout_image_url') else ''}")
        for k, ch in ops.items():
            if ch is None:
                review.append(f"- **Remove duplicate** {live[k].get('unit_label')} (`{k}`)")
            elif k in live and ch != {"availability": NLA}:
                review.append(f"- **Update** {live[k].get('unit_label')}: " + ", ".join(
                    f"{f} {live[k].get(f)!r} -> {v!r}" for f, v in ch.items() if f != "layout_image_url")
                    + (" (image refreshed)" if "layout_image_url" in ch else ""))
        for k in flips:
            review.append(f"- **No longer advertised** {live[k].get('unit_label')}")
        if photo_ch:
            review.append(f"- **Photos** (site has none): cover + {len(photo_ch.get('gallery') or [])} gallery photos — "
                          "look at each before approving: " + ", ".join(x["src"] for x in pg[:8]))
        review += [f"- note: {n}" for n in notes] + [""]
        time.sleep(0.2)
    plan = {"campus": a.campus, "rmr_campus": rmr, "units": str(units_f.relative_to(ROOT)), "generated_at":
            dt.datetime.now().isoformat(timespec="seconds"), "dry_run": True, "batches": batches}
    (run / "plan.json").write_text(json.dumps(plan, indent=1))
    (run / "review.md").write_text("\n".join(review))
    print(f"{len(batches)} buildings with changes -> {run.relative_to(ROOT)}/review.md, plan.json")


# ------------------------------------------------------------------ 3. apply
def cmd_apply(a):
    if os.environ.get(CONFIRM_ENV[0]) != CONFIRM_ENV[1]:
        sys.exit(f"set {CONFIRM_ENV[0]}={CONFIRM_ENV[1]} after reading review.md")
    plan = json.loads(Path(a.plan).read_text())
    appr = json.loads(Path(a.approval).read_text())
    b = next((x for x in plan["batches"] if x["objectID"] == a.only), None)
    if not b:
        sys.exit(f"{a.only} has no batch in {a.plan}")
    if appr.get("objectID") != a.only or appr.get("batch_sha256") != b["batch_sha256"] or not appr.get("approved_by"):
        sys.exit("approval file does not match this building's batch (objectID, batch_sha256, approved_by)")
    m = mcp()
    g, merged = fetch_profile(m, plan["rmr_campus"], b["id"])
    if merged:
        sys.exit(f"{a.only}: building {b['id']} was merged, not applied: {merged[:300]}")
    prof = g.get("profile") or {}
    live = {"floorPlans": prof.get("floorPlans") or {}, "gallery": prof.get("gallery") or [], "image": prof.get("image")}
    if sha(live) != b["live_sha"]:
        sys.exit("the building's floor plans or photos changed since the plan was made: plan again")
    res = m.call("update_building", {
        "campus": plan["rmr_campus"], "id": b["id"], "expectedRevision": g["revision"],
        "reason": f"Floor plans from FML_rebuild refresh ({plan['units']}), reviewed and approved by {appr['approved_by']}",
        "sourceUrls": b["sourceUrls"], "changes": b["changes"]}, allow_write=True)
    log = Path(a.plan).parent / "applied.jsonl"
    with log.open("a") as f:
        f.write(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds"), "objectID": a.only, "id": b["id"],
                            "batch_sha256": b["batch_sha256"], "result": str(res)[:300]}) + "\n")
    print(f"applied {', '.join(b['changes'])} to {b['name']} (id {b['id']})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("map"); s.add_argument("campus")
    s = sub.add_parser("plan"); s.add_argument("campus"); s.add_argument("--units")
    s.add_argument("--only", help="comma-separated objectIDs (default: every mapped building)")
    s.add_argument("--no-photos", action="store_true", help="floor plans only")
    s = sub.add_parser("apply"); s.add_argument("campus"); s.add_argument("--plan", required=True)
    s.add_argument("--only", required=True); s.add_argument("--approval", required=True)
    a = ap.parse_args()
    {"map": cmd_map, "plan": cmd_plan, "apply": cmd_apply}[a.cmd](a)


if __name__ == "__main__":
    main()
