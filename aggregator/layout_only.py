"""Layout-only reader for sites that publish floor plans but no rents (2026-12-14, QUEUED_AFTER_RUNS 1b).

Wilson Place (OSU) shows 12 named plans with images under bed/bath tabs and no price anywhere; text_plan_live read the
tab headings only and stored 3 generic "2 bed / 2 bath" rows with no names and no images. This backend emits one row per
named plan with its layout image, beds/baths/sqft when the page shows them, price null and
price_label "Call for pricing" (or the site's own words). New backend name only: no existing adapter changes, detect()
never proposes it. Registered into http_extractors.EXTRACTORS when listing_adapters is imported (last lines there).

| backend | site type | where the data is |
|---|---|---|
| plan_gallery | any page that shows plan images without prices: WordPress galleries under bed/bath tabs (TheGem), Webflow / | the plan <img> (file name or alt names the plan), the text printed after it (name, beds, baths, sqft), |
|              | Duda / Squarespace / apts247 cards, Elementor/JetEngine portfolios | the tab heading it sits under, or the plan-name line in the page text |

params (all optional except one of img_regex / alt_regex):
  urls           pages to read (default [url]); rows from every page, first copy of a plan name wins
  render         read the headless-rendered page (shared Chrome) instead of plain HTTP; "auto" = HTTP, render when no
                 plan image matched
  img_regex      regex on the image URL's file name (URL-decoded, '+' -> ' '); selects plan images. Named groups
                 name / beds / baths / sqft are used when present
  url_regex      used instead of img_regex: regex on the whole image URL (apts247 '/floorplans/')
  alt_regex      same on the alt (or title) text; an image is picked when either regex matches ("both": true needs both)
  exclude_regex  drop images whose file name or alt matches
  full_size      "link": use the parent <a href> when it is an image (TheGem "-thegem-gallery-fullwidth");
                 or an attribute name on the <img> / parent <a> (e.g. "data-full-image-url")
  img_sub        [pattern, replacement] applied to the final image URL
  name_from      "regex" (default when a name group exists) | "text_after" | "text_before" | "beds"
  name_map       {raw name (casefolded): shown name}
  name_prefix    text put before every name ("Norwich " -> "Norwich 1.1")
  facts_from     where beds/baths/sqft come from when the regex gave none, tried in order;
                 default ["text_after", "name_line", "section", "alt"]
  plan_facts     {plan name: {beds, baths, sqft}} read by a person from the plan image (facts_from "plan_facts"), for
                 sites that print them only inside the image (The King)
  text_lines     lines of text read after (or before) an image (default 8)
  dedupe         "name" (default) | "image" | "name+image"
  price_label    default "Call for pricing"
  availability   default "floor plans published without prices"
  min_rows       fewer rows than this -> [] (the failure stub shows it), default 1

pdf_plan_links (third pass 2026-12-14): one PDF per plan linked from a manager page (jskilken.com); rows carry beds /
baths / sqft OCR'd from the PDF and the PDF's URL in availability, no layout_image_url (no image file is online).
"""
import os
import re
from urllib.parse import unquote, urljoin

import lxml.html

import http_extractors as HX

WORDN = {"studio": "0", "efficiency": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
         "seven": "7", "eight": "8"}
NUM = r"(studio|efficiency|\d+(?:\.\d)?|one|two|three|four|five|six|seven|eight)"
BEDS_RX = re.compile(NUM + r"\s*[-\s]?(?:bed(?:room)?s?|br|bd)\b", re.I)
STUDIO_RX = re.compile(r"\b(studio|efficiency)\b", re.I)
BATHS_RX = re.compile(NUM + r"\s*[-\s]?(?:bath(?:room)?s?|ba)\b", re.I)
SQFT_RX = re.compile(r"([\d,]{3,6})(?:\s*\+/-)?(?:\s*[-–]\s*[\d,]{3,6})?\s*(?:sq\.?\s*ft\.?|sqft|sf\b|square\s*f(?:ee|oo)t|ft²)", re.I)
PRICE_RX = re.compile(r"\$\s?([\d,]{3,6})(?:\.\d\d)?")
JUNK_LINE = re.compile(r"^(view|details|select|apply|button|tour|schedule|contact|call|notify|check|learn|more|floor ?plans?|"
                       r"available|availability|beds?|baths?|sq\.?\s*ft|sqft|rent|deposit|price|unit|@@IMG|\(img:|\*|•)", re.I)
