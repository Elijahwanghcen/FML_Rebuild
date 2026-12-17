"""Try the catalog readers that fit each complex's platform, print rows / priced / sample. Nothing is written to the config."""
import json, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import listing_adapters as LA, listing_adapters_extra as X, layout_only
W = "west-lafayette"; PP = ("entrata_fp_cards", "entrata_bb_cards", "entrata_unit_cards", "entrata_pp")
def pp(*urls): return [(b, u, {}) for u in urls for b in PP]
RC = lambda u: [("rentcafe_cards", u, {}), ("rentcafe_ysi", u, {}), ("rentcafe_fp_detail", u, {})]
def sc(sub, slug): return [("rentcafe_fp_detail", f"https://{sub}.securecafe.com/onlineleasing/{slug}/floorplans.aspx", {})]
SM = "https://sightmap.com/app/api/v1/27vq67r3pox/sightmaps/80301"
TF = [{"pattern": r"(?P<name>(?:Floorplan )?[A-Z][\w+.-]*(?: (?!Bed\b)[\w*+.-]+){0,4}?) (?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\.(?: \d+ Available)? Starting at \$(?P<price>[\d,]+)"}]
def tf(u): return [("text_rows", u, {"fetch": "render", "patterns": TF})]
C = {
 **{k: [("entrata_pp", u, {}), ("entrata_bb_cards", u, {}), ("entrata_unit_cards", u, {})] for k, u in {
  "district-1869": "https://apply.livedistrict1869.com/west-lafayette/district-1869/conventional/", "marq": "https://apply.liveatmarqapts.com/lafayette/marq/conventional/",
  "cypress-square-apartments": "https://apply.livecypresssquareapts.com/lafayette/cypress-square-apartments/conventional/", "rise-on-chauncey": "https://entrata.riseonchauncey.com/west-lafayette/rise-on-chauncey/student/",
  "chauncey-square": "https://chaunceysquareapts.prospectportal.com/west-lafayette/chauncey-square/student/", "collegiate-communities": "https://collegiatecommunities.prospectportal.com/west-lafayette/collegiate-communities/student/",
  "hub-chauncey": "https://hubwlchauncey.prospectportal.com/west-lafayette/hub-west-lafayette-chauncey/student/", "grant-street-station": "https://www.grantstreetstation.com/x"}.items() if k != "grant-street-station"},
 "hub-state-street": [("sightmap", "https://huboncampus.com/west-lafayette-state-street/floor-plans/", {"api_url": SM})],
 "the-standard-at-west-lafayette": [("landmark", "https://thestandardwestlafayette.landmark-properties.com/floorplans/", {}), ("landmark", "https://www.thestandardwestlafayette.com/floorplans/", {})],
 "the-century-at-purdue-research-park": [("rentcafe_cards", "https://www.thecenturyapartments.com/floorplans", {}), ("rentcafe_ysi", "https://www.thecenturyapartments.com/floorplans", {})],
 "fowler-apartments": [("rentcafe_cards", "https://www.fowlerapartments.com/floorplans", {})], "richfield-of-west-lafayette": [("rentcafe_cards", "https://www.richfieldwestlafayette.com/floorplans", {})],
 "riverwyn-on-the-wabash": [("rentcafe_cards", "https://www.riverwynapartments.com/floorplans", {})],
 "the-cottages-on-lindberg": [("entrata_fp_cards", "https://www.thecottagesonlindberg.com/west-lafayette/the-cottages-on-lindberg/student/", {})],
 "120-flats": tf("https://www.whlong-120flats.com/floor-plans/"), "blackbird-farms": tf("https://www.whlong-blackbirdfarms.com/floor-plans/"), "mccormick-manor": tf("https://www.whlong-mccormickmanor.com/floor-plans/"),
 "lindberg-lofts": tf("https://whlong-lindberglofts.com/floor-plans/"), "231-flats": tf("https://whlong-231flats.com/floor-plans-at-231-flats/"), "burberry-place-apartments": tf("https://whlong-burberryplace.com/floor-plans-at-burberry-place/"),
 "compass-flats": tf("https://whlong-compassflats.com/floor-plans-at-compass-flats/"), "the-lumen": tf("https://lumenapt.com/floor-plans/"), "aviada": tf("https://www.aviadaapts.com/floor-plans/"), "redwood-lafayette": tf("https://rentatredwood.com/apartments/in/lafayette/redwood-lafayette/floorplans"),
 "southridge-commons": [("g5_graphql_floorplans", "https://www.liveatsouthridgecommons.com/apartments/in/lafayette/floor-plans", {"location_urn": "g5-cl-1oqn1tzjhc-gray-residential-llc-lafayette-in"})],
}
only = sys.argv[1:]; sem = threading.Semaphore(3)
def run(s):
    for b, u, p in C[s]:
        with sem:
            try: r, e = LA._run({"backend": b, "url": u, "params": p}); e = "" if e == "ok" else str(e)[:90]
            except Exception as x: r = []; e = f"{type(x).__name__} {str(x)[:70]}"
        pr = [x for x in r if str(x.get("base_rent") or x.get("total_price_with_mandatory_fees") or "") not in ("", "0")]
        print(s[:24], b, u.split("//")[1][:60], len(r), len(pr), [(x["unit_or_floorplan_label"][:18], x["beds"], x["base_rent"] or x.get("total_price_with_mandatory_fees")) for x in (pr or r)[:3]], e, flush=True)
        if len(pr) >= 2: break
with ThreadPoolExecutor(3) as ex: list(ex.map(run, only or list(C)))
print("DONE")
