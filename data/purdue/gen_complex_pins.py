"""Checked sources for the complexes with their own sites -> complex_pins.json; --merge writes them (locked) to listing_config.json.
The rest keep the adapter enrich_listings detected (KEEP_DETECTED, checked by eye 2026-12-15) and are locked as they are."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D)); sys.argv, av = [sys.argv[0]], sys.argv
sys.path.insert(0, str(D.parents[1] / "aggregator")); import listing_adapters as LA, listing_adapters_extra
from gen_manager_pins import pin, B, slugify
ID = {slugify(n): n for n in B}
_P = r"(?:(?<=Date )|(?<=Ft\. )|(?<=Ft )|(?<=Available )|(?<=Availability )|(?<=aitlist )|(?<=Now )|(?<=\d ))(?P<name>(?:(?!\$|Availab|Starting|Date|Sq|SORT|Sort|\*per|Max|apply)\S+ ){1,6}?)(?:\*per Lease Price )?(?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+)(?: - [\d,]+)? Sq\. Ft(?:\.|(?=\s|$))"
TF = [{"pattern": _P + r"(?: \d+ Available)? Starting at \$(?P<price>[\d,]+)"}, {"pattern": _P + r"(?! \d+ Available| Starting)", "price_basis": "base"}]
tf = lambda u, **k: ("text_rows", u, dict({"fetch": "render", "patterns": TF, "price_basis": "advertised_from"}, **k))
PB = "rent is per person"
AB = "https://abbottpropertiesmultifamily.appfolio.com/listings"; TI = "https://titanmanagementgroup.appfolio.com/listings"
af = lambda u, *a: ("appfolio_units", u, {"address_match": list(a), "split_listings": True})
MZ2 = [{"pattern": r"(?P<beds>\d) Bedroom \| (?P<baths>[\d.]+) Bathroom \| (?P<sqft>[\d,]+) sq ft Starting At: \$(?P<price>[\d,]+)/mo", "name": "Plan"}]
S = {
 "hub-state-street": ("sightmap", "https://huboncampus.com/west-lafayette-state-street/floor-plans/", {"api_url": "https://sightmap.com/app/api/v1/27vq67r3pox/sightmaps/80301"}),
 "hub-chauncey": ("text_rows", "https://huboncampus.com/west-lafayette-chauncey/floor-plans/", {"fetch": "render", "note": PB, "patterns": [
    {"pattern": r"SIGN NOW FOR \$?(?P<price>\d,?\d{3})! (?:(?!SIGN NOW).){0,60}?(?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) SF", "label": "{beds} Bed {baths} Bath, {sqft} SF", "price_basis": "advertised_from", "note": "limited-time sign-now rate shown on the plan card"},
    {"pattern": r"(?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) SF Call for pricing", "label": "{beds} Bed {baths} Bath, {sqft} SF", "note": "call for pricing"},
    {"pattern": r"Studio (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) SF Call for pricing", "beds": 0, "label": "Studio, {sqft} SF", "note": "call for pricing"}]}),
 "fuse-apartments": ("text_rows", "https://fuse-living.com/rates-floorplans/", {"fetch": "render", "note": PB, "patterns": [{"pattern": r"(?P<name>(?:(?P<beds>\d) Bedroom|Studio) (?:(?P<baths>\d)(?:½)? Bath)?)[^$]{0,12}? \$ ?(?P<price>[\d,]{3,6}) \*"}]}),
 "lark-west-lafayette": ("ion_wp_rates", "https://larkwestlafayette.com/rates-floorplans/", {}), "alight-west-lafayette": ("ion_wp_rates", "https://alight-westlafayette.com/rates-floorplans/", {}),
 "redpoint-west-lafayette": ("ion_wp_rates", "https://redpoint-westlafayette.com/rates-floorplans/", {}),
 "rise-on-chauncey": ("entrata_pp", "https://entrata.riseonchauncey.com/west-lafayette/rise-on-chauncey/student/", {}), "chauncey-square": ("entrata_pp", "https://chaunceysquareapts.prospectportal.com/west-lafayette/chauncey-square/student/", {}),
 "victory-on-salisbury": ("entrata_pp", "https://entrata.victoryonsalisbury.com/west-lafayette/victory-on-salisbury/student/", {}),
 "station-21": ("entrata_pp", "https://station21.prospectportal.com/west-lafayette/station-21/student/", {}), "village-west": ("entrata_pp", "https://livevillagewestwl.prospectportal.com/west-lafayette/village-west/student/", {}),
 "wabash-lofts": ("entrata_pp", "https://www.wabashlofts.com/west-lafayette/wabash-lofts/student/", {}), "the-ivy-towns-flats": ("entrata_fp_cards", "https://www.theivytownsandflats.com/west-lafayette/the-ivy-towns-flats/conventional/", {}),
 "the-cottages-on-lindberg": ("entrata_pp", "https://www.thecottagesonlindberg.com/w-lafayette/the-cottages-on-lindberg/student/", {}),
 "the-lodge-on-the-trail": ("entrata_pp", "https://entratasnipit.lodgetrailpurdue.com/west-lafayette/lodge-on-the-trail/student/", {"label_keep": r"\(Private\)"}),
 "district-1869": ("entrata_fp_cards", "https://apply.livedistrict1869.com/west-lafayette/district-1869/conventional/", {}), "marq": ("entrata_fp_cards", "https://apply.liveatmarqapts.com/lafayette/marq/conventional/", {}),
 "cypress-square-apartments": ("entrata_fp_cards", "https://apply.livecypresssquareapts.com/lafayette/cypress-square-apartments/conventional/", {}),
 "the-standard-at-west-lafayette": ("landmark", "https://www.thestandardwestlafayette.com/floorplans/", {}),
 "collegiate-communities": ("text_rows", "https://www.collegiatecommunities.com/floor-plans/", {"fetch": "render", "note": PB, "patterns": [
    {"pattern": r"Learn More \(img: [^)]+\) (?P<name>[\w. ]+?) (?:Studio|(?P<beds>\d) Bed) \| (?P<baths>[\d.]+) Bath Starting At: \$(?P<price>[\d,]+)"}, {"pattern": r"\(img: [^)]+\) (?P<name>[\w. ]+?) (?:Studio|(?P<beds>\d) Bed) \| (?P<baths>[\d.]+) Bath Starting At: \$(?P<price>[\d,]+)"},
    {"pattern": r"\(img: [^)]+\) (?P<name>[\w. ]+?) (?:Studio|(?P<beds>\d) Bed) \| (?P<baths>[\d.]+) Bath Sold Out", "note": "sold out"}]}),
 "campus-edge-on-pierce": ("text_rows", "https://www.americancampus.com/student-apartments/in/west-lafayette/campus-edge-on-pierce/floor-plans", {"fetch": "render", "price_basis": "advertised_range", "note": "per installment / person", "patterns": [
    {"pattern": r"\(img: [^)]+floorplan image\) (?P<name>(?:(?P<beds>\d) Bed|Studio)[ -]+(?P<baths>[\d.]+) Bath[^$]{0,30}?) Empty heading \$(?P<price>[\d,]+)(?:-\$(?P<price_hi>[\d,]+))?"}]}),
 "yugo-west-lafayette-river-market": ("yugo_rsc", "https://yugo.com/en-us/global/united-states-of-america/west-lafayette-in/yugo-west-lafayette-river-market/rooms", {"gtm_name": "Yugo West Lafayette River Market"}),
 "southridge-commons": ("g5_graphql_floorplans", "https://www.liveatsouthridgecommons.com/apartments/in/lafayette/floor-plans", {"location_urn": "g5-cl-1oqn1tzjhc-gray-residential-llc-lafayette-in"}),
 "university-crossing": af(AB, "2601 Soldiers Home Rd"), "churchwood-apartments": af(TI, "320 Chapel Dr", "320 Chapel Drive"), "the-oasis": af(TI, "3579 Genoa Drive", "3579 Genoa Dr"),
 "the-manhattan": af(TI, "1422 Main Street", "1422 Main St"), "cityview-apartments": af(TI, "518 Jefferson Street", "518 Jefferson St"), "fulton-place": af(TI, "1510 N 10th", "1510 North 10th"),
 "continuum": ("text_rows", "https://homeiscontinuum.com/floor-plans/", {"price_basis": "advertised_from", "note": "site prints 'starting at' hundreds only, by unit type ($1600s)", "patterns": [
    {"pattern": r"Starting At: Studio - \$(?P<price>\d{4})s", "name": "Studio", "beds": 0}, {"pattern": r"1 Bed - \$(?P<price>\d{4})s", "name": "1 Bedroom", "beds": 1}, {"pattern": r"2 Bed - \$(?P<price>\d{4})s", "name": "2 Bedroom", "beds": 2}]}),
 "compass-flats": tf("https://whlong-compassflats.com/floor-plans-at-compass-flats/"),
 "aviada": tf("https://www.aviadaapts.com/floor-plans/"), "redwood-lafayette": tf("https://rentatredwood.com/apartments/in/lafayette/redwood-lafayette/floorplans"),
 "happy-hollow-apartments": ("text_rows", AB, {"patterns": [{"pattern": r"RENT \$(?P<price>[\d,]+) Square Feet (?P<sqft>[\d,]+) Bed / Bath (?P<beds>\d) bd / (?P<baths>[\d.]+) ba Available (?P<avail>\S+) (?:(?!RENT).){0,200}?(?P<name>[\w-]+ (?:Flat|Townhome|Apartment)) at Happy Hollow", "label": "{name} at Happy Hollow", "note": "manager's portal"}], "empty_label": "no Happy Hollow unit listed today"}),
 "faith-west-apartments": ("text_rows", "https://www.faithlafayette.org/faith-west-housing/floor-plans-availability", {"fetch": "auto", "price_basis": "advertised_range", "note": "rent per person", "patterns": [
    {"pattern": r"(?P<name>(?P<beds>\d) Bedroom, (?P<baths>\d) Bathroom) \$(?P<price>[\d,]+)(?: - \$(?P<price_hi>[\d,]+))? (?P<sqft>[\d,]+)"}]}),
 "crosswalk-commons": ("text_rows", "https://crosswalkcommons.com/1-2-4-bedroom-apartments-floorplans/", {"fetch": "auto", "patterns": [
    {"pattern": r"(?P<beds>\d) bedroom, (?P<baths>\d) bath, (?P<name>\d) persons? Available [\w ,]+? \$(?P<price>[\d,]+) per bed", "label": "{beds} Bedroom, {baths} Bath, {name} person(s)", "note": "per bed, plus $90 monthly"},
    {"pattern": r"(?P<beds>\d) bedroom, (?P<baths>\d) bath, (?P<name>\d) persons? Sold Out", "label": "{beds} Bedroom, {baths} Bath, {name} person(s)", "note": "sold out"}]}),
 "richfield-of-west-lafayette": ("text_rows", "https://www.richfieldwestlafayette.com/floorplans", {"fetch": "render", "patterns": [
    {"pattern": r"(?P<name>(?:One|Two|Three) Bedroom (?:Apartment|Townhome)) (?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. Inquire for details"},
    {"pattern": r"(?P<name>(?:One|Two|Three) Bedroom (?:Apartment|Townhome)) (?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. \d+ Available .{0,200}?Starting at \$(?P<price>[\d,]+)", "price_basis": "advertised_from"}]}),
 "fowler-apartments": ("text_rows", "https://www.fowlerapartments.com/floorplans", {"fetch": "render", "patterns": [
    {"pattern": r"(?P<name>(?:One|Two|Three) Bedroom Apartment(?: I+V?)?) (?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. \d+ Available .{0,200}?Starting at \$(?P<price>[\d,]+)", "price_basis": "advertised_from"},
    {"pattern": r"(?P<name>(?:One|Two|Three) Bedroom Apartment(?: I+V?)?) (?P<beds>\d) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\. Ft\. Inquire for details"}]}),
 **{k: ("text_rows", "https://fratelloproperties.org/", {"patterns": [{"pattern": r"Commons\W+(?P<name>Studio)\b", "beds": 0}, {"pattern": r"Commons\W+Studio\W+2 (?P<name>Bedrooms)", "beds": 2, "label": "2 Bedroom"}]}) for k in ("state-street-commons", "andrew-place-commons")},
 "riverwyn-on-the-wabash": ("rentcafe_cards", "https://www.riverwynapartments.com/floorplans", {}),
 "salem-courthouse": ("jonah_detail_json", "https://www.salemcourthouse.com/floorplans/", {}),
 "the-lumen": ("text_rows", "https://lumenapt.com/floor-plans/", {"fetch": "render", "price_basis": "advertised_from", "urls": [f"https://lumenapt.com/floorplans/{x}/" for x in ("a1g", "a2g", "a3g", "a4g", "b1g", "b2g", "t1-f", "t2-1", "t2-2")], "patterns": [
    {"pattern": r"Blog (?P<name>[A-Z][\w ]{2,30}?) Starting at \$(?P<price>[\d,]+) (?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath • (?P<sqft>[\d,]+) Sq"}, {"pattern": r"Blog (?P<name>[A-Z][\w ]{2,30}?) (?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath • (?P<sqft>[\d,]+) Sq"}]}),
 "the-gibson": ("text_rows", "http://thegibsononmain.com/residences", {"fetch": "render", "patterns": [{"pattern": r"(?P<name>Residence \d\w) (?:(?P<beds>\d) bedroom|Studio) \| (?P<baths>[\d.]+) bathroom \| (?P<sqft>[\d,]+) sqft(?: \((?P<avail>Available [^)]+)\))?"}]}),
 "global-village-apartments": ("text_rows", "https://globalvillageapts.com/", {"patterns": [{"pattern": r"\$(?P<price>[\d,]+)/month for a (?P<name>second-floor studio|third-floor studio with vaulted ceilings)", "beds": 0, "label": "Studio ({name})"}]}),
 "raymer-historic-1115-brown": ("text_rows", "https://raymerhistoricapartments.com/upcoming-availables", {"patterns": [{"pattern": r"(?P<beds>\d) (?:bedroom|BR)[^$]{0,80}\$(?P<price>[\d,]+)", "name": "Apartment"}], "empty_label": "manager page lists no open apartment"}),
 "835-main": ("text_rows", "https://bwparks.com/property/", {"urls": ["https://bwparks.com/property/", "https://bwparks.com/property/page/2/"], "price_basis": "listed_unit", "note": "listed unit (price for this unit only); all utilities and Wi-Fi included",
    "patterns": [{"pattern": r"835 Main St\. Apt\. #?(?P<name>\d+) Lafayette,? IN \d{5} \$(?P<price>[\d,]+)", "label": "Apt {name}", "beds": 1, "baths": 1}], "empty_label": "no unit at 835 Main St listed today"}),
 "historic-downtown-apartments-ii": ("text_rows", "https://bwparks.com/property/", {"urls": ["https://bwparks.com/property/", "https://bwparks.com/property/page/2/"], "price_basis": "listed_unit", "note": "listed unit (price for this unit only)",
    "patterns": [{"pattern": r"1123 Main St(?:reet)?\.? (?:Apt\.|Unit)? ?#?(?P<name>\w+),? Lafayette,? IN \d{5} \$(?P<price>[\d,]+)", "label": "Apt {name}"}], "empty_label": "no unit at 1123 Main St listed today"}),
 "419-vine-morris-rentals": ("text_rows", "http://www.morrisrentals.com/bedrooms-2", {"patterns": [{"pattern": r"419 (?:S\.? |South )?Vine[^$]{0,120}\$(?P<price>[\d,]+)", "name": "419 Vine"}], "empty_label": "manager page lists no open apartment"}),
}
HP = {"prospect-hill-apartments": ("http://www.prospecthillapartmenthomes.com", "Prospect Hill Apartments"), "river-walk-apartments": ("http://www.riverwalkapartmenthomes.com", "River Walk Apartments"),
 "beau-jardin-apartments": ("http://www.beaujardinapartments.com", "Beau Jardin"), "nobb-hill-apartments": ("http://www.nobbhillapartments.com", "Nobb Hill Apartments"), "mayfair-village-apartments": ("https://www.mayfairvillageapartments.com", "Mayfair Village"),
 "peppermill-village-apartments": ("http://www.peppermillvillageapartments.com", "Peppermill Village"), "south-street-lofts": ("http://southstreetlofts.com", "South Street Lofts"), "the-bluffs-apartments": ("https://www.thebluffsapartmenthomes.com", "The Bluffs"),
 "regency-springs": ("http://www.regencyspringsapartmenthomes.com", "Regency Springs Apartments"), "the-armory-lofts": ("http://thearmoryapartmenthomes.com", "The Armory"), "valley-tower": ("https://www.valleytowerapartmenthomes.com", "Valley Tower")}
S.update({k: ("text_rows", u + "/floorplans/", {"fetch": "auto", "need": "sq ft", "patterns": [{"pattern": r"(?:Floor plans at " + n + r"(?: Apartments?| Apartment Homes)?|now|Waitlist|, \d{4}|\d/\d+\.) (?P<name>(?:(?!·|Lease)\S+ ){1,7}?)(?:(?P<beds>\d) Bedrooms?|Studio) · (?P<baths>[\d.]+) Baths? · (?P<sqft>[\d,]+) sq ft(?: approx\.)?(?: · \$(?P<price>[\d,]+)/month)?(?= · (?P<avail>Join Waitlist|No units available right now|Available (?:now|\w+ \d+, \d{4}))?)"}]}) for k, (u, n) in HP.items()})
WH = {"120-flats": ("120flats", "120-flats1"), "231-flats": ("231flats", "blackbrid-farms-apartments-iv"), "blackbird-farms": ("blackbirdfarms", "blackbird-farms-i0"), "mccormick-manor": ("mccormickmanor", "blackbird-farms-ii0"), "lindberg-lofts": ("lindberglofts", "blackbird-farms-iii0"), "burberry-place-apartments": ("burberryplace", "burberry-place-apartments")}
WP = [{"pattern": r"(?:\) |details |Contact Us |units? )(?P<name>(?:(?!\$|Sqft|\(img|details|Contact)\S+ ){1,9}?)(?:(?P<beds>\d) Beds?|Studio) / (?P<baths>[\d.]+) Baths? / (?P<sqft>[\d,]+)(?: - [\d,]+)? Sqft(?: \$(?P<price>[\d,]+)(?:\.\d\d)?(?: - \$(?P<price_hi>[\d,]+)(?:\.\d\d)?)?)?"}]
WP = [dict(WP[0], pattern=WP[0]["pattern"].replace("Sqft(?: ", "Sqft ")[:-2]), dict(WP[0], pattern=WP[0]["pattern"].split("Sqft(?:")[0] + r"Sqft(?! \$)", price_basis="base")]
assert all(__import__("re").compile(x["pattern"]) for x in WP)
S.update({k: ("text_rows", f"https://whlong-{a}.securecafe.com/onlineleasing/{b}/floorplans.aspx", {"fetch": "render", "price_basis": "advertised_range", "patterns": WP}) for k, (a, b) in WH.items()})
SC = {"redwood-lafayette": "byredwood/redwood-lafayette", "compass-flats": "compass-flats/compass-flats", "the-armory-lofts": "hunterarmory/armory-loft"}
S.update({k: ("text_rows", "https://%s.securecafe.com/onlineleasing/%s/floorplans.aspx" % tuple(v.split("/")), {"fetch": "render", "price_basis": "advertised_range", "patterns": WP}) for k, v in SC.items()})
RV = lambda n: ("text_rows", "https://hunterrvp.securecafe.com/onlineleasing/regency-springs/floorplans.aspx", {"fetch": "render", "price_basis": "advertised_range", "patterns": [dict(w, pattern=w["pattern"].replace("(?:\\) |details |Contact Us |units? )", n + " - ")) for w in WP]})
S.update({"regency-springs": RV("Regency Springs"), "valley-tower": RV("Valley Tower"), "prospect-hill-apartments": RV("Prospect Hill")})
# added by the final Reddit merge, 2026-12-15
_DU = r", Lafayette, IN [\d-]+ \$(?P<price>[\d,]+) / MONTH (?:(?P<beds>\d+) beds?|Studio) (?P<baths>[\d.]+) baths?(?: (?P<sqft>[\d,]+) sqft)?"
duda = lambda u, st: ("text_rows", u, {"fetch": "render", "price_basis": "listed_unit", "note": "listed unit (price for this unit only)", "patterns": [{"pattern": r"(?P<name>\d+ (?:" + st + r")[^$]{0,24}?)" + _DU}], "empty_label": "manager page lists no open apartment"})
SD = "https://smartdigs.com/availability/"
sdg = lambda rx, *u: ("text_rows", SD, {"urls": [SD] + [f"https://smartdigs.com/unit/?uid={x}&location=1" for x in u], "fetch": "render", "price_basis": "listed_unit", "note": "listed unit (price for this unit only)", "empty_label": "manager page lists no open apartment", "patterns": [
    {"pattern": r"(?P<name>(?:" + rx + r")(?:,? Apt \w+)?) Lafayette, IN \d{5} \(img: [^)]*\) Available (?P<avail>\S+) Bedrooms (?P<beds>\d+) Bathrooms (?P<baths>[\d.]+) Rent \$(?P<price>[\d,]+)\.\d\d Square Footage (?P<sqft>[\d,]+)"},
    {"pattern": r"(?P<name>(?:" + rx + r"), Apt \w+) Back to Listing (?:(?!Available).)*Available (?P<avail>\S+) Bedrooms (?P<beds>\d+) Bathrooms (?P<baths>[\d.]+) Rent \$(?P<price>[\d,]+)\.\d\d Square Footage (?P<sqft>[\d,]+)"}]})
S.update({
 "pheasant-run-apartments": ("rentcafe_cards", "https://www.pheasantrunlife.com/floorplans", {}), "shenandoah-properties": ("rentcafe_cards", "https://www.shenandoahprop.com/floorplans", {}),
 "ashley-oaks": duda("https://ashleyoaks.igcre.com/availability", "Ashley Oaks Dr"), "the-ravine": duda("https://theravine.igcre.com/availability", "Timber (?:Edge )?Trail"),
 "cross-winds-apartments": duda("https://www.crosswindslaf.com/availability", "Bayley|Winston|Windemere|Brampton"), "village-square-apartments": duda("https://www.jandgcommunities.com/village-square-apartments", "Sunburst|Cochise|Red Cloud|Tonto"),
 "portledge-commons": ("text_rows", "https://portledgeapartmentliving.com/floor-plans", {"price_basis": "advertised_from", "patterns": [{"pattern": r"(?P<name>The \w+) from \$ ?(?P<price>[\d,]+) /mo Bed (?P<beds>\d) Bath (?P<baths>[\d.]+) Sq ft (?P<sqft>[\d,]+)"}]}),
 "deerfield-commons": ("text_rows", "https://hi-deerfieldcommons.com/floor-plans/", {"patterns": [{"pattern": r"(?P<name>Digby) Bedrooms Bathrooms Square Foot Rent \S+ (?P<baths>\d) (?P<sqft>[\d,]+) \$(?P<price>[\d,]+)/month", "beds": 0}, {"pattern": r"(?P<name>\w+) Bedrooms Bathrooms Square Foot Rent (?P<beds>\d) (?P<baths>\d) (?P<sqft>[\d,]+) \$(?P<price>[\d,]+)/month"}]}),
 "reserve-at-madison-flatts": ("text_rows", "https://www.livereserveatmadisonflatts.com/floor-plans", {"fetch": "render", "note": "site prints no rent", "patterns": [{"pattern": r"one-bedroom apartments offer (?P<sqft>800)", "name": "One Bedroom (800-836 sq ft)", "beds": 1}, {"pattern": r"two-bedroom, two-bathroom floor plans offer (?P<sqft>1,000)", "name": "Two Bedroom (1,000-1,090 sq ft)", "beds": 2, "baths": 2}]}),
 "2-18-n-9th": sdg(r"(?:2|12|14|16|18) N 9th St", 748), "104-s-3rd": sdg(r"10[46] S 3rd St"), "110-126-s-3rd": sdg(r"1(?:10|14|16|20|22|26) S 3rd St"), "103-n-6th": sdg(r"103 N 6th Street"), "400-saw-mill-road": sdg(r"400 Saw Mill Road", 498),
})
# deep pass (deep_pass_a.json, proved on the page 2026-12-15)
_HB = r"(?:(?:Last Unit Available|[\w ]{1,6} Spots? Left(?: Until Sold Out!)?|Going Fast!) )?"
_HP, _HC = r" Bath (?P<sqft>[\d,]+) SF Starting at \$(?P<price>[\d,]+)", r" Bath (?P<sqft>[\d,]+) SF Call for availability"
_HN = [(r"\(img: (?P<name>(?:Murphy|Studio)[^)]{0,30})\) " + _HB + r"(?:\S{1,3} )+?1 Bed (?P<baths>[\d.]+)", {"beds": 0}), (r"\(img: (?P<name>\dx\d[^)]{0,30})\) " + _HB + r"(?:\S{1,3} )+?(?P<beds>\d) Bed (?P<baths>[\d.]+)", {}),
       (r"(?:may vary\.|Matches|Going Fast!) (?P<name>\d [xX] \d) (?P<beds>\d) Bed (?P<baths>[\d.]+)", {})]
S["hub-state-street"] = ("text_rows", "https://huboncampus.com/west-lafayette-state-street/floor-plans/", {"fetch": "render", "note": "starting price plus fees; the page does not say per person or per unit (its unit map lists single beds)",
    "patterns": [dict(k, pattern=a + _HP, price_basis="advertised_from") for a, k in _HN] + [dict(k, pattern=a + _HC, price_basis="base", note="call for availability") for a, k in _HN]})
S["the-manhattan"] = ("text_rows", "https://titanpropertymanagement.co/properties/the-manhattan/", {"price_basis": "listed_unit", "note": "Titan's page, 'listed as of 2 November 2026'; on 2026-12-15 the loaded page says fully leased",
    "prefer": {"backend": "appfolio_units", "url": TI, "params": {"address_match": ["1422 Main Street", "1422 Main St"], "split_listings": True}},
    "patterns": [{"pattern": r"as of (?P<avail>2 November 2026) (?:(?!\$).)*\$(?P<price>[\d,]+) Rent (?P<name>1422 Main Street, Unit #\w+) .{0,40}?Bed / bath (?P<beds>\d) bd / (?P<baths>[\d.]+) ba Sq ft (?P<sqft>[\d,]+)"}], "empty_label": "manager page lists no open apartment"})
out = [pin(ID[k], *v) for k, v in S.items() if k in ID]; gone = [k for k in S if k not in ID]
json.dump(out, open(D / "complex_pins.json", "w"), indent=1, ensure_ascii=False); print(len(out), "complex pins; unknown ids:", gone)
PDROP = json.load(open(D / "plan_drops.json")); GPLAN = json.load(open(D / "granite_plan_images.json"))
if "--merge" in av:
    f = D / "listing_config.json"; c = json.load(open(f)); ids = {p["objectID"] for p in out}
    c["properties"] = [p for p in c["properties"] if p["objectID"] not in ids] + out
    for p in c["properties"]:
        if not p.get("locked") and p.get("detected_rows"): p.update(locked=True, locked_from="purdue_live_verified_2026-12-15")
        if not p.get("extractor_type"): p["extractor_type"] = "dom" if p["backend"] in LA.DOM_BACKENDS else "http"   # locked_scrape needs it
        if p["objectID"] in PDROP: p["params"] = dict(p["params"], drop_images=PDROP[p["objectID"]])      # looked at on the plan sheet
        if p["backend"] == "sitemap_unit_pages": p["params"] = dict(p["params"], no_page_images=True, plan_images=GPLAN.get(p["objectID"], []))
        if p["backend"] in LA.DOM_BACKENDS: p["extractor_type"] = "dom"
        p.setdefault("source_type", "property_site")
    json.dump(c, open(f, "w"), indent=1, ensure_ascii=False); print("merged ->", len(c["properties"]), "locked", sum(bool(p.get("locked")) for p in c["properties"]))