MARK = "@@IMG{}@@"


def _n(x):
    if x is None:
        return ""
    x = x.strip().lower()
    return WORDN.get(x, x)


def _facts(text):
    """beds, baths, sqft printed in a piece of text ('2 Bed | 2 Bath | 850 Sq. Ft.', 'One Bedroom, One Bath, 602 sq. ft.')."""
    t = text or ""
    b = BEDS_RX.search(t)
    beds = _n(b.group(1)) if b else ("0" if STUDIO_RX.search(t) else "")
    ba = BATHS_RX.search(t)
    sq = SQFT_RX.search(t)
    return beds, _n(ba.group(1)) if ba else "", sq.group(1).replace(",", "") if sq else ""


def _header_values(lines):
    """apts247 'fancyFloorplans' cards print a header row then a value row: Beds / Baths / SQFT / Rent ... / 1 / 1.5 / 1500."""
    heads = []
    for i, l in enumerate(lines):
        k = l.strip().lower().rstrip(":")
        if k in ("beds", "bed", "bedrooms", "baths", "bath", "bathrooms", "sqft", "sq ft", "sq. ft.", "square feet", "rent",
                 "deposit", "available", "price"):
            heads.append(k)
            continue
        if heads:
            vals = lines[i:i + len(heads)]
            got = dict(zip(heads, vals))
            beds = next((v for k, v in got.items() if k.startswith("bed")), "")
            baths = next((v for k, v in got.items() if k.startswith("bath")), "")
            sqft = next((v for k, v in got.items() if k.startswith("sq") or k == "square feet"), "")
            ok = lambda v: re.fullmatch(r"\d+(?:\.\d)?|studio", (v or "").strip(), re.I)
            return (_n(beds) if ok(beds) else "", _n(baths) if ok(baths) else "",
                    sqft.replace(",", "") if re.fullmatch(r"[\d,]{3,6}", sqft or "") else "")
    return "", "", ""


