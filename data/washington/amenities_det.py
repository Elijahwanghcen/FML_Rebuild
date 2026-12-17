"""Deterministic amenity read for buildings whose LLM read never ran (usage limit): alias_map list items + phrase rules on the saved
pages' own text (verbatim evidence). Writes raw/<id>/amenities.json with method alias_map | phrase_rule and "llm_read": false."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import enrich_amenities as E
from webtext import to_text
B_ = json.loads((D / "out/buildings.json").read_text()); from collections import Counter; _c = Counter((b.get("website_url") or "").rstrip("/") for b in B_); PORT = {b["objectID"] for b in B_ if b.get("website_url") and _c[b["website_url"].rstrip("/")] > 1}   # saved pages = several buildings
import af_audit as AA
AFD = json.loads((D / "cache/af_details.json").read_text()) if (D / "cache/af_details.json").exists() else {}
if (D / "photo_extra.json").exists():
    for _k, _v in json.loads((D / "photo_extra.json").read_text()).items(): AFD[_k] = _v + AFD.get(_k, [])
R = {"Fitness Center": r"fitness (?:center|room|studio)|\bgym\b|exercise room", "Swimming Pool": r"swimming pool|\bpool\b(?! table)", "Hot Tub": r"hot tub|\bspa\b(?= and| &)|jacuzzi", "Sauna/Steam Room": r"\bsauna\b|steam room",
 "Yoga Studio": r"yoga (?:studio|room)", "Golf Simulator": r"golf simulator", "Study Rooms (Private)": r"private study|study rooms?", "Study Lounge (Open)": r"study (?:lounge|area|space)s?", "Conference Rooms": r"conference room|meeting room", "Business Center": r"business center|computer lab",
 "Community Wi-Fi": r"(?:community|common area|lobby) wi-?fi|wi-?fi in common", "On-Site Parking": r"off[- ]street parking|on-?site parking|parking (?:is )?(?:available|lot|included|stalls?|spots?|spaces?)|surface parking", "Parking Garage": r"(?:underground|heated|indoor|garage|covered) parking|parking garage|parking ramp",
 "Bicycle Parking/Storage": r"bi(?:ke|cycle) (?:storage|parking|racks?|room)", "EV Charging": r"ev charging|electric vehicle", "Pets Allowed": r"pet[- ]friendly|pets? (?:allowed|welcome|ok)|cats? (?:ok|allowed|friendly)|cats and dogs|dogs? (?:ok|allowed)", "Pet Park/Dog Run": r"dog (?:park|run)|pet (?:park|run|relief)", "Pet Spa/Grooming": r"pet (?:spa|wash)|dog wash",
 "Outdoor Lounge/Courtyard": r"courtyard|outdoor (?:lounge|patio|seating|space)|community patio", "Rooftop Sun Deck": r"roof-?top (?:deck|patio|terrace|lounge)|roof deck", "Coffee Bar": r"coffee bar", "Game Room": r"game room|billiards|pool table", "BBQ/Grill Stations": r"\bbbq|barbe(?:c|q)ue|\bgrill(?:s|ing)? (?:area|station)|gas grills|grilling", "Movie/Screening Room": r"(?:movie|screening|theater) room|theatre room",
 "Resident Lounge/Clubhouse": r"clubhouse|club ?room|(?:community|resident|tenant) (?:lounge|room)", "24/7 Maintenance": r"24[- /]?(?:hour|hr|7)[- ](?:emergency )?maintenance", "On-Site Management": r"on-?site (?:management|manager|caretaker|office|staff)", "Package Service/Lockers": r"package (?:lockers?|room|service|receiving)", "Controlled Access/Gated": r"controlled (?:access|entry)|secured? (?:entry|building|access)|key ?fob|locked entry|intercom", "Elevators": r"\belevators?\b",
 "On-Site Laundry": r"(?:on-?site|shared|coin|common|community|free|basement|card)[- ](?:operated )?laundry|laundry (?:facilit|room|on[- ]?site|in (?:the )?building|available)", "Storage Units": r"storage (?:units?|lockers?|space)|extra storage", "Smoke-Free Community": r"smoke[- ]free|no smoking|non-?smoking", "Recycling": r"\brecycling\b", "Furnished Units": r"(?<!un)furnished", "Utilities Included": r"(?:utilities|heat|water|gas)[\w ,&/()-]{0,60}included|includes? (?:all )?(?:utilities|heat|water)|all utilities",
 "Internet/Cable Included": r"(?:internet|wi-?fi|cable)[\w ,&/-]{0,30}included|free (?:internet|wi-?fi)", "In-Unit Washer/Dryer": r"in-?(?:unit|suite|home) (?:washer|laundry|w/d)|washers?(?: and | ?& ?|/)dryers? in|full-?size washer", "Dishwasher": r"dish ?washers?", "Microwave": r"microwaves?", "Refrigerator": r"refrigerators?|\bfridge", "Garbage Disposal": r"garbage disposal|\bdisposal\b", "Stainless-Steel Appliances": r"stainless[- ]steel", "Stone/Granite Countertops": r"(?:granite|quartz|stone|marble) (?:counter|kitchen)", "Hardwood/Laminate Floors": r"hard ?wood floor\w*|hard ?wood|wood[- ](?:style|look|plank) floor|laminate floor|vinyl plank", "Ceiling Fans": r"ceiling fans?", "Balconies": r"balcon(?:y|ies)|private patio", "Walk-In Closets": r"walk-?in closets?", "Private/En-Suite Bathroom": r"en-?suite|private bath", "Air Conditioning": r"air[- ]condition\w*|central air|\ba/c\b"}
assert set(R) <= set(E.TERMS), set(R) - set(E.TERMS)
NEG = re.compile(r"\b(?:no|not|without|nearby|near|close to|minutes)\b[^.]{0,20}$", re.I); out = []
for b in json.loads((D / "roster_enrich.json").read_text()):
    s = E.__dict__.get("slugify", None) or __import__("enrich_site").slugify; s = s(b["canonical_name"]); rd = D / "raw" / s; mp = rd / "meta.json"; op = rd / "amenities.json"
    if (not mp.exists() and not AFD.get(s)) or (op.exists() and json.loads(op.read_text()).get("llm_read") is not False and json.loads(op.read_text())["n"] >= 4): continue
    old = json.loads(op.read_text())["amenities"] if op.exists() and json.loads(op.read_text()).get("llm_read") is not False else {}
    meta = json.loads(mp.read_text()) if mp.exists() else {"status": "none", "pages": {}}
    if meta.get("status") != "ok":
        if not AFD.get(s): continue
        meta = {"status": "ok", "pages": {}}; rd.mkdir(exist_ok=True)
    found = dict(old); n = 0; pages = [] if s in PORT else [(u, (rd / f"{k}.html").read_text(errors="replace")) for k, u in meta["pages"].items() if "rentalpm.appfolio.com" not in u]   # 515 5th Ave: its saved pages are the manager's whole portal
    for u in AFD.get(s, [])[:3]:   # the units' own listing pages on the manager's portal
        c = D / "cache" / "listing_pages" / (re.sub(r"\W+", "_", u)[-60:] + ".html")
        if not c.exists():
            try: c.write_text(E.__dict__.get("HX", __import__("listing_adapters").HX).fetch(u))
            except Exception: continue
        pages.append((u, c.read_text(errors="replace")))
    for u, h in pages:
        if "/listings/detail/" in u and (AA.rd(u), not AA.ok(s, u))[1]: continue   # a neighbouring ad, not this building
        for it in E.list_items(h):
            for t in E.ALIAS.get(E.norm_string(it), []):
                if t in E.TERMS and t not in found: found[t] = {"status": E.qualifier(it), "evidence": it, "evidence_type": "stated", "source_url": u, "method": "alias_map"}
        tx = " ".join(to_text(h, u, keep_links=False, limit=18000).split()); n += len(tx); tx2 = re.sub(r"\(img: [^)]*\)", " ", tx)
        for t, rx in R.items():
            if t in found: continue
            for m in re.finditer(rx, tx2, re.I):
                if NEG.search(tx2[max(0, m.start() - 30):m.start()]): continue
                ev = tx2[max(0, m.start() - 30):m.end() + 40]; ev = ev[ev.find(" ") + 1:ev.rfind(" ")]
                if (t == "Utilities Included" and re.search(r"not included|responsible|extra \$|tenants? pays?", ev, re.I)) or (t == "Pets Allowed" and "Allowed Yes No" in ev): continue
                found[t] = {"status": E.qualifier(ev) if "select" in ev.lower() else "present", "evidence": ev[:140], "evidence_type": "stated", "source_url": u, "method": "phrase_rule"}; break
    op.write_text(json.dumps({"slug": s, "amenities": found, "features": {L: sorted(t for t in found if E.LAYER.get(t) == L) for L in ("apartment", "community", "premium")}, "n": len(found), "pages_read": list(meta["pages"]), "llm_read": False}, indent=1)); out.append((s, len(found), n))
print(len(out), sorted(out, key=lambda x: x[1]))
