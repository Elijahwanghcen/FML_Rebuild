"""Write resolutions.json + roster_final.json from the hand review of every ranked row, 2026-12-15. Every row of cand_manual.json (manager page / county parcel) is KEEP;
every other candidate is decided below by name, and an undecided row stops the script."""
import json, re, sys
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/"aggregator"))
from apply_resolutions import slugify
R=json.load(open(D/"roster_ranked.json")); M={m["name"]:m for m in json.load(open(D/"cand_manual.json"))}
KEEP={"The Villas at Happy Valley":{"reason":"student townhome community with its own site (Coastal Ridge), address on the site matches; 6.1 km out but named in the university directory","website_url":"https://www.villashappyvalley.com/","aliases_add":["The Villas","Villas at Happy Valley"]}}
ALIAS={"The Bryn Apartments":"The Bryn","The View Apartments":"The View","Echelon State College":"Yugo Echelon State College","Southside Commons":"Southside Court","Toftrees Apartments - Turtle Creek Apartments":"Turtle Creek Apartments",
 "Toftrees Apartments / Hillside":"Toftrees","Pennwood North Apartments":"Vairo Village","Parkway Apartments":"Marvin Gardens","Greenwich Court Apartments":"Greenwich Court"}
INC="stays out (income-restricted: county affordable-housing layer)"; SEN="stays out (senior housing)"; PSU="run by the university (residence hall / university apartments), not a private lease"; OFF="office, shop or organisation, not a building to rent"; PIN="personal or single-unit pin; the building has its own row"
REJ={"Arnold Addison Court":INC+", senior","Atherton Place":INC,"Park Crest Terrace Apartments":INC,"1400 Martin St Apartment 2062":INC,"Calibre Residential":INC,"Waupelani Heights Apartments":INC,"Yorkshire Village Apartments":INC,"Bristol Ave Apartments":SEN+" (Stonebridge, 1680 Bristol Ave)","Cherry Lane Apartments":INC,
 "Nittany Co-Op":"purchasing co-op of fraternities, not housing","Westside Village Apartments":"leasing office at 140 N Gill St; its buildings have their own rows","Gentzel Corporation":OFF,"The Ridge":"two-unit house (county: 2 units at 251 Ridge Ave)","Sun Apartments":"pin only: no unit points at 177 E McCormick Ave and no manager page",
 "Westerly Parkway Plaza":OFF,"Hawbaker Rentals":OFF,"North Atherton Place":OFF,"Happy Valley Motor Inn":"motel","The Apartment Store":OFF,"Centre County Housing and Land Trust":OFF,"Scottrade":OFF,"Fraser Centre Condominiums":"owner condominiums (luxury hotel building); no rental source","Greenwich Hill":"owner condominium association, no rental source",
 "Toftrees Apartments":"leasing office pin at 808 Cricklewood Dr; Turtle Creek and Cooper's Pond have their own rows","Topaz Townhomes":"pin only, no address or source","Aaron Village":"pin only: owner condominiums at 792 W Aaron Dr, no rental source","Tanglewood Manor Condominium":"owner condominiums, no rental source",
 "Duplex rlifespace":"duplexes at 100-102 Longmeadow Ln (2 units each); manager site has no content","PSU Houses":OFF+"; its 5+ unit buildings have their own rows","Housing Transitions":"shelter","Rent College Pads - State College":"listing service","Hamilton Square Shopping Center":OFF,"Offices at The EDGE":OFF}
PSUR=re.compile(r"waring commons|warnock|eastview terrace|residence life|nittany residence|stone halls|nittany apts|pollock|white course|hall$|halls$|residence hall",re.I); PERS=re.compile(r"^(plaza drive|jeremy|apartment a$|building m|valley skybridge)",re.I)
out=[];bad=[];seen=set()
for b in R:
    n=b["canonical_name"];a=b.get("address") or "";r={"original_name":n,"original_address":a}
    if n in M and n not in seen and b.get("website")==(M[n]["website"] or b.get("website")) and "manager" in b["sources"]:
        m=M[n];seen.add(n)
        own=f"building page or portfolio list of its manager ({m['manager'] or 'own site'})" if m["website"] else "county apartment parcel, no manager page found"
        r.update(status="KEEP",reason=f"{own}; county unit points: {m['units_county']}")
        if m["website"]: r["website_url"]=m["website"]
        if m["manager"]: r["manager"]=m["manager"]
        if m["aliases"]: r["aliases_add"]=m["aliases"]
    elif n in M: r.update(status="REJECT_PROPERTY_ROW",reason="duplicate row of the same building (other address or pin)")
    elif n in ALIAS: r.update(status="ALIAS_TO",alias_to=ALIAS[n],reason="second name or pin of the same building")
    elif n in KEEP: r.update(status="KEEP",**KEEP[n])
    elif n.startswith("The Retreat on We"): r.update(status="ALIAS_TO",alias_to="The Retreat on Westerly",reason="same building (directory / leasing-office pin)")
    elif n in REJ: r.update(status="REJECT_PROPERTY_ROW",reason=REJ[n])
    elif PSUR.search(n): r.update(status="REJECT_PROPERTY_ROW",reason=PSU)
    elif PERS.search(n): r.update(status="REJECT_PROPERTY_ROW",reason=PIN)
    else: bad.append((n,a,b.get("website"),b["dist_campus_m"],b["sources"][:3])); continue
    out.append(r)
keepn={r["original_name"] for r in out if r["status"]!="REJECT_PROPERTY_ROW"}; final=[];used=[]
for b in R:
    r=next((x for x in out if x["original_name"]==b["canonical_name"] and x["original_address"]==(b.get("address") or "") and id(x) not in used),None)
    if r: used.append(id(r))
    if r and r["status"]!="REJECT_PROPERTY_ROW": final.append(b)
(D/"roster_final.json").write_text(json.dumps(final,indent=1)); (D/"duplicate_rows_cut.json").write_text(json.dumps([r for r in out if r["status"]=="REJECT_PROPERTY_ROW" and r["original_name"] in keepn],indent=1))
out=[r for r in out if r["status"]!="REJECT_PROPERTY_ROW" or r["original_name"] not in keepn]
hp=D/"holds.json"; HOLD=json.load(open(hp)) if hp.exists() else {}; hit=set()
EX=json.load(open(D/"aliases_extra.json")) if (D/"aliases_extra.json").exists() else {}
for r in out:
    s=slugify(r.get("canonical_name") or r["original_name"])
    if r["status"]=="KEEP":
        if s in HOLD: r["publish_hold"]=HOLD[s];hit.add(s)
        if s in EX: r["aliases_add"]=r.get("aliases_add",[])+EX[s]
print("holds",len(hit),"not matched:",sorted(set(HOLD)-hit)); (D/"resolutions.json").write_text(json.dumps({"resolutions":out},indent=1,ensure_ascii=False))
print(Counter(r["status"] for r in out),"manual rows missing:",sorted(set(M)-seen))
for b in bad: print("UNDECIDED",b)
sys.exit(1 if bad else 0)
