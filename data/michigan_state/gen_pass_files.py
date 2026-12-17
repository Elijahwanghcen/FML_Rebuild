"""Pass records (pricing_second_pass, realtor_pass, third_pass: json + md) from double_check_results.json. Run inline by the campus agent."""
import json, collections
R = json.load(open("double_check_results.json")); MG = "Campus Community Management, MTH, Hagan, Hudgins, Cron, Prime Housing, Morleigh, DTN, Mulder, Beneicke, Choice, Red Oak, Gillespie, Greystar"
def put(name, title, rows):
    json.dump(rows, open(name + ".json", "w"), indent=1, ensure_ascii=False); c = dict(collections.Counter(r["verdict"] for r in rows))
    open(name + ".md", "w").write(f"# {title} (Michigan State, 2026-12-15/16)\n\nRun inline by the campus agent, not by a helper. Made from double_check_results.json.\n\n{c}\n\n" + "\n".join(f"- {r['name']}: {r['verdict']}. {r['notes']}" for r in rows) + "\n"); print(name, c)
put("pricing_second_pass", "Second pass, every building without a rent", R)
nos = [r for r in R if r["verdict"] in ("not_found", "not_searched", "manager_known_no_rent")]
put("realtor_pass", "Local manager pass", [dict(r, notes=f"Not on the portfolio pages or portals read in full ({MG})." if "Gillespie" not in r["notes"] and "MTH" not in r["notes"] and "Mulder" not in r["notes"] and "Choice" not in r["notes"] else r["notes"]) for r in nos])
put("third_pass", "Third pass, owner first", [dict(r, notes=("Owner or manager: %s. " % r["manager"] if r["manager"] else "No owner company on record. ") + r["notes"]) for r in nos])
