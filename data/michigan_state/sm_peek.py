"""SightMap embeds of DTN sites: asset name, plans, units, price basis -> cache/dtn_sightmaps.json"""
import guard; guard.install()
import json, re, time, common
M = json.load(open("cache/dtn_maps.json")); out = {}
for s, v in M.items():
    e = (v or {}).get("embed")
    if not e: continue
    if e not in out:
        try:
            h = common.http_get(f"https://sightmap.com/embed/{e}", timeout=30); a = re.search(r'https:[^"\' ]*?/app/api/v1/[^"\' ]+', h.replace("\\/", "/"))
            d = json.loads(common.http_get(a.group(0), timeout=40))["data"]; time.sleep(1)
        except Exception as x: print(s, e, "ERR", str(x)[:100]); continue
        U = d.get("units") or []; F = {f["id"]: f for f in d.get("floor_plans") or []}
        out[e] = {"api": a.group(0), "asset": (d.get("asset") or {}).get("name"), "addr": (d.get("asset") or {}).get("address"), "plans": [(f["name"], f.get("bedroom_count"), f.get("bathroom_count"), bool(f.get("image_url"))) for f in F.values()], "n_units": len(U),
                  "units": [(u.get("unit_number"), (F.get(u.get("floor_plan_id")) or {}).get("name"), u.get("price"), u.get("area"), (u.get("building") or ""), u.get("available_on"), u.get("display_price"), u.get("specials_description")) for u in U][:400], "keys": sorted(U[0]) if U else [], "sites": []}
    out[e]["sites"].append(s)
json.dump(out, open("cache/dtn_sightmaps.json", "w"), indent=1)
for e, o in out.items(): print(e, o["sites"], "|", o["asset"], "|", len(o["plans"]), "plans", o["n_units"], "units |", sorted({(u[1], u[2]) for u in o["units"]}, key=str)[:6])