def _pretty(name):
    """'washingtonADA' -> 'Washington ADA', 'st_tropez' -> 'St Tropez', 'poplar-loft' -> 'Poplar Loft'. Words already
    mixed-case are kept."""
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", name or "")
    s = re.sub(r"[_\-+]+|%20", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return " ".join(w if (any(c.isupper() for c in w[1:]) or w.isupper() and len(w) <= 3) else w.capitalize()
                    for w in s.split(" "))


def _img_url(el, base, full):
    import plan_images as PI
    u = PI._src(el, base)
    a = next((x for _, x in zip(range(4), el.iterancestors()) if x.tag == "a"), None)
    if full and a is not None and a.tag == "a":
        if full == "link":
            h = a.get("href") or ""
            if re.search(r"\.(?:jpe?g|png|webp|avif)(?:\?|$)", h, re.I):
                u = urljoin(base, h)
        else:
            v = el.get(full) or a.get(full)
            if v:
                u = urljoin(base, v)
    elif full and full != "link" and el.get(full):
        u = urljoin(base, el.get(full))
    return u


def _section_text(el):
    """Heading of the tab panel the image sits in: an ancestor with id X that a link href="#X" names
    (WPBakery/TheGem tabs: '2 BED 2 BATH'), else the panel id itself ('2BED2BATH')."""
    root = el.getroottree().getroot()
    for anc in el.iterancestors():
        i = anc.get("id")
        if not i:
            continue
        tabs = root.xpath('//a[@href=$h]', h="#" + i)
        if tabs:
            return " ".join(tabs[0].text_content().split())
        m = re.fullmatch(r"(?i)(\d)\s*bed\w*[\s_-]*(\d(?:\.\d)?)\s*bath\w*", i)
        if m:
            return f"{m.group(1)} bed {m.group(2)} bath"
    return ""


def _lines_with_marks(root):
    from webtext import to_text
    return [l.strip() for l in to_text(lxml.html.tostring(root, encoding="unicode"), keep_links=False,
                                        limit=600000).split("\n") if l.strip()]


def _page_rows(h, base, params):
    import plan_images as PI
    if not h:
        return []
    root = lxml.html.fromstring(h)
    for bad in root.xpath("//script|//style|//noscript|//template"):
        bad.drop_tree()
    irx = re.compile(params["img_regex"], re.I) if params.get("img_regex") else None
    urx = re.compile(params["url_regex"], re.I) if params.get("url_regex") else None
    arx = re.compile(params["alt_regex"], re.I) if params.get("alt_regex") else None
    xrx = re.compile(params["exclude_regex"], re.I) if params.get("exclude_regex") else None
    picks, last_url = [], None
    for el in list(root.iter("img")):
        u = PI._src(el, base)
        if not u:
            continue
        fname = re.sub(r"\s+", " ", unquote(u.split("?")[0].rsplit("/", 1)[-1]).replace("+", " "))
        alt = (el.get("alt") or "") + (" " + el.get("title") if el.get("title") else "")
        mf = irx.search(fname) if irx else (urx.search(u) if urx else None)
        ma = arx.search(alt) if arx else None
        if not (((irx or urx) and mf) or (arx and ma)) or (params.get("both") and not (mf and ma)):
            continue
        if xrx and (xrx.search(fname) or xrx.search(alt)):
            continue
        full = _img_url(el, base, params.get("full_size"))
        if params.get("img_sub"):
            full = re.sub(params["img_sub"][0], params["img_sub"][1], full)
        if full == last_url:            # lazy copy right before the real <img>: keep one marker
            continue
        last_url = full
        i = len(picks)
        picks.append({"url": re.sub(r"^http://", "https://", full), "fname": fname, "alt": alt.strip(),
                      "m": [m for m in (ma, mf) if m], "section": _section_text(el)})
        mark = lxml.html.fromstring(f"<div>{MARK.format(i)}</div>")
        mark.tail = el.tail
        el.getparent().replace(el, mark)
    if not picks:
        return []
    lines = _lines_with_marks(root)
    pos = {}
    for k, l in enumerate(lines):
        for m in re.finditer(r"@@IMG(\d+)@@", l):
            pos.setdefault(int(m.group(1)), k)
    n_lines = int(params.get("text_lines", 8))
    stop = re.compile(r"@@IMG\d+@@")
    plain = [l for l in lines if not stop.search(l)]

    def chunk(i, side):
        k = pos.get(i)
        if k is None:
            return []
        rest = lines[k + 1:k + 1 + n_lines] if side == "after" else list(reversed(lines[max(0, k - n_lines):k]))
        out = []
        for l in rest:
            if stop.search(l):
                break
            out.append(l)
        return out if side == "after" else list(reversed(out))

    if os.environ.get("PLAN_GALLERY_DEBUG"):
        for i in range(len(picks)):
            print("IMG", i, picks[i]["url"][-60:], "| before:", chunk(i, "before")[-4:], "| after:", chunk(i, "after")[:6])
    rows = []
    name_from = params.get("name_from")
    facts_from = params.get("facts_from") or ["text_after", "name_line", "section", "alt"]
    for i, p in enumerate(picks):
        g = {}
        for m in p["m"]:
            for k, v in m.groupdict().items():
                if v and k not in g:
                    g[k] = v
        name = ""
        mode = name_from or ("regex" if g.get("name") else "text_after")
        if mode == "regex":
            name = _pretty(g.get("name", ""))
        elif mode in ("text_after", "text_before"):
            c = chunk(i, "after" if mode == "text_after" else "before")
            for l in (c if mode == "text_after" else reversed(c)):      # nearest line first
                l2 = re.sub(r"\s*[–\-|]\s*details$", "", l, flags=re.I).strip()
                if 1 < len(l2) <= 45 and not JUNK_LINE.search(l2) and not PRICE_RX.search(l2) and not SQFT_RX.search(l2) \
                        and not (BEDS_RX.fullmatch(l2) or BATHS_RX.fullmatch(l2)):
                    name = l2
                    break
        nm_map = {k.casefold(): v for k, v in (params.get("name_map") or {}).items()}
        name = nm_map.get(name.casefold(), name)
        beds, baths, sqft = _n(g.get("beds")), _n(g.get("baths")), (g.get("sqft") or "").replace(",", "")
        for src in facts_from:
            if beds and baths and sqft:
                break
            if src in ("text_after", "text_before"):
                c = chunk(i, "after" if src == "text_after" else "before")
                f = _facts(" | ".join(c))
                if not (f[0] or f[1]):
                    f = _header_values(c)
            elif src == "name_line" and name:
                rx = re.compile(r"^(?:the\s+)?" + re.escape(name) + r"\b", re.I)
                k = next((k for k, l in enumerate(plain) if rx.search(l) and len(l) <= len(name) + 20), None)
                f = _facts(" | ".join(plain[k:k + 4])) if k is not None else ("", "", "")
            elif src == "plan_facts":    # hand-checked, for plans whose beds/baths are printed only inside the image
                pf = {k.casefold(): v for k, v in (params.get("plan_facts") or {}).items()}.get(name.casefold()) or {}
                f = (str(pf.get("beds", "")), str(pf.get("baths", "")), str(pf.get("sqft", "")))
            elif src == "section":
                f = _facts(p["section"])
            elif src == "alt":
                f = _facts(p["alt"])
            elif src == "file":       # 'UP 1x1 3d HD.jpg', 'Golden Oaks_2x2_854', 'University Pointe 2 bed 2 bath 3d'
                fx = re.search(r"(?<![\d.])(\d)\s*x\s*(\d(?:\.5)?)(?![\d])", re.sub(r"\d{3,4}x\d{3,4}", "", p["fname"]))
                f = (fx.group(1), fx.group(2), "") if fx else _facts(p["fname"].replace("_", " "))
            else:
                f = ("", "", "")
            beds, baths, sqft = beds or f[0], baths or f[1], sqft or f[2]
        if not name or mode == "beds":
            if beds == "" and baths == "":
                continue
            name = ("Studio" if beds == "0" else f"{beds} Bed") + (f" / {baths} Bath" if baths else "")
        name = (params.get("name_prefix") or "") + name
        rows.append(HX._row(unit_or_floorplan_label=name, beds=beds, baths=baths, sqft=sqft, layout_image_url=p["url"],
                            availability=params.get("availability") or "floor plans published without prices",
                            price_status="not_publicly_listed",
                            price_label=params.get("price_label") or "Call for pricing"))
    return rows


def plan_gallery(url, params):
    params = params or {}
    import listing_adapters as LA
    rows, seen = [], set()
    dd = params.get("dedupe") or "name"
    for u in params.get("urls") or [url]:
        if params.get("render") is True:
            pages = [LA._rendered(u)]
        else:
            try:
                h = HX.fetch(u)
            except Exception:
                h = ""
            pages = [h]
        got = _page_rows(pages[0], u, params)
        if not got and params.get("render") == "auto":
            got = _page_rows(LA._rendered(u), u, params)
        for r in got:
            key = {"name": r["unit_or_floorplan_label"].casefold(), "image": r["layout_image_url"],
                   "name+image": (r["unit_or_floorplan_label"].casefold(), r["layout_image_url"])}[dd]
            if key in seen:
                continue
            seen.add(key)
            rows.append(r)
    if len(rows) < int(params.get("min_rows", 1)):
        return []
    return rows


HX.EXTRACTORS.setdefault("plan_gallery", plan_gallery)


def _ocr_plan_facts(pdf_bytes):
    """beds, baths, sqft printed on page 1 of a plan PDF with no text layer. pdftoppm (110 dpi) + tesseract, tried
    upright, then turned 270 and 90 degrees (the Skilken sheets are printed sideways); the first turn whose text names
    the bedrooms wins. ("", "", "") when the tools are missing or nothing reads."""
    import shutil
    import subprocess
    import tempfile
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        return "", "", ""
    d = tempfile.mkdtemp()
    pdf = os.path.join(d, "p.pdf")
    open(pdf, "wb").write(pdf_bytes)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", pdf, os.path.join(d, "pg")],
                   capture_output=True, timeout=120)
    pngs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
    if not pngs:
        return "", "", ""
    src = os.path.join(d, pngs[0])
    try:
        from PIL import Image
        turns = [0, 270, 90]
    except ImportError:
        turns = [0]
    for deg in turns:
        p = src
        if deg:
            p = os.path.join(d, f"r{deg}.png")
            Image.open(src).rotate(deg, expand=True).save(p)
        txt = subprocess.run(["tesseract", p, "-"], capture_output=True, text=True, timeout=120).stdout
        txt = " ".join(txt.split())
        beds, baths, sqft = _facts(txt)
        if beds:
            if sqft and not 200 <= int(sqft) <= 4000:
                sqft = ""
            return beds, baths, sqft
    return "", "", ""


