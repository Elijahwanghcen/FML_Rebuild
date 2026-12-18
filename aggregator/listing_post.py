"""FML_Data row post-processing for locked sources.

Mirrors austin_leases_units/scraper/run.py: clean_labels dedupe, the failure stub,
and the decision to keep explicit unlisted placeholders such as
`(no public pricing on site)`. Those placeholders start with "(" and Rebuild's
discovery filter used to drop them.
"""
import os
import re
from pathlib import Path

from common import ROOT

LABEL_TAIL_RE = re.compile(
    r"\s+(?:Studio,|\d+\s*Beds?,|\d+\s*Bed\b|Call for Pricing|\d+\s*Space Option).*$",
    re.I,
)

# Production refresh must not re-parse a build machine's saved HTML.
SAVED_HTML_BACKENDS = {"text_plan_list"}

# Checkouts on Elijah's Mac store absolute paths. The same file in this repo is
# data/<campus>/... A Linux run rewrites the prefix instead of treating the path
# as missing and falling through to a plain HTTP fetch (RentCafe answers that with 403).
MAC_REPO_PREFIXES = (
    "/Users/elijahwangchen/FML_rebuild/",
    "/Users/elijahwangchen/FML_Rebuild/",
    "/Users/elijahwangchen/fml-migration/FML_Rebuild/",
    "/Users/elijahwangchen/fml-migration/FML_rebuild/",
)

# Checked-in Chrome captures (rescue_from_page.py input). Raw snapshots under
# data/<campus>/raw/ stay banned: they are a build machine's HTML, not a capture
# that travels with the repo.
_CHROME_PAGE_REL = re.compile(r"data/[^/]+/chrome_pages/[^/]+\.html\Z")


def resolve_repo_file(path):
    """Absolute Mac checkout path -> this checkout. Repo-relative paths join ROOT.
    Any other absolute path is left alone."""
    raw = str(path or "")
    norm = raw.replace("\\", "/")
    for prefix in MAC_REPO_PREFIXES:
        if norm.startswith(prefix):
            return str(ROOT / norm[len(prefix):])
    if os.path.isabs(raw):
        return raw
    return str(ROOT / raw)


def _chrome_page_rel(path):
    norm = str(path or "").replace("\\", "/")
    for prefix in MAC_REPO_PREFIXES:
        if norm.startswith(prefix):
            return norm[len(prefix):]
    if norm.startswith("/"):
        try:
            return Path(norm).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return norm
    return norm.lstrip("/")


def is_checked_in_chrome_page(path):
    """True for data/<campus>/chrome_pages/<file>.html, including a Mac absolute form of that path."""
    return bool(_CHROME_PAGE_REL.fullmatch(_chrome_page_rel(path)))


def clean_dedupe_rows(rows):
    """params.clean_labels: Entrata white-label pages render each plan in
    several overlapping layouts. Cut the glued card text and merge copies."""
    merged, order = {}, []
    for r in rows:
        raw = r.get("unit_or_floorplan_label") or ""
        label = LABEL_TAIL_RE.sub("", raw).strip() or raw
        m_b = re.search(r"(\d+)\s*Beds?\b", raw, re.I)
        m_ba = re.search(r"(\d+(?:\.\d+)?)\s*Baths?\b", raw, re.I)
        beds = r.get("beds")
        if beds in (None, ""):
            beds = 0 if re.search(r"\bStudio\b", raw, re.I) else (m_b.group(1) if m_b else "")
        baths = r.get("baths")
        if baths in (None, "") and m_ba:
            baths = m_ba.group(1)
        new = dict(r, unit_or_floorplan_label=label, beds=beds, baths=baths)
        key = label.casefold()
        if key not in merged:
            merged[key] = new
            order.append(key)
            continue
        cur = merged[key]
        for k, v in new.items():
            if cur.get(k) in (None, "") and v not in (None, ""):
                cur[k] = v
    return [merged[k] for k in order]


def saved_html_banned(prop):
    """True when a production run would be reading a frozen HTML snapshot.

    A checked-in chrome_pages capture is the Linux-portable form of a Chrome save
    (rescue_from_page.py). It is not the gitignored raw HTML a Mac path used to
    point at, so a config whose html_files are only those captures still runs.
    """
    if prop.get("backend") in SAVED_HTML_BACKENDS:
        return True
    files = (prop.get("params") or {}).get("html_files") or []
    if not files:
        return False
    return not all(is_checked_in_chrome_page(f) for f in files)


def is_explicit_placeholder(row):
    label = (row.get("unit_or_floorplan_label") or "").strip()
    return label.startswith("(") and row.get("price_status") == "not_publicly_listed"


