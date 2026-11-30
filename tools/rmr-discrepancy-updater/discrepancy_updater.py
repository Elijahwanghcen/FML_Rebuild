#!/usr/bin/env python3
"""FML -> Rate My Rent discrepancy updater.

Compares a fresh FML scrape (Algolia-shaped unit records, e.g. master/algolia_units_*.json) with the live
Rate My Rent catalog (read through the RMR MCP server's read-only tools) and writes:
  * <out>/review.md   - human review file (Add / Remove / Update per building)
  * <out>/plan.json   - the exact MCP tool calls it WOULD make, with preconditions and a sha256

Policy (Elijah, 2026-10-30): plans no longer advertised are NOT removed; their availability is set to
"No longer advertised". Availability is normalized to Available / Limited / Sold Out / Waitlist /
No longer advertised (raw scrape text kept in review + log). Layout images that differ are refreshed,
never blanked. Writes go one building at a time.

DRY RUN IS THE DEFAULT. --apply is implemented but guarded; it needs ALL of:
  --apply --plan <plan.json> --only <ONE building id> --approval <approvals/<building>.json> whose
  batch_sha256 matches that building's batch, and env RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN.
The MCP key is read in-process from ~/.claude.json by mcp_client.py and is never printed or written.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, sys, time, unicodedata
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# ---------------------------------------------------------------- safety knobs
FLIP_CAP_ABS = 8             # more "No longer advertised" flips than this in one building -> hold its flips+Adds
FLIP_CAP_FRAC = 0.40         # ...or more than this share of its live plans
NLA = "No longer advertised"
AVAIL_SET = ("Available", "Limited", "Sold Out", "Waitlist", NLA)
MIN_SANE_RENT = 300          # a scraped rent under this is "suspicious" (daily/weekly/fee parse) -> held
MAX_PRICE_JUMP = 0.45        # |new-old|/old above this -> held as suspicious
MAX_EDITS_PER_CALL = 50      # update_listing schema maxItems
WRITE_PAUSE_S = 3.0          # pause between write calls (each one republishes the whole catalog)
MAX_WRITES_PER_RUN = 400     # hard stop for --apply
CONFIRM_ENV = ("RMR_APPLY_CONFIRM", "I_REVIEWED_THE_PLAN")

LOG = None
def log(*a):
    msg = " ".join(str(x) for x in a)
    line = f"[{dt.datetime.now().isoformat(timespec='seconds')}] {msg}"
    print(line)
    if LOG: LOG.write(line + "\n"); LOG.flush()

# ---------------------------------------------------------------- helpers
def norm(s):
    s = unicodedata.normalize("NFKC", str(s or "")).replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().casefold()

def core(s):
    s = norm(s); prev = None
    while prev != s:
        prev = s
        s = re.sub(r"\s*(\([^)]*\)|\[[^\]]*\])\s*$", "", s).strip()
    return s

def sfx_norm(s):
    """Suffix/name normalization for team-added vs scraped labels.
    '(Shared Bedroom) [Per Installment/Person]' == '(Shared)'; '(Private Double) (Shared Bedroom)' == '(Private Double)'."""
    t = norm(s)
    t = re.sub(r"\s*\[(?:per installment/person|per person|per installment|per bed|per bedroom)\]", "", t)
    t = re.sub(r"\(private double\)\s*\(shared bedroom\)", "(private double)", t)
    t = re.sub(r"\(shared bedroom\)", "(shared)", t)
    return re.sub(r"\s+", " ", t).strip()

def is_shared(label):
    """True for '-SHARED' plans (Villas on Rio's shared-room price, e.g. 'B2-SHARED'). A -SHARED plan must never be matched to a non-SHARED one."""
    return bool(re.search(r"-shared\b", sfx_norm(label)))

PLACEHOLDER_RE = re.compile(r"^\(.*\)$")
PLACEHOLDER_WORDS = re.compile(r"extraction failed|no public pricing|not found|no rows|no pricing|no listing|nothing found|pricing not", re.I)
def is_placeholder(r):
    """Scraper placeholder rows, e.g. '(no public pricing found)', '(Halstead Co-op not found on rates page)'."""
    lab = (r.get("unit_label") or "").strip()
    if PLACEHOLDER_WORDS.search(lab) and (PLACEHOLDER_RE.match(lab) or r.get("base_rent") is None): return True
    return False

# buildings whose scrape ids embed a sqft that drifts and which list each plan once per move-in date:
# match on the plan code (first token of the label) and ignore sqft; collapse duplicate move-in rows.
PLAN_CODE_BUILDINGS = {"regents-west-at-24th", "regents-west-at-26th"}
def plan_code(label):
    t = norm(label)
    t = re.split(r"\s+-\s+", t)[0]          # '0B - AFFORDABLE' -> '0b'
    return re.sub(r"\s+", "", t)

def num(v):
    if v is None or isinstance(v, bool): return None
    try: f = float(v)
    except (TypeError, ValueError): return None
    return int(round(f)) if abs(f - round(f)) < 0.005 else round(f, 2)

def money(v):
    v = num(v)
    if v is None: return "none"
    return f"${v:,}" if isinstance(v, int) else f"${v:,.2f}"

def avail_class(t):
    """Raw availability text -> one of AVAIL_SET, or None when the text doesn't say."""
    t = norm(t)
    if not t: return None
    if t == norm(NLA): return NLA
    if "waitlist" in t or "wait list" in t or "waiting list" in t: return "Waitlist"
    if re.search(r"sold ?out|\bleased\b|unavailable|no available|(^|\D)0 (units? )?available|not available|fully leased|no units|no upcoming vacanc|no active \w+ (vacancy|listing)", t): return "Sold Out"
    if "limited" in t or re.search(r"\bspots? left|(only|just) \d+ (units? )?(left|available)|\b[1-3] (units? )?left", t): return "Limited"
    if re.search(r"availab|advertised for lease|for lease|vacant|vacancy|move.?in|unit advertised|^\d+ units?\(s\)|^\d+ unit\(s\)", t): return "Available"
    return None

# ---------------------------------------------------------------- live state
def fetch_live(mcp, cache_dir, ids=None):
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    idx = mcp.call("search_listings", {"limit": 200})
    (cache_dir / "_search.json").write_text(json.dumps(idx, indent=1))
    edits = mcp.call("list_listing_edits", {"catalog": "floor_plans"})
    (cache_dir / "_edits_floor_plans.json").write_text(json.dumps(edits, indent=1))
    for b in idx["buildings"]:
        if ids and b["id"] not in ids: continue
        r = mcp.call("get_listing", {"id": b["id"]})
        plans = r.get("floor_plans") or []
        if len(plans) >= 100:  # get_listing caps at 100: union of filtered reads
            seen = {p["objectID"]: p for p in plans}
            for q in "abcdefghijklmnopqrstuvwxyz0123456789":
                for p in (mcp.call("get_listing", {"id": b["id"], "plans": q}).get("floor_plans") or []):
                    seen[p["objectID"]] = p
                time.sleep(0.25)
            r["floor_plans"] = list(seen.values()); r["_paged"] = True
        (cache_dir / f"{b['id']}.json").write_text(json.dumps(r, indent=1))
        time.sleep(0.2)
    log("live state saved to", cache_dir)

def load_live(cache_dir):
    cache_dir = Path(cache_dir)
    idx = json.loads((cache_dir / "_search.json").read_text())
    edits = json.loads((cache_dir / "_edits_floor_plans.json").read_text()).get("edits", [])
    out = {}
    for b in idx["buildings"]:
        f = cache_dir / f"{b['id']}.json"
        if not f.exists(): continue
        d = json.loads(f.read_text())
        d["_search"] = b
        out[b["id"]] = d
    return idx, edits, out

# ---------------------------------------------------------------- planning
def match(live_plans, scraped, bid=None):
    """Pair live plans with scraped rows. Passes, in order:
    0. plan code, ignoring sqft (Regents West only)
    1. price points: when a name+sqft appears more than once on a side (Rambler lists a plan once per price),
       pair exact price first, then equal-sized leftovers by price order; the rest stay unmatched (flip / add)
    2. objectID
    3. exact name, name ignoring '·'/'Standard', suffix-normalized name ('(Shared Bedroom) [Per Installment/Person]' == '(Shared)'),
       name core + beds + sqft
    4. beds + sqft + price (renamed units: Texan Pearl, Preservation Square)
    A -SHARED plan is never paired with a non-SHARED one by any pass (an objectID collision like live 'B1-SHARED' vs scraped 'B1 (Shared)' is refused)."""
    L = {p["objectID"]: p for p in live_plans}
    pairs, used_l, used_s = [], set(), set()
    def take(lp, si, how):
        pairs.append((lp, scraped[si], how)); used_l.add(lp["objectID"]); used_s.add(si)
    def shared_ok(lp, si): return is_shared(lp.get("unit_label")) == is_shared(scraped[si].get("unit_label"))
    # 0. plan code
    if bid in PLAN_CODE_BUILDINGS:
        lk, sk = defaultdict(list), defaultdict(list)
        for p in sorted(live_plans, key=lambda p: (len(p["objectID"]), p["objectID"])): lk[plan_code(p.get("unit_label"))].append(p)
        for i, s_ in enumerate(scraped): sk[plan_code(s_.get("unit_label"))].append(i)
        for k, ls in lk.items():
            ss = sk.get(k) or []
            if k and len(ss) == 1 and ls and ls[0]["objectID"] not in used_l:
                take(ls[0], ss[0], "plan-code (sqft ignored)")
    # 1. price points
    def gkey(x): return (sfx_norm(x.get("unit_label")), num(x.get("sqft")))
    gl, gs = defaultdict(list), defaultdict(list)
    for p in live_plans:
        if p["objectID"] not in used_l: gl[gkey(p)].append(p)
    for i, s_ in enumerate(scraped):
        if i not in used_s: gs[gkey(s_)].append(i)
    blocked_l, blocked_s = set(), set()
    for k in set(gl) & set(gs):
        if len(gl[k]) == 1 and len(gs[k]) == 1: continue
        ls, ss = list(gl[k]), list(gs[k])
        blocked_l |= {p["objectID"] for p in ls}; blocked_s |= set(ss)
        ids_ = {p["objectID"] for p in ls}
        # team-restored '-2'/'-3' copies of another live plan in this group are duplicates, not extra price points: they follow
        # their original (build_plan notes them as live duplicates and never flips them)
        ls = [p for p in ls if not any(p["objectID"].startswith(o + "-") and re.fullmatch(r"\d{1,2}", p["objectID"][len(o) + 1:] or "x") for o in ids_)]
        for lp in list(ls):                                   # exact price (None == None)
            for si in ss:
                if num(lp.get("base_rent")) == num(scraped[si].get("base_rent")):
                    take(lp, si, "price-point (exact price)"); ls.remove(lp); ss.remove(si); break
        if ls and ss and len(ls) == len(ss):                  # equal leftovers: pair by price order
            ls.sort(key=lambda p: (num(p.get("base_rent")) is None, num(p.get("base_rent")) or 0))
            ss.sort(key=lambda i: (num(scraped[i].get("base_rent")) is None, num(scraped[i].get("base_rent")) or 0))
            for lp, si in zip(ls, ss): take(lp, si, "price-point (by price order)")
    # 2. objectID (not for plans inside a multi-price group)
    for i, s_ in enumerate(scraped):
        if i in used_s or i in blocked_s: continue
        lp = L.get(s_["objectID"])
        if lp and lp["objectID"] not in used_l and lp["objectID"] not in blocked_l and shared_ok(lp, i): take(lp, i, "objectID")
    # 3. names
    def loose(x):   # "1x1 Style 1 · Standard" == "1x1 Style 1"; "Studio · SMART" == "Studio SMART"
        t = sfx_norm(x.get("unit_label")).replace("·", " ")
        t = re.sub(r"\s+", " ", t).strip()
        return re.sub(r"\s+standard$", "", t)
    def core2(x): return (core(sfx_norm(x.get("unit_label"))), num(x.get("beds")), num(x.get("sqft")))
    def unitkey(x):   # "S1 — UNIT 3338" / " — Unit 313" / "2 Bed / 2 Bath — Unit 313": same unit number (unique on both sides)
        m_ = re.search(r"\bunit\s*#?\s*([a-z]?\d+[a-z]?)\b", norm(x.get("unit_label")))
        return (m_.group(1),) if m_ else None
    def bsp(x):
        sq, pr = num(x.get("sqft")), num(x.get("base_rent"))
        return (num(x.get("beds")), sq, pr, is_shared(x.get("unit_label"))) if sq and pr is not None else None
    for keyf, how in ((lambda x: norm(x.get("unit_label")), "label"),
                      (lambda x: sfx_norm(x.get("unit_label")), "label (suffix-normalized)"),
                      (loose, "label-ignoring-·/Standard"), (core2, "core-label+beds+sqft"),
                      (unitkey, "unit number"), (bsp, "beds+sqft+price")):
        lk, sk = defaultdict(list), defaultdict(list)
        for p in live_plans:
            if p["objectID"] not in used_l and p["objectID"] not in blocked_l: lk[keyf(p)].append(p)
        for i, s_ in enumerate(scraped):
            if i not in used_s and i not in blocked_s: sk[keyf(s_)].append(i)
        for k, ls in lk.items():
            ss = sk.get(k) or []
            if len(ls) == 1 and len(ss) == 1 and k not in ("", ("", None, None), None) and shared_ok(ls[0], ss[0]):
                take(ls[0], ss[0], how)
    return pairs, [p for p in live_plans if p["objectID"] not in used_l], [s for i, s in enumerate(scraped) if i not in used_s]

def build_plan(scrape_path, live_dir, failed, scrape_date, refresh_images=True):
    rows = json.loads(Path(scrape_path).read_text())
    idx, edits, live = load_live(live_dir)
    removed_by_team = {e["id"]: e for e in edits if e["action"] == "remove"}
    added_by_team = {e["id"] for e in edits if e["action"] == "set"}
    by_b = defaultdict(list)
    for r in rows: by_b[r["property_objectID"]].append(r)
    # collapse exact duplicate objectIDs in the scrape (keep the first priced one)
    for b, rs in by_b.items():
        seen = {}
        for r in rs:
            if r["objectID"] not in seen or (seen[r["objectID"]].get("base_rent") is None and r.get("base_rent") is not None):
                seen[r["objectID"]] = r
        by_b[b] = list(seen.values())

    report = {"buildings": [], "held": [], "left": [], "scrape_only_buildings": [], "price_held": [], "partial": [], "counts": Counter()}
    for bid, L in sorted(live.items(), key=lambda kv: kv[1]["building"].get("canonical_name", kv[0]).casefold()):
        name = L["building"].get("canonical_name") or bid
        live_plans = L.get("floor_plans") or []
        raw_rows = by_b.get(bid, [])
        scraped = [s for s in raw_rows if not is_placeholder(s)]
        n_placeholder = len(raw_rows) - len(scraped)
        if bid in failed or not scraped:
            if bid in failed: why = failed[bid]
            elif n_placeholder: why = f"the scraper returned only placeholder rows ({'; '.join(sorted({(r.get('unit_label') or '')[:60] for r in raw_rows}))})"
            else: why = "no usable rows in this scrape"
            report["left"].append({"id": bid, "name": name, "why": why + "; live plans left as they are (no hides, no adds, no Removes)",
                                   "placeholder": bool(n_placeholder and bid not in failed)})
            report["counts"]["buildings_left"] += 1
            continue
        live_priced = sum(1 for p_ in live_plans if num(p_.get("base_rent")) is not None)
        if live_priced >= 3 and not any(num(r.get("base_rent")) is not None for r in scraped):
            report["left"].append({"id": bid, "name": name, "degraded": True,
                "why": f"scrape looks degraded: {len(scraped)} rows but none has a price (live has {live_priced} priced plans) — usually a bot wall or a page-layout change; live plans left as they are (no hides, no adds, no Removes)"})
            report["counts"]["buildings_left"] += 1; report["counts"]["buildings_degraded"] += 1
            continue
        ops = {"update": [], "add": [], "nla": [], "revert": []}
        notes = []
        # collapse exact duplicate scrape rows (the site lists a plan once per move-in date: same name, size, price, availability, image)
        _seen, _uniq = {}, []
        for r in sorted(scraped, key=lambda r: (len(r["objectID"]), r["objectID"])):
            k = (sfx_norm(r.get("unit_label")), num(r.get("beds")), num(r.get("baths")), num(r.get("sqft")), num(r.get("base_rent")),
                 avail_class(r.get("availability")) or r.get("availability"), r.get("layout_image_url"))
            if k in _seen: continue
            _seen[k] = r; _uniq.append(r)
        if len(_uniq) < len(scraped):
            report["counts"]["scrape_duplicate_rows_collapsed"] += len(scraped) - len(_uniq)
            notes.append(f"{len(scraped) - len(_uniq)} duplicate scrape row(s) collapsed (identical name/size/price/availability, listed once per move-in date)")
        scraped = _uniq
        if n_placeholder: notes.append(f"{n_placeholder} scraper placeholder row(s) ignored (never turned into Adds or hides)")
        if bid in PLAN_CODE_BUILDINGS:     # one row per plan code: the site lists a plan once per move-in date
            def _yr(r): return max([int(y) for y in re.findall(r"20\d\d", r.get("availability") or "")] or [0])
            def _pref(r): return (_yr(r), bool(r.get("layout_image_url")), avail_class(r.get("availability")) in ("Available", "Limited"), num(r.get("base_rent")) or 0)
            best, order = {}, []
            for r in scraped:
                k = plan_code(r.get("unit_label"))
                if k not in best: best[k] = r; order.append(k)
                elif _pref(r) > _pref(best[k]): best[k] = r
            if len(order) < len(scraped): notes.append(f"scrape lists {len(scraped)} rows for {len(order)} plan codes (one per move-in date); collapsed to one row per code, preferring the latest (2027-28) term")
            scraped = [best[k] for k in order]
        pairs, live_only, scrape_only = match(live_plans, scraped, bid)
        for lp, s, how in pairs:
            ch, why, flags = {}, [], []
            old, new = num(lp.get("base_rent")), num(s.get("base_rent"))
            if new is None and num(s.get("total_price_with_mandatory_fees")) is not None and old is None:
                flags.append(f"scrape only has a total-with-fees price ({money(s['total_price_with_mandatory_fees'])}); not entered")
            if new is not None and new != old:
                if new < MIN_SANE_RENT or (old and abs(new - old) / old > MAX_PRICE_JUMP):
                    flags.append(f"HELD price {money(old)} → {money(new)} (looks wrong: under ${MIN_SANE_RENT} or a >{int(MAX_PRICE_JUMP*100)}% jump)")
                else:
                    ch["base_rent"] = new; why.append(f"price {money(old)} → {money(new)}")
            elif new is None and old is not None:
                flags.append(f"scrape shows no price; kept live {money(old)}")
            for f in ("beds", "baths", "sqft"):
                o, n = num(lp.get(f)), num(s.get(f))
                if n is None or n == o: continue
                if f == "sqft" and n == 0: continue                 # extractor writes 0 for 'unknown' sqft
                if f == "baths" and n == 0 and o: continue      # extractor writes 0 for 'unknown' baths
                if f == "beds" and n == 0 and o and "studio" not in norm(s.get("unit_label")): continue
                ch[f] = n; why.append(f"{f} {o if o is not None else 'none'} → {n}")
            oa, na = (lp.get("availability") or "").strip(), (s.get("availability") or "").strip()
            cls_n = avail_class(na)
            if cls_n is None:
                report["counts"]["availability_unclear_kept"] += 1
                if na: flags.append(f"availability text \"{na}\" doesn't say available/sold out; kept live \"{oa or 'none'}\"")
            elif cls_n != oa:
                ch["availability"] = cls_n
                why.append(f"availability \"{oa or 'none'}\" → {cls_n} (site says \"{na}\")")
                report["counts"]["avail_" + ("relabel_only" if avail_class(oa) == cls_n else "status_change")] += 1
            oi, ni = lp.get("layout_image_url"), s.get("layout_image_url")
            if ni and ni.startswith("https://") and ni != oi and (not oi or refresh_images):
                ch["layout_image_url"] = ni; why.append("layout image " + ("added" if not oi else "replaced"))
            elif ni and oi and ni != oi:
                report["counts"]["image_differs_skipped"] += 1
            for k in ch: report["counts"]["field_" + k] += 1
            if ch:
                ops["update"].append({"id": lp["objectID"], "label": lp.get("unit_label"), "scrape_label": s.get("unit_label"),
                                      "match": how, "changes": ch, "expect": {k: lp.get(k) for k in ch}, "why": why,
                                      "flags": flags, "source_url": s.get("source_url")})
            elif flags:
                notes.append(f"{lp.get('unit_label')}: " + "; ".join(flags))
            for fl_ in flags:
                if fl_.startswith("HELD price"): report["price_held"].append(f"{name}: {lp.get('unit_label')} — {fl_}")
        seen_rev = set()
        def revert_target(s_):
            """The team-removed record this scraped plan brings back (None if it was never removed)."""
            if s_["objectID"] in removed_by_team: return s_["objectID"]
            live_ids_ = {p_["objectID"] for p_ in live_plans}
            if s_["objectID"] not in live_ids_:     # the removed record may be the '-2'/'-3' copy of this plan
                for n_ in (2, 3, 4):
                    if f"{s_['objectID']}-{n_}" in removed_by_team and f"{s_['objectID']}-{n_}" not in live_ids_: return f"{s_['objectID']}-{n_}"
            if bid in PLAN_CODE_BUILDINGS:   # ids embed a drifting sqft / -N copy suffix: find the removed record by plan code
                cs = re.sub(r"[^a-z0-9]+", "-", plan_code(s_.get("unit_label"))).strip("-")
                rx = re.compile(r"^" + re.escape(bid) + "__" + re.escape(cs) + r"-\d+(-\d+)?$")
                cand = sorted((i for i in removed_by_team if rx.match(i)), key=lambda i: (len(i), i))
                live_ids = {p_["objectID"] for p_ in live_plans}
                cand = [i for i in cand if i not in live_ids]
                return cand[0] if cand else None
            return None
        for s in scrape_only:
            tgt = revert_target(s)
            if tgt:
                if tgt in seen_rev: continue
                seen_rev.add(tgt)
                follow, rflags = {}, []
                r_ = num(s.get("base_rent"))
                if r_ is not None and r_ >= MIN_SANE_RENT: follow["base_rent"] = r_
                elif r_ is not None: rflags.append(f"rent {money(r_)} looks wrong; not set")
                for f in ("beds", "baths", "sqft"):
                    v = num(s.get(f))
                    if v is not None and not (f == "baths" and v == 0): follow[f] = v
                if s.get("unit_label"): follow["unit_label"] = s["unit_label"]
                ac = avail_class(s.get("availability"))
                if ac: follow["availability"] = ac
                elif s.get("availability"): rflags.append(f"availability text \"{s['availability']}\" doesn't say; left as restored")
                if (s.get("layout_image_url") or "").startswith("https://"): follow["layout_image_url"] = s["layout_image_url"]
                if s.get("source_url"): follow["source_url"] = s["source_url"]
                rm_e = removed_by_team[tgt]
                ops["revert"].append({"id": tgt, "label": s.get("unit_label"), "follow_up": follow, "flags": rflags,
                                      "raw_availability": s.get("availability"), "source_url": s.get("source_url"),
                                      "removed_by": rm_e.get("by"), "removed_at": rm_e.get("at"), "removed_reason": rm_e.get("reason")})
                continue
            rec = {"objectID": s["objectID"], "property_objectID": bid, "unit_label": s.get("unit_label"),
                   "base_rent": num(s.get("base_rent")), "beds": num(s.get("beds")),
                   "baths": num(s.get("baths")) or None, "sqft": num(s.get("sqft")), "availability": avail_class(s.get("availability"))}
            flags = []
            if rec["base_rent"] is None and not rec["sqft"] and rec["availability"] == "Sold Out":
                notes.append(f"not added: \"{s.get('unit_label')}\" has no price, no size and the site says \"{s.get('availability')}\" (placeholder, nothing to show)")
                report["counts"]["adds_skipped_placeholder"] += 1
                continue
            if rec["base_rent"] is not None and rec["base_rent"] < MIN_SANE_RENT:
                flags.append(f"rent {money(rec['base_rent'])} looks wrong; entered blank"); rec["base_rent"] = None
            follow = {}
            if (s.get("layout_image_url") or "").startswith("https://"): follow["layout_image_url"] = s["layout_image_url"]
            if s.get("source_url"): follow["source_url"] = s["source_url"]
            if s.get("availability") and rec["availability"] is None:
                flags.append(f"availability text \"{s['availability']}\" doesn't say; left blank")
            ops["add"].append({"record": rec, "follow_up": follow, "flags": flags, "source_url": s.get("source_url"),
                               "raw_availability": s.get("availability")})
        sig = lambda x: (sfx_norm(x.get("unit_label")), num(x.get("sqft")), num(x.get("base_rent")), num(x.get("beds")))
        # a team copy that only adds a trailing "(Shared Bedroom) [Per Installment/Person]" to an existing plan's name (Dobie Twenty21)
        sig_unshared = lambda x: (re.sub(r"\s*\(shared\)$", "", sfx_norm(x.get("unit_label"))), num(x.get("sqft")), num(x.get("base_rent")), num(x.get("beds")))
        matched_sigs = {sig(lp_) for lp_, _, _ in pairs}
        matched_base_sigs = {sig(lp_) for lp_, _, _ in pairs if not re.search(r"\(shared\)$", sfx_norm(lp_.get("unit_label")))}
        for lp in live_only:   # policy: never remove; mark "No longer advertised"
            if (lp.get("availability") or "").strip() == NLA:
                report["counts"]["already_nla"] += 1; continue
            dup_of = lambda lp_: any(lp_["objectID"].startswith(m["objectID"] + "-") and re.fullmatch(r"\d{1,2}", lp_["objectID"][len(m["objectID"]) + 1:] or "x") for m, _, _ in pairs)
            if sig(lp) in matched_sigs or dup_of(lp) or (re.search(r"\(shared\)$", sfx_norm(lp.get('unit_label'))) and sig_unshared(lp) in matched_base_sigs):   # an identical live copy of a plan that did match (team-added duplicate): don't flip it, flag it
                notes.append(f"live duplicate left untouched: \"{lp.get('unit_label')}\" (`{lp['objectID'].split('__', 1)[-1]}`) is an identical copy of a plan that matched the scrape; "
                             "it can't be flipped (the site still lists the plan) and policy is never to remove. Removing it needs Elijah's explicit OK.")
                report["counts"]["live_duplicates_noted"] += 1; continue
            ops["nla"].append({"id": lp["objectID"], "label": lp.get("unit_label"), "base_rent": lp.get("base_rent"),
                               "availability": lp.get("availability"), "team_added": lp["objectID"] in added_by_team})
        if n_placeholder and (ops["nla"] or ops["add"] or ops["revert"]):
            # the scraper returned a placeholder row for this building: its data is partial, so never hide or add on the strength of it
            report["partial"].append({"id": bid, "name": name, "flips": len(ops["nla"]), "adds": len(ops["add"]), "reverts": len(ops["revert"]),
                "why": f"the scraper also returned {n_placeholder} placeholder row(s) (e.g. \"(no public pricing found)\"), so its data is partial; {len(ops['nla'])} hide(s), {len(ops['add'])} add(s) and {len(ops['revert'])} bring-back(s) were NOT proposed; plain updates to plans that matched are still planned"})
            notes.append(f"{len(ops['nla'])} hide(s) / {len(ops['add'])} add(s) / {len(ops['revert'])} bring-back(s) suppressed because the scraper returned a placeholder row for this building")
            report["counts"]["suppressed_partial"] += len(ops["nla"]) + len(ops["add"]) + len(ops["revert"])
            ops["nla"], ops["add"], ops["revert"] = [], [], []
        held = None
        n_rm = len(ops["nla"])
        if n_rm and (n_rm > FLIP_CAP_ABS or n_rm > FLIP_CAP_FRAC * max(1, len(live_plans))):
            held = f"{n_rm} of {len(live_plans)} live plans would flip to \"No longer advertised\", over the cap ({FLIP_CAP_ABS} or {int(FLIP_CAP_FRAC*100)}%); its flips and Adds are held for a manual look (Updates still planned)"
            report["held"].append({"id": bid, "name": name, "why": held, "adds": ops["add"], "nla": ops["nla"], "reverts": ops["revert"],
                                   "updates": len(ops["update"]), "live_plans": len(live_plans), "scraped": len(scraped), "kind": "flip-cap"})
            report["counts"]["held_add"] += len(ops["add"]); report["counts"]["held_nla"] += len(ops["nla"]); report["counts"]["held_revert"] += len(ops["revert"])
            ops["add"], ops["nla"], ops["revert"] = [], [], []
        if L.get("_paged") or (L["_search"].get("plans") or 0) > len(live_plans):
            notes.append(f"live plan list may be incomplete ({len(live_plans)} read vs {L['_search'].get('plans')} counted); every Add is re-checked by id before writing")
        if any(ops.values()) or notes or held:
            report["buildings"].append({"id": bid, "name": name, "ops": ops, "notes": notes, "held": held,
                                        "live_plans": len(live_plans), "scraped": len(scraped)})
        for k in ops: report["counts"][k] += len(ops[k])
        report["counts"]["matched_" + "pairs"] += len(pairs)
        for _, _, how in pairs: report["counts"]["match_" + how] += 1
    for bid, rs in by_b.items():
        if bid not in live:
            report["scrape_only_buildings"].append({"id": bid, "name": rs[0].get("canonical_name"), "plans": len(rs)})
    report["counts"]["live_buildings"] = len(live); report["counts"]["scrape_rows"] = len(rows)
    return report

def to_batches(report, scrape_date):
    """One batch per building: Adds first, then update_listing calls (<=50 edits each) carrying the
    field updates, the Adds' images/source links, and the "No longer advertised" flips."""
    tag = f"FML discrepancy updater, scrape {scrape_date}"
    batches = []
    for b in report["buildings"]:
        bid, calls = b["id"], []
        for r in b["ops"]["revert"]:
            calls.append({"op_id": f"revert:{r['id']}", "building": bid, "tool": "revert_listing_edit",
                          "arguments": {"catalog": "floor_plans", "id": r["id"],
                                        "reason": f"{tag}: plan is advertised again on {r.get('source_url') or 'the property site'}; restoring the team's earlier removal (Elijah approved bringing these back)"},
                          "precondition": {"absent": r["id"]}})
        for a in b["ops"]["add"]:
            rec = {k: v for k, v in a["record"].items() if v is not None}
            calls.append({"op_id": f"add:{rec['objectID']}", "building": bid, "tool": "add_listing_record",
                          "arguments": {"catalog": "floor_plans", "record": rec,
                                        "reason": f"{tag}: plan advertised on {a.get('source_url') or 'the property site'}, not on RMR"},
                          "precondition": {"absent": rec["objectID"]}})
        edits, expect = [], {}
        for u in b["ops"]["update"]:
            edits.append({"catalog": "floor_plans", "id": u["id"], "changes": u["changes"]}); expect[u["id"]] = u["expect"]
        for r in b["ops"]["nla"]:
            edits.append({"catalog": "floor_plans", "id": r["id"], "changes": {"availability": NLA}})
            expect[r["id"]] = {"availability": r["availability"]}
        for r in b["ops"]["revert"]:
            if r["follow_up"]:
                edits.append({"catalog": "floor_plans", "id": r["id"], "changes": r["follow_up"]})
        for a in b["ops"]["add"]:
            if a["follow_up"]:
                edits.append({"catalog": "floor_plans", "id": a["record"]["objectID"], "changes": a["follow_up"]})
        for i in range(0, len(edits), MAX_EDITS_PER_CALL):
            chunk = edits[i:i + MAX_EDITS_PER_CALL]
            calls.append({"op_id": f"update:{bid}:{i // MAX_EDITS_PER_CALL}", "building": bid, "tool": "update_listing",
                          "arguments": {"edits": chunk, "reason": f"{tag}: prices/availability/layout images from the property site ({b['name']})"},
                          "precondition": {"expect": {e["id"]: expect[e["id"]] for e in chunk if e["id"] in expect}}})
        if calls:
            batches.append({"building": bid, "name": b["name"], "calls": calls,
                            "batch_sha256": hashlib.sha256(json.dumps(calls, sort_keys=True).encode()).hexdigest(),
                            "held_building": bool(b["held"]),
                            "summary": {"revert": len(b["ops"]["revert"]), "add": len(b["ops"]["add"]), "update": len(b["ops"]["update"]), "no_longer_advertised": len(b["ops"]["nla"]),
                                        "image_refresh": sum(1 for u in b["ops"]["update"] if "layout_image_url" in u["changes"]),
                                        "image_with_add_or_revert": sum(1 for a in b["ops"]["add"] if a["follow_up"].get("layout_image_url")) + sum(1 for r in b["ops"]["revert"] if r["follow_up"].get("layout_image_url")),
                                        "price_changes": sum(1 for u in b["ops"]["update"] if "base_rent" in u["changes"]),
                                        "availability_changes": sum(1 for u in b["ops"]["update"] if "availability" in u["changes"])}})
    return batches

# ---------------------------------------------------------------- markdown
def write_md(report, batches, path, scrape_path, scrape_date, live_note):
    c = report["counts"]; L = []
    calls = [x for bt in batches for x in bt["calls"]]
    n_upd_calls = sum(1 for x in calls if x["tool"] == "update_listing")
    L += [f"# Rate My Rent discrepancy update — DRY RUN — scrape {scrape_date}", "",
          f"Scrape: `{scrape_path}` ({c['scrape_rows']} rows). Live: {live_note} ({c['live_buildings']} buildings, read-only MCP `search_listings` / `get_listing` / `list_listing_edits`).", "",
          f"**Bring back** {c['revert']} (revert of earlier team removals; restores the record). **Add** {c['add']}. **Update** {c['update']} plans. **No longer advertised** {c['nla']} plans. Nothing is removed. Held for a manual look: {c['held_add']} Adds and {c['held_nla']} flips in {len(report['held'])} buildings. Buildings left as-is: {c['buildings_left']}.", "",
          f"Updates by field: price {c['field_base_rent']}, availability {c['field_availability']} ({c['avail_status_change']} real status changes, {c['avail_relabel_only']} relabels to the fixed set), layout image {c['field_layout_image_url']}, beds {c['field_beds']}, baths {c['field_baths']}, sqft {c['field_sqft']}.", "",
          f"Matched plans: {c['matched_pairs']} (" + ", ".join(f"{k[6:]} {v}" for k, v in sorted(c.items()) if k.startswith("match_")) + f"). Availability text that doesn't say either way (live value kept): {c['availability_unclear_kept']}. Already \"No longer advertised\": {c['already_nla']}. Held reverts: {c['held_revert']}. Live duplicates noted but left alone: {c['live_duplicates_noted']}. Adds skipped as priceless placeholders: {c['adds_skipped_placeholder']}.", "",
          f"Writes go one building at a time: **{len(batches)} building batches, {len(calls)} MCP write calls** ({sum(1 for x in calls if x['tool']=='revert_listing_edit')} revert_listing_edit, {sum(1 for x in calls if x['tool']=='add_listing_record')} add_listing_record, {n_upd_calls} update_listing). Each call republishes the whole catalog. Nothing has been written.", "",
          f"Availability is one of {', '.join(AVAIL_SET)}; the site's own words are shown in quotes. Rules: a building that failed the scrape is left alone; a price is never replaced by a blank and an image never blanked; a rent under "
          f"${MIN_SANE_RENT} or a jump over {int(MAX_PRICE_JUMP*100)}% is held; more than {FLIP_CAP_ABS} flips to \"No longer advertised\" (or {int(FLIP_CAP_FRAC*100)}% of a building's plans) holds that building's flips and Adds.", ""]
    notes_f = Path(path).with_name("review_notes.md")      # optional hand-written heads-up block for the reviewer
    if notes_f.exists(): L += [notes_f.read_text().rstrip(), ""]
    L += ["## Totals per building", "",
          "| Building | Updates | Adds | No longer advertised | Bring back | Image refreshes | Status |", "|---|---|---|---|---|---|---|"]
    tot = Counter()
    for b in report["buildings"]:
        o = b["ops"]; bt = next((x for x in batches if x["building"] == b["id"]), None)
        sm = bt["summary"] if bt else {}
        imgs = sm.get("image_refresh", 0) + sm.get("image_with_add_or_revert", 0)
        st = "HELD" if b["held"] else "ok"
        if not (len(o["update"]) or len(o["add"]) or len(o["nla"]) or len(o["revert"]) or b["held"]): continue
        L.append(f"| {b['name']} | {len(o['update'])} | {len(o['add'])} | {len(o['nla'])} | {len(o['revert'])} | {imgs} | {st} |")
        for k, v in (("u", len(o["update"])), ("a", len(o["add"])), ("n", len(o["nla"])), ("r", len(o["revert"])), ("i", imgs)): tot[k] += v
    L += [f"| **Grand total (planned)** | **{tot['u']}** | **{tot['a']}** | **{tot['n']}** | **{tot['r']}** | **{tot['i']}** | |", "",
          "Held buildings' own flips/Adds/bring-backs are not in this table (they are listed in held-buildings.md); their plain Updates are planned but the batch is marked held and refuses to apply without an explicit override.", ""]
    for b in report["buildings"]:
        o = b["ops"]
        if not any(o.values()) and not b["notes"] and not b["held"]: continue
        bt = next((x for x in batches if x["building"] == b["id"]), None)
        L += [f"## {b['name']} ({b['id']})", "", f"Live plans {b['live_plans']}, scraped {b['scraped']}. " +
              (f"Batch: {len(bt['calls'])} write calls, approval hash `{bt['batch_sha256'][:12]}`." if bt else "No writes."), ""]
        if b["held"]: L += [f"> Held: {b['held']}.", ""]
        if o["add"]:
            L += ["### Add", ""]
            for a in o["add"]:
                r = a["record"]
                bits = [f"**Add** — {r['unit_label']}.", f"Id: `{r['objectID']}`.",
                        f"Beds {r['beds']}, baths {r['baths']}, sqft {r['sqft']}.", f"Rent: {money(r['base_rent'])}."]
                if r.get("availability"): bits.append(f"Availability: {r['availability']} (site says \"{a.get('raw_availability')}\").")
                if a["follow_up"].get("layout_image_url"): bits.append("Layout image: yes.")
                if a.get("source_url"): bits.append(f"Property page: {a['source_url']}.")
                bits += [f + "." for f in a["flags"]]
                L.append("- " + " ".join(bits))
            L.append("")
        if o["revert"]:
            L += ["### Bring back (revert the team's earlier removal)", "",
                  "revert_listing_edit restores the hidden record with the changes it had before it was removed; the follow-up update below then sets it to what the site shows now.", ""]
            for r in o["revert"]:
                ch = r["follow_up"]
                t = (f"- **Bring back** — {r['label']}. Id: `{r['id']}` (removed {r.get('removed_at','')[:10]} by {r.get('removed_by')}: \"{(r.get('removed_reason') or '')[:90]}\"). Then set: " +
                     ", ".join(f"{k} {money(v) if k=='base_rent' else v}" for k, v in ch.items() if k not in ('layout_image_url','source_url')) +
                     (", layout image" if "layout_image_url" in ch else "") + f". Site says \"{r.get('raw_availability')}\". Source: {r.get('source_url')}.")
                if r["flags"]: t += " Note: " + "; ".join(r["flags"]) + "."
                L.append(t)
            L.append("")
        if o["nla"]:
            L += ["### No longer advertised", ""]
            for r in o["nla"]:
                L.append(f"- **No longer advertised** — {r['label']}. Id: `{r['id']}`. Live price {money(r['base_rent'])}, availability \"{r['availability'] or 'none'}\" → No longer advertised.")
            L.append("")
        if o["update"]:
            L += ["### Update", ""]
            for u in o["update"]:
                t = f"- **Update** — {u['label']}. Id: `{u['id']}`. " + "; ".join(u["why"]) + "."
                if u["match"] != "objectID": t += f" Matched by {u['match']} to scraped \"{u['scrape_label']}\"."
                if u["flags"]: t += " " + " ".join(f + "." for f in u["flags"])
                if u.get("source_url"): t += f" Property page: {u['source_url']}."
                L.append(t)
            L.append("")
        if b["notes"]:
            L += ["### Notes", ""] + [f"- {n}" for n in b["notes"]] + [""]
    if report["held"]:
        L += ["## Held for a manual look", ""]
        for h in report["held"]:
            L.append(f"- {h['name']} ({h['id']}): {h['why']}. Adds: " + ("; ".join(a['record']['unit_label'] for a in h['adds']) or "none") +
                     ". Would flip: " + ("; ".join(r['label'] or r['id'] for r in h['nla']) or "none") + ".")
        L.append("")
    L += ["## Left as-is", ""] + [f"- {x['name']} ({x['id']}): {x['why']}." for x in report["left"]] + [""]
    if report["scrape_only_buildings"]:
        L += ["## In the scrape but not on Rate My Rent", ""] + [f"- {x['name']} (`{x['id']}`), {x['plans']} plans. Building adds go through the add-building flow, not this updater." for x in report["scrape_only_buildings"]] + [""]
    Path(path).write_text("\n".join(L), encoding="utf-8")

def write_held_md(report, batches, path, scrape_date, recs):
    L = [f"# Held buildings — scrape {scrape_date}", "",
         "Nothing here has been written to Rate My Rent. A building is held when more than "
         f"{FLIP_CAP_ABS} of its plans, or more than {int(FLIP_CAP_FRAC*100)}% of them, would flip to \"No longer advertised\". "
         "A held building's flips, Adds and bring-backs are not planned at all; its plain Updates are in plan.json but the batch is flagged `held_building` and will not apply without `override_held: true` in its approval file.", ""]
    if not report["held"]: L += ["**No building is held in this run.**", ""]
    for i, h in enumerate(report["held"], 1):
        L += [f"## {i}. {h['name']} (`{h['id']}`)", "", f"- **Why held:** {h['why']}.",
              f"- Live plans {h['live_plans']}, scraped (usable) {h['scraped']}. Held: {len(h['nla'])} flips, {len(h['adds'])} Adds, {len(h['reverts'])} bring-backs. Updates planned but gated: {h['updates']}."]
        if h["nla"]:
            L.append("- **Would flip:** " + "; ".join(f"{r['label']} ({money(r['base_rent'])}, live \"{r['availability'] or 'none'}\")" for r in h["nla"][:12]) + (f"; … +{len(h['nla'])-12} more" if len(h["nla"]) > 12 else ""))
        if h["adds"]:
            L.append("- **Would add:** " + "; ".join(f"{a['record']['unit_label']} ({money(a['record']['base_rent'])})" for a in h["adds"][:12]) + (f"; … +{len(h['adds'])-12} more" if len(h["adds"]) > 12 else ""))
        if h["reverts"]:
            L.append("- **Would bring back:** " + "; ".join(f"{r['label']}" for r in h["reverts"][:12]) + (f"; … +{len(h['reverts'])-12} more" if len(h["reverts"]) > 12 else ""))
        L += [f"- **Recommendation:** {recs.get(h['id']) or h.get('auto_rec') or 'Review the flips against the property site before approving.'}", ""]
    ph = [x for x in report["left"] if x.get("placeholder")]
    fl = [x for x in report["left"] if not x.get("placeholder")]
    L += ["## Left as-is (not held, but not touched)", "",
          "These buildings get no hides and no adds in this run, so live stays exactly as it is.", ""]
    for x in ph + fl: L.append(f"- {x['name']} (`{x['id']}`): {x['why']}.")
    L.append("")
    if report.get("partial"):
        L += ["## Partly left alone (scraper returned a placeholder row)", ""]
        for x in report["partial"]: L.append(f"- {x['name']} (`{x['id']}`): {x['why']}.")
        L.append("")
    if report.get("price_held"):
        L += ["## Individual price changes held (building itself not held)", ""]
        for x in report["price_held"]: L.append(f"- {x}")
        L.append("")
    extra = Path(path).with_name("held_extra.md")     # optional hand-written appendix (e.g. status of earlier holds)
    if extra.exists(): L += ["", extra.read_text()]
    Path(path).write_text("\n".join(L), encoding="utf-8")

# ---------------------------------------------------------------- apply (guarded)
def apply(plan_path, approval_path, building):
    plan = json.loads(Path(plan_path).read_text())
    bt = next((b for b in plan["batches"] if b["building"] == building), None)
    if not bt: sys.exit(f"no batch for {building} in this plan")
    sha = hashlib.sha256(json.dumps(bt["calls"], sort_keys=True).encode()).hexdigest()
    if sha != bt.get("batch_sha256"): sys.exit("this building's calls were edited after the plan was made; regenerate it")
    appr = json.loads(Path(approval_path).read_text())
    if appr.get("building") != building or appr.get("batch_sha256") != sha: sys.exit("approval is not for this building's batch")
    if bt.get("held_building") and not appr.get("override_held"): sys.exit("this building is HELD by a safety guard; its approval file must say override_held: true after Elijah decides")
    if not appr.get("approved_by") or not appr.get("approved_at"): sys.exit("approval needs approved_by and approved_at")
    if os.environ.get(CONFIRM_ENV[0]) != CONFIRM_ENV[1]: sys.exit(f"set {CONFIRM_ENV[0]}={CONFIRM_ENV[1]} to apply")
    allowed = set(appr.get("op_ids") or [c["op_id"] for c in bt["calls"]])
    from mcp_client import MCP
    mcp = MCP(); mcp.init()
    applied = Path(plan_path).with_name("applied.jsonl")
    done = set()
    if applied.exists():
        for line in applied.read_text().splitlines():
            j = json.loads(line)
            if j.get("ok"): done.add(j["op_id"])
    n = 0
    for c in bt["calls"]:
        if c["op_id"] not in allowed or c["op_id"] in done: continue
        if n >= MAX_WRITES_PER_RUN: log("write cap reached; stopping"); break
        cur = {p["objectID"]: p for p in (mcp.call("get_listing", {"id": building}).get("floor_plans") or [])}
        pre = c["precondition"]; drift = None
        if "absent" in pre:
            hit = mcp.call("get_listing", {"id": building, "plans": pre["absent"].split("__", 1)[-1]}).get("floor_plans") or []
            if any(p["objectID"] == pre["absent"] for p in hit): drift = "record already exists"
        for rid, exp in (pre.get("expect") or {}).items():
            if rid not in cur:   # get_listing shows at most 100 plans; look the record up by its slug
                for p in (mcp.call("get_listing", {"id": building, "plans": rid.split("__", 1)[-1]}).get("floor_plans") or []):
                    if p["objectID"] == rid: cur[rid] = p
            if rid not in cur: drift = f"{rid} not found live"; break
            if any(cur[rid].get(k) != v for k, v in exp.items()): drift = f"{rid} changed since the plan was made"; break
        rec = {"op_id": c["op_id"], "building": building, "tool": c["tool"], "at": dt.datetime.now().isoformat(timespec="seconds")}
        if drift:
            rec.update(ok=False, skipped=drift); log("SKIP", c["op_id"], drift)
        else:
            try:
                res = mcp.call(c["tool"], c["arguments"], allow_write=True)
                rec.update(ok=True, result=res if isinstance(res, (dict, list, str)) else str(res)); log("OK", c["op_id"])
            except Exception as e:
                rec.update(ok=False, error=str(e)[:500]); log("ERROR", c["op_id"], str(e)[:200])
                with applied.open("a") as f: f.write(json.dumps(rec) + "\n")
                sys.exit("stopping at the first write error (writes are never retried automatically)")
            n += 1; time.sleep(WRITE_PAUSE_S)
        with applied.open("a") as f: f.write(json.dumps(rec) + "\n")
    log("apply finished for", building, ":", n, "writes")

# ---------------------------------------------------------------- main
def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("--scrape", help="Algolia-shaped unit records JSON (master/algolia_units_*.json)")
    ap.add_argument("--scrape-date", default=dt.date.today().isoformat())
    ap.add_argument("--run-log", help="scraper run_log.txt; buildings whose last attempt FAILED are left as-is")
    ap.add_argument("--live-dir", default=str(HERE / "live"))
    ap.add_argument("--refresh-live", action="store_true", help="re-read live state through MCP read tools first")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-refresh-images", action="store_true", help="only fill missing layout images")
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--plan"); ap.add_argument("--approval")
    ap.add_argument("--only", help="--apply: the ONE building id to write")
    a = ap.parse_args()
    out = Path(a.out or HERE / "runs" / a.scrape_date); out.mkdir(parents=True, exist_ok=True)
    LOG = (out / "updater.log").open("a")
    if a.apply:
        if not (a.plan and a.approval and a.only): sys.exit("--apply needs --plan, --only <one building id> and --approval")
        return apply(a.plan, a.approval, a.only)
    if a.refresh_live:
        from mcp_client import MCP
        m = MCP(); m.init(); fetch_live(m, a.live_dir)
    failed = {}
    if a.run_log:
        rows = json.loads(Path(a.scrape).read_text())
        name2id = {norm(r.get("canonical_name")): r["property_objectID"] for r in rows}
        _, _, live = load_live(a.live_dir)
        for bid, d in live.items(): name2id.setdefault(norm(d["building"].get("canonical_name")), bid)
        last = {}
        for line in Path(a.run_log).read_text().splitlines():
            m = re.search(r"\] scraping (.+?) \[", line)
            if m: last[norm(m.group(1))] = ("pending", "")      # new attempt starts
            m = re.search(r"FAILED: (.+?): (.*)$", line)
            if m: last[norm(m.group(1))] = ("failed", m.group(2))
            m = re.search(r"wrote \d+ rows for (.+?)\s*$", line)
            # a failed attempt still writes a placeholder row; only a clean attempt counts as ok
            if m and last.get(norm(m.group(1)), ("",))[0] != "failed": last[norm(m.group(1))] = ("ok", "")
        for n, (st, why) in last.items():
            if st == "failed" and n in name2id: failed[name2id[n]] = f"scrape failed ({why})"
    basis = Path(a.live_dir, "_BASIS.txt")
    live_note = (f"`{a.live_dir}` — {basis.read_text().strip()}" if basis.exists() else None) or f"`{a.live_dir}` read {dt.datetime.fromtimestamp(Path(a.live_dir, '_search.json').stat().st_mtime):%Y-%m-%d %I:%M %p} CT"
    rep = build_plan(a.scrape, a.live_dir, failed, a.scrape_date, refresh_images=not a.no_refresh_images)
    batches = to_batches(rep, a.scrape_date)
    plan = {"generated_at": dt.datetime.now().isoformat(timespec="seconds"), "scrape": a.scrape, "scrape_date": a.scrape_date,
            "dry_run": True, "counts": dict(rep["counts"]), "batches": batches,
            "held": rep["held"], "left_as_is": rep["left"], "price_held": rep["price_held"], "partial": rep["partial"],
            "per_building": {bt["building"]: bt["summary"] for bt in batches}, "scrape_only_buildings": rep["scrape_only_buildings"]}
    (out / "plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    ad = out / "approvals"; ad.mkdir(exist_ok=True)
    for old in ad.glob("*.TEMPLATE.json"): old.unlink()
    for bt in batches:
        (ad / f"{bt['building']}.TEMPLATE.json").write_text(json.dumps({"building": bt["building"], "batch_sha256": bt["batch_sha256"],
            "approved_by": "", "approved_at": "", "op_ids": None,
            "_note": "copy to <building>.json and fill approved_by/approved_at only after Elijah approves this building in review.md; op_ids null = all"}, indent=1))
    write_md(rep, batches, out / "review.md", a.scrape, a.scrape_date, live_note)
    recs_f = out / "held_recommendations.json"
    write_held_md(rep, batches, out / "held-buildings.md", a.scrape_date, json.loads(recs_f.read_text()) if recs_f.exists() else {})
    # raw availability text -> normalized value, kept in the log and next to review.md
    from collections import Counter as _C
    rows = json.loads(Path(a.scrape).read_text())
    m = _C((r.get("availability") or "", avail_class(r.get("availability")) or "(unclear: live value kept)") for r in rows)
    lines = ["# Availability normalization (scrape " + a.scrape_date + ")", "", "| Site text | Normalized | Plans |", "|---|---|---|"]
    for (raw, cls), n in sorted(m.items(), key=lambda x: -x[1]):
        lines.append(f"| {raw or '(blank)'} | {cls} | {n} |"); log("AVAIL", repr(raw), "->", cls, n)
    (out / "availability_map.md").write_text("\n".join(lines) + "\n")
    log("DRY RUN", json.dumps(dict(rep["counts"])), "batches", len(batches), "calls", sum(len(b["calls"]) for b in batches), "->", out)

if __name__ == "__main__":
    main()