def pdf_plan_links(url, params):
    """Plans published only as one PDF per plan, linked from the manager's property page (jskilken.com: "FLOORPLANS
    One Bedroom" -> Neil-A.pdf ... Neil-D.pdf; Royal Neil, Park Royal, OSU third pass 2026-12-14). No image file of the
    plan is online, so layout_image_url stays blank and the PDF is named in availability (PLAYBOOK Part 2 §4x D5: render page
    1 and upload it is a person's step, not the weekly run). Beds / baths / sqft are OCR'd from page 1 of each PDF, then
    taken from the link text; params.plan_facts fills what neither shows. One row per PDF, price null, price_label
    "Call for pricing" (or params.price_label). New backend name only, opt-in by pin.
    params: link_regex   regex on the URL-decoded file name of each <a href=*.pdf>; named group `name` names the plan
            name_prefix  text before every name ("Plan " -> "Plan A"); name_map {raw name (casefolded): shown name}
            plan_facts   {plan name: {beds, baths, sqft}} read by a person
            ocr          default true; false skips the OCR
            price_label, availability as plan_gallery; min_rows default 1"""
    from urllib.parse import quote, unquote, urljoin
    params = params or {}
    rx = re.compile(params.get("link_regex") or r"(?P<name>.+)\.pdf$", re.I)
    root = lxml.html.fromstring(HX.fetch(url))
    nm_map = {k.casefold(): v for k, v in (params.get("name_map") or {}).items()}
    pf = {k.casefold(): v for k, v in (params.get("plan_facts") or {}).items()}
    rows, seen = [], set()
    for a in root.xpath("//a[@href]"):
        href = (a.get("href") or "").strip()
        if not re.search(r"\.pdf(?:$|[?#])", href, re.I):
            continue
        fname = unquote(href.split("?")[0].rsplit("/", 1)[-1])
        m = rx.search(fname)
        if not m:
            continue
        pdf = quote(urljoin(url, href), safe=":/?&=#%")
        if pdf in seen:
            continue
        seen.add(pdf)
        raw = (m.groupdict().get("name") or re.sub(r"\.pdf$", "", fname, flags=re.I)).strip()
        name = (params.get("name_prefix") or "") + nm_map.get(raw.casefold(), _pretty(raw) if not params.get("name_prefix") else raw)
        beds = baths = sqft = ""
        if params.get("ocr", True):
            try:
                beds, baths, sqft = _ocr_plan_facts(_get_bytes(pdf))
            except Exception:
                pass
        lf = _facts(" ".join(a.text_content().split()))
        hf = pf.get(name.casefold()) or {}
        beds = beds or lf[0] or str(hf.get("beds", ""))
        baths = baths or lf[1] or str(hf.get("baths", ""))
        sqft = sqft or lf[2] or str(hf.get("sqft", ""))
        rows.append(HX._row(unit_or_floorplan_label=name, beds=beds, baths=baths, sqft=sqft, layout_image_url="",
                            availability="; ".join(x for x in [
                                params.get("availability") or "floor plans published without prices",
                                f"floor plan PDF {pdf} (no image file online)"] if x),
                            price_status="not_publicly_listed", price_label=params.get("price_label") or "Call for pricing"))
    if len(rows) < int(params.get("min_rows", 1)):
        return []
    return rows


def _get_bytes(u, timeout=60):
    import urllib.request
    req = urllib.request.Request(u, headers={"User-Agent": HX.UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise ValueError(f"not a PDF: {u}")
    return data


HX.EXTRACTORS.setdefault("pdf_plan_links", pdf_plan_links)