def keep_row(row):
    """Discovery filter: drop blank labels. Keep explicit unlisted placeholders."""
    label = (row.get("unit_or_floorplan_label") or "").strip()
    if not label:
        return False
    if label.startswith("(") and not is_explicit_placeholder(row):
        return False
    return True


def failure_stub(status):
    return dict(
        unit_or_floorplan_label="(extraction failed)",
        beds="", baths="", sqft="", base_rent="",
        total_price_with_mandatory_fees="", price_basis="",
        concessions_raw="", concessions_type="", concessions_value="",
        availability=f"extractor status: {status}",
        layout_image_url="", price_image_url="", concessions_image_url="",
        price_status="not_publicly_listed",
    )


# Offer ribbons some pages print before the plan name, on a second copy of the card (Icon at Austin, Entrata,
# 2026-12-13: "Waived App and Admin Fees 4x3" next to "4x3", "Specials Available 5x5 Style 1" next to "5x5 Style 1").
BANNER_HEAD_RE = re.compile(
    r"^(?:(?:waived\s+)?app(?:lication)?\s+(?:and|&)\s+admin(?:istrative)?\s+fees?(?:\s+waived)?|specials?\s+available"
    r"|special\s+offer|limited[- ]time\s+(?:offer|special)|move[- ]in\s+special)\s*[:\-\u2013|!]?\s+", re.I)


def strip_banner_heads(rows):
    """Cut an offer ribbon off the front of a plan name; a ribboned copy of a plan already listed is merged into it
    (blank fields filled), never kept as a plan of its own."""
    out, by_label = [], {}
    for r in rows:
        raw = r.get("unit_or_floorplan_label") or ""
        label = BANNER_HEAD_RE.sub("", raw).strip() or raw
        key = label.casefold()
        if key in by_label:
            cur = by_label[key]
            for k, v in r.items():
                if k != "unit_or_floorplan_label" and cur.get(k) in (None, "") and v not in (None, ""):
                    cur[k] = v
            continue
        new = dict(r, unit_or_floorplan_label=label) if label != raw else r
        by_label[key] = new
        out.append(new)
    return out


# Some SightMap feeds name a floor plan with a JSON blob: '{"name":"Park Row 1","provider_id":"1047528"} — UNIT 204'
# (Ohio State 2026-12-14: Tribeca, The Sutton, One at the Peninsula). Opt-in per pin: params.unwrap_json_labels.
JSON_LABEL_RE = re.compile(r'^\{"name":"((?:[^"\\]|\\.)*)"[^{}]*\}')


def unwrap_json_labels(rows):
    out = []
    for r in rows:
        raw = r.get("unit_or_floorplan_label") or ""
        m = JSON_LABEL_RE.match(raw)
        out.append(dict(r, unit_or_floorplan_label=(m.group(1).replace('\\"', '"') + raw[m.end():]).strip()) if m else r)
    return out


def apply_row_policy(rows, params, status="ok"):
    """offer ribbons off plan names, clean_labels, then the same failure stub run.py writes.
    Opt-in per pin (no effect unless the pin sets them): params.unwrap_json_labels; params.unpriced_label; params.label_keep, a regex a row's
    label must match (a community feed that lists every sister building's plans: Jeffrey Park, GVX SightMaps)."""
    params = params or {}
    if rows and params.get("unwrap_json_labels"):
        rows = unwrap_json_labels(rows)
    if rows and params.get("label_keep"):
        rows = [r for r in rows if re.search(params["label_keep"], r.get("unit_or_floorplan_label") or "", re.I)]
    if rows and any(BANNER_HEAD_RE.match(r.get("unit_or_floorplan_label") or "") for r in rows):
        rows = strip_banner_heads(rows)
    if rows and params.get("clean_labels"):
        rows = clean_dedupe_rows(rows)
    if rows and params.get("unpriced_label"):
        # opt-in (2026-12-14): a site that publishes plans but no rents ("Call for pricing"); rows with no base or total
        # rent carry the pin's words as price_label, which convert() keeps. Placeholder labels "(...)" are left alone.
        rows = [dict(r, price_label=params["unpriced_label"])
                if r.get("base_rent") in (None, "") and r.get("total_price_with_mandatory_fees") in (None, "")
                and not (r.get("unit_or_floorplan_label") or "").startswith("(") and not r.get("price_label") else r
                for r in rows]
    if not rows and status == "ok" and params.get("empty_ok"):
        return [], True                  # a brokerage list with nothing for rent at this community today (FIU condos 2026-12-16): no rows, not a failure
    if status != "ok" or not rows:
        return [failure_stub(status if status != "ok" else "no rows")], False
    return rows, True
