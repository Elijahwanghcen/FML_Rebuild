#!/usr/bin/env python3
"""One-shot ingest of headed-browser rescue floor-plan JSON into a dated snapshot.

Reads rescue files (already captured; this script does not scrape) and replaces
each property's units in a copy of the latest advertised_prices snapshot.
Prices come only from the rescue JSON. Empty Quarters inventories and the
college-house co-op marketing pages become not_publicly_listed stubs.

When a rescue records both a labeled base rent and a total monthly figure,
the total is preferred: price_basis is "total" and
total_price_with_mandatory_fees holds that figure (Greystar / Entrata
"Total Monthly Leasing Price", and Ion/Lark headline + required amenity fee).
A struck-through promo price (GrandMarc) is not a fee total — the current
advertised figure stays in base_rent, matching webflow_cms_floorplans.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "extractors"))
import http_extractors  # noqa: E402

CONFIG = HERE / "properties_config.json"
DEFAULT_SNAPSHOT = HERE / "output" / "advertised_prices_2026-09-29.json"
DEFAULT_OUT = HERE / "output" / "advertised_prices_2026-09-29.json"

UNIT_KEYS = [
    "unit_or_floorplan_label", "beds", "baths", "sqft", "base_rent",
    "total_price_with_mandatory_fees", "price_basis",
    "concessions_raw", "concessions_type", "concessions_value", "availability",
    "layout_image_url", "price_image_url", "concessions_image_url",
    "price_status",
]

# file -> (source_id, property_name, mode)
# property_name is the snapshot / properties_config name, not the rescue title.
# 2026-09-29: only the buildings that stayed bot-walled on the cloud scrape.
# GrandMarc, Waller, Troubadour, Ion, Lark, Noble, and Redpoint already landed.
RESCUES = [
    ("point_north_2026-09-29.json", "b2_07", "Point North", "split_total"),
    ("union_on_24th_2026-09-29.json", "b3_20", "Union on 24th", "split_total"),
    ("union_on_san_antonio_2026-09-29.json", "b3_21", "Union on San Antonio", "split_total"),
    ("twenty_two15_2026-09-29.json", "b3_19", "Twenty Two15", "split_total"),
    ("1883_cameron_2026-09-29.json", "src_28", "1883 at Cameron House", "split_total"),
    ("1883_montgomery_2026-09-29.json", "b4_18", "1883 at Montgomery House", "split_total"),
    ("high_point_preserve_2026-09-29.json", "b2_11", "High Point Preserve", "base_only"),
    ("hillside_creek_2026-09-29.json", "b2_14", "Hillside Creek", "split_total"),
    ("duval_villas_2026-09-29.json", "b2_21", "Duval Villas", "split_total"),
    ("aura_thirty2_2026-09-29.json", "b2_08", "Aura Thirty2", "split_total"),
    ("ballpark_east_2026-09-29.json", "b3_02", "Ballpark East (Collective on Riverside)", "base_only"),
    ("inspire_on_22nd_2026-09-29.json", "b3_33", "Inspire on 22nd", "base_only"),
    ("icon_at_austin_2026-09-29.json", "b4_16", "Icon at Austin", "unpriced"),
    ("quarters_grayson_2026-09-29.json", "src_02", "Quarters on Campus – Grayson", "empty"),
    ("quarters_nueces_2026-09-29.json", "src_03", "Quarters on Campus – Nueces", "empty"),
    ("quarters_karnes_2026-09-29.json", "src_04", "Quarters on Campus – Karnes House", "empty"),
    ("quarters_sterling_2026-09-29.json", "src_05", "Quarters on Campus – Sterling House", "empty"),
]


def to_num(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return int(f) if f.is_integer() else f
    s = str(value).strip().replace(",", "")
    if not s or s in {"—", "-", "N/A", "n/a"}:
        return None
    if re.fullmatch(r"studio", s, re.I):
        return 0
    try:
        f = float(s)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


def blank(value):
    if value is None:
        return True
    if isinstance(value, str) and value.strip() in {"", "—", "-", "–", "n/a", "N/A"}:
        return True
    return False


def clean_text(value):
    if blank(value):
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def concession_fields(raw):
    raw = clean_text(raw)
    if not raw:
        return None, None, None
    ctype, cval = http_extractors.parse_concession(raw)
    return raw, (ctype or None), to_num(cval) if cval not in ("", None) else None


def beds_of(value):
    if isinstance(value, str) and re.fullmatch(r"studio", value.strip(), re.I):
        return 0
    return to_num(value)


def offer_prices(obj):
    return {
        "base": to_num(obj.get("base_rent")),
        "total": to_num(obj.get("total_monthly")),
        "starting": to_num(obj.get("starting_rent")),
        "rent": to_num(obj.get("rent")),
    }


def has_price(prices):
    return any(prices[k] is not None for k in ("base", "total", "starting", "rent"))


def priced_variants(plan):
    out = []
    seen = set()
    for variant in plan.get("variants") or []:
        prices = offer_prices(variant)
        if not has_price(prices):
            continue
        key = (
            clean_text(variant.get("room_type")),
            prices["base"], prices["total"], prices["starting"], prices["rent"],
            clean_text(variant.get("availability")),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(variant)
    return out


def lease_label(term, dates):
    term = clean_text(term)
    dates = clean_text(dates)
    if term and ". " in term:
        term = term.split(". ", 1)[0]
    if term and len(term) > 140:
        term = term[:137].rstrip() + "..."
    if term and dates and dates not in term:
        return f"{term} ({dates})"
    return term or dates


def pretty_lease(lease):
    if not lease:
        return None
    if re.search(r"lease", lease, re.I):
        return lease
    return f"Lease term: {lease}"


def availability_text(avail, term, dates, priced):
    avail = clean_text(avail)
    if avail:
        avail = re.sub(r"sold[-\s]?out", "Sold Out", avail, flags=re.I)
    if avail and re.search(r"\bSold Out\b", avail):
        return "Sold Out"
    lease = pretty_lease(lease_label(term, dates))
    if avail and lease and lease not in avail:
        return f"{avail} — {lease}"
    if avail:
        return avail
    if lease:
        prefix = "Available" if priced else "See site"
        return f"{prefix} — {lease}"
    if priced:
        return "See site"
    return "plan advertised; no rate shown on site"


def unpriced_availability(plan):
    """Call-for-pricing / contact-for-rate cards: keep the status, do not invent a rent."""
    card = clean_text(plan.get("availability"))
    if card:
        card = re.sub(r"sold[-\s]?out", "Sold Out", card, flags=re.I)
    note = clean_text(plan.get("pricing_note")) or ""
    if re.search(r"call for pricing", note, re.I):
        phrase = "Call for Pricing"
    elif re.search(r"contact", note, re.I):
        phrase = "Contact us for rate"
    else:
        phrase = None
    if card and phrase and phrase.lower() not in card.lower():
        avail = f"{card} — {phrase}"
    else:
        avail = card or phrase
    term = clean_text(plan.get("lease_term"))
    # Lease essays on contact-for-rate cards are not a price. Keep the term, not the disclaimer.
    if term and ". " in term:
        term = term.split(". ", 1)[0]
    if term and " (" in term:
        term = term.split(" (", 1)[0]
    if re.search(r"\bSold Out\b", avail or ""):
        return "Sold Out"
    lease = pretty_lease(term)
    if avail and lease and lease not in avail:
        return f"{avail} — {lease}"
    return avail or lease or "plan advertised; no rate shown on site"


def label_for(name, room):
    name = clean_text(name) or "Floor plan"
    room = clean_text(room)
    if not room:
        return name
    if room.lower() in name.lower():
        return name
    return f"{name} ({room})"


def map_prices(mode, prices, specials):
    """Return base_rent, total, price_basis, price_status, concessions override."""
    base, total, starting, rent = (
        prices["base"], prices["total"], prices["starting"], prices["rent"])
    raw, ctype, cval = concession_fields(specials)

    if mode == "unpriced":
        return None, None, None, "not_publicly_listed", raw, ctype, cval

    if mode == "promo_current":
        # GrandMarc: total_monthly is the current card price; a higher base_rent
        # is the struck-through pre-promo figure, not a fee-inclusive total.
        current = total if total is not None else base
        struck = base if (base is not None and total is not None and base > total) else None
        if current is None:
            return None, None, None, "not_publicly_listed", raw, ctype, cval
        bits = []
        if raw and not re.search(r"struck-through", raw, re.I):
            bits.append(raw)
        if struck is not None:
            shown = f"{struck:,}" if isinstance(struck, int) else f"{struck:,.2f}"
            bits.append(f"was ${shown}")
            diff = struck - current
            ctype = "flat_discount"
            cval = int(diff) if float(diff).is_integer() else diff
            raw = "; ".join(bits) if bits else None
        return current, None, "base", "listed", raw, ctype, cval

    if mode == "installment":
        # Published per-installment rate stored in the rescue's total_monthly
        # field. It is the rate itself, not base-plus-mandatory-fees.
        amount = total if total is not None else (base if base is not None else (rent if rent is not None else starting))
        if amount is None:
            return None, None, None, "not_publicly_listed", raw, ctype, cval
        return amount, None, "base", "listed", raw, ctype, cval

    if mode == "base_only":
        amount = base if base is not None else (
            starting if starting is not None else (rent if rent is not None else total))
        if amount is None:
            return None, None, None, "not_publicly_listed", raw, ctype, cval
        return amount, None, "base", "listed", raw, ctype, cval

    # split_total: keep both numbers; prefer the total when it exists.
    if total is not None and base is not None:
        return base, total, "total", "listed", raw, ctype, cval
    if total is not None:
        return None, total, "total", "listed", raw, ctype, cval
    amount = base if base is not None else (starting if starting is not None else rent)
    if amount is not None:
        return amount, None, "base", "listed", raw, ctype, cval
    return None, None, None, "not_publicly_listed", raw, ctype, cval


def plan_name(plan):
    return clean_text(plan.get("floor_plan") or plan.get("name") or plan.get("code"))


def offers_for(plan):
    variants = priced_variants(plan)
    if variants:
        return variants
    return [None]


def specials_for(plan, variant, global_specials):
    for source in (variant, plan):
        if not source:
            continue
        text = clean_text(source.get("specials"))
        if text:
            return text
    return clean_text(global_specials)


def row_from(plan, variant, mode, global_specials):
    source = variant or plan
    prices = offer_prices(source)
    if variant is None:
        # Plan-level starting rent (High Point) lives on the plan, not a variant.
        prices = offer_prices(plan)
    name = plan_name(plan)
    room = clean_text((variant or {}).get("room_type") if variant else None)
    if room is None:
        room = clean_text(plan.get("room_type"))
        # A single restated variant should not duplicate the plan room type twice.
        if variant is None and len(plan.get("variants") or []) == 1:
            room = clean_text(plan["variants"][0].get("room_type")) or room
    specials = specials_for(plan, variant, global_specials)
    base, total, basis, status, raw, ctype, cval = map_prices(mode, prices, specials)
    priced = status == "listed"
    avail = clean_text((variant or {}).get("availability")) or clean_text(plan.get("availability"))
    term = clean_text((variant or {}).get("lease_term")) or clean_text(plan.get("lease_term"))
    dates = clean_text((variant or {}).get("lease_dates")) or clean_text(plan.get("lease_dates"))
    if mode == "unpriced":
        avail_out = unpriced_availability(plan if variant is None else {**plan, "availability": avail or plan.get("availability"), "lease_term": term})
    else:
        avail_out = availability_text(avail, term, dates, priced)
    label = label_for(name, room)
    # Unpriced plan with no priced variants: still show the plan's own room type
    # when the page labeled one (Icon/Noble usually have none).
    if variant is None and not priced_variants(plan):
        only_room = clean_text(plan.get("room_type"))
        if only_room:
            label = label_for(name, only_room)
        elif len(plan.get("variants") or []) == 1:
            label = label_for(name, clean_text(plan["variants"][0].get("room_type")))
    return {
        "unit_or_floorplan_label": label,
        "beds": beds_of(plan.get("beds")),
        "baths": to_num(plan.get("baths")),
        "sqft": to_num(plan.get("sqft")),
        "base_rent": base,
        "total_price_with_mandatory_fees": total,
        "price_basis": basis,
        "concessions_raw": raw,
        "concessions_type": ctype,
        "concessions_value": cval,
        "availability": avail_out,
        "layout_image_url": None,
        "price_image_url": None,
        "concessions_image_url": None,
        "price_status": status,
    }


def empty_stub(kind):
    if kind == "marketing":
        availability = "extractor status: no_rows"
    else:
        availability = "extractor status: no_rows"
    return {
        "unit_or_floorplan_label": "(extraction failed)",
        "beds": None,
        "baths": None,
        "sqft": None,
        "base_rent": None,
        "total_price_with_mandatory_fees": None,
        "price_basis": None,
        "concessions_raw": None,
        "concessions_type": None,
        "concessions_value": None,
        "availability": availability,
        "layout_image_url": None,
        "price_image_url": None,
        "concessions_image_url": None,
        "price_status": "not_publicly_listed",
    }


def plan_key(label):
    return re.sub(r"\s*\([^)]*\)\s*$", "", label or "").strip().lower()


def image_index(units):
    exact = {}
    by_plan = {}
    for unit in units:
        img = unit.get("layout_image_url")
        if not img:
            continue
        label = (unit.get("unit_or_floorplan_label") or "").strip().lower()
        exact.setdefault(label, img)
        by_plan.setdefault(plan_key(label), img)
    return exact, by_plan


def attach_images(rows, prior_units):
    """Reuse a prior layout image on an exact plan name, or when exactly one
    older label is that name plus a longer suffix. Does not copy prices."""
    exact, by_plan = image_index(prior_units)
    for row in rows:
        label = (row.get("unit_or_floorplan_label") or "").strip().lower()
        img = exact.get(label) or by_plan.get(plan_key(label))
        if not img:
            hits = [old_img for old, old_img in exact.items()
                    if old.startswith(label + " ") or old.startswith(label + "(")]
            if len(hits) == 1:
                img = hits[0]
        row["layout_image_url"] = img


def scraped_stamp(meta):
    raw = (meta or {}).get("scraped_at") or ""
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        dt = datetime.datetime.now(datetime.timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    day = dt.astimezone(datetime.timezone.utc).date()
    scraped_ts = int(datetime.datetime(day.year, day.month, day.day,
                                       tzinfo=datetime.timezone.utc).timestamp())
    scraped_at = dt.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")
    return scraped_at, scraped_ts


def units_from_rescue(data, mode):
    if mode in ("empty", "marketing"):
        return [empty_stub(mode)]
    meta = data.get("metadata") or {}
    plans = data.get("floor_plans") or data.get("plans") or []
    global_specials = meta.get("global_specials")
    rows = []
    for plan in plans:
        for variant in offers_for(plan):
            rows.append(row_from(plan, variant, mode, global_specials))
    if not rows:
        rows = [empty_stub("empty")]
    return rows


def ordered(row):
    return {key: row.get(key) for key in UNIT_KEYS}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rescues", required=True, type=Path,
                    help="directory of rescue JSON files (not committed)")
    ap.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    with CONFIG.open() as f:
        cfg = json.load(f)
    by_name = {p["property_name"]: p for p in cfg["properties"]}
    for _fn, sid, name, _mode in RESCUES:
        prop = by_name.get(name)
        if not prop:
            sys.exit(f"property {name!r} missing from properties_config.json")
        if prop["source_id"] != sid:
            sys.exit(f"{name}: config source_id {prop['source_id']} != map {sid}")

    snapshot = json.loads(args.snapshot.read_text())
    index = {rec["property_name"]: rec for rec in snapshot}
    report = []
    for filename, sid, name, mode in RESCUES:
        path = args.rescues / filename
        if not path.exists():
            sys.exit(f"missing rescue file {path}")
        data = json.loads(path.read_text())
        if name not in index:
            sys.exit(f"{name} not in snapshot {args.snapshot.name}")
        rec = index[name]
        rows = [ordered(r) for r in units_from_rescue(data, mode)]
        if mode not in ("empty", "marketing"):
            attach_images(rows, rec.get("units") or [])
        scraped_at, scraped_ts = scraped_stamp(data.get("metadata") or {})
        listed = sum(1 for r in rows if r["price_status"] == "listed")
        report.append({
            "source_id": sid,
            "property_name": name,
            "mode": mode,
            "file": filename,
            "prior_rows": len(rec.get("units") or []),
            "rows": len(rows),
            "listed": listed,
            "unpriced": len(rows) - listed,
            "images": sum(1 for r in rows if r.get("layout_image_url")),
        })
        rec["units"] = rows
        rec["scraped_at"] = scraped_at
        rec["scraped_ts"] = scraped_ts

    args.out.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {args.out}")
    print(f"{'source_id':<12} {'mode':<14} {'rows':>5} {'listed':>7} {'unpriced':>8}  property")
    for row in report:
        print(f"{row['source_id']:<12} {row['mode']:<14} {row['rows']:>5} {row['listed']:>7} "
              f"{row['unpriced']:>8}  {row['property_name']}  (was {row['prior_rows']} rows, "
              f"{row['images']} images carried)")


if __name__ == "__main__":
    main()
