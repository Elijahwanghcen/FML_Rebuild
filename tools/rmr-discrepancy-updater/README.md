# tools/rmr-discrepancy-updater

Rate My Rent discrepancy updater (v4 matcher in `discrepancy_updater.py`; previous matcher kept as `discrepancy_updater.v3_1030.py`).

Auth: `mcp_client.py` reads the RMR MCP config from `~/.claude.json` in-process and never prints or writes the key. Do not commit `~/.claude.json`, Algolia keys, MCP keys, cookies, run output, or approval files.

# RMR discrepancy updater (dry-run first)

    # 1) dry run (re-reads live RMR through read-only MCP tools, then plans)
    python3 discrepancy_updater.py --refresh-live \
      --scrape ../../data/ut_austin/out/flat_units_<date>.json --scrape-date YYYY-MM-DD \
      --run-log /path/to/scraper/output/run_log.txt
    # -> runs/<date>/review.md (for Elijah), plan.json (exact MCP calls + calls_sha256), approval.TEMPLATE.json, updater.log

    # 2) ONLY after Elijah approves review.md: copy approval.TEMPLATE.json -> approval.json, fill approved_by/approved_at
    #    (op_ids: null = all, or a list of op_id values to apply a subset), then:
    RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 discrepancy_updater.py --apply \
      --plan runs/<date>/plan.json --approval runs/<date>/approval.json [--only building-id ...] --out runs/<date>

Apply re-reads each building before writing and skips any call whose live values changed since the plan
(drift), never retries a write, stops on the first write error, pauses 3 s between writes, caps at 400 writes,
and logs every call to runs/<date>/applied.jsonl (re-running skips calls already applied).
mcp_client.py reads the rmr MCP auth from ~/.claude.json in-process and never prints or writes it; non-read tools
are refused unless allow_write=True (only the guarded apply path sets it).

## 2026-10-30 policy (Elijah)
- Never removes. Live plans missing from the scrape get availability "No longer advertised" (held if >8 or >40% of a building would flip; failed/empty buildings untouched).
- Availability normalized to Available / Limited / Sold Out / Waitlist / No longer advertised; unclear site text keeps the live value. Raw text -> class table in runs/<date>/availability_map.md and updater.log.
- Layout images that differ are replaced by default (--no-refresh-images to only fill blanks); never blanked.
- plan.json is grouped into per-building batches; approvals/<building>.TEMPLATE.json carries that batch's sha256.
  Apply ONE building: copy the template to approvals/<building>.json, fill approved_by/approved_at, then
  RMR_APPLY_CONFIRM=I_REVIEWED_THE_PLAN python3 discrepancy_updater.py --apply --plan runs/<date>/plan.json --only <building> --approval runs/<date>/approvals/<building>.json

## 2026-11-10 matcher changes (backup of the previous version: discrepancy_updater.v3_1030.py)
- Suffix normalization: "(Shared Bedroom) [Per Installment/Person]" == "(Shared)", "(Private Double) (Shared Bedroom)" == "(Private Double)".
- Price-point matching (Rambler): a name+sqft that appears more than once is paired by exact price, then by price order; team '-2/-3' copies follow their original.
- A "-SHARED" plan is never matched to a non-SHARED one, by any pass (including an objectID collision).
- Regents West 24th/26th: plan-code matching that ignores sqft; duplicate move-in rows collapsed to one row per code (latest term wins).
- Exact duplicate scrape rows (same name/size/price/availability/image) are collapsed for every building.
- Live team duplicates (identical copy, or a "(Shared Bedroom) [Per Installment/Person]" copy of a plan) are noted, never flipped and never removed.
- Extra passes: unit number (unique both sides), beds+sqft+price (renamed units: Texan Pearl, Preservation Square).
- Scraper placeholder rows ("(no public pricing found)", "... not found on rates page") are never turned into adds or hides; a building with only placeholders is left as-is, and a building with some placeholders gets no hides/adds/bring-backs.
- A scrape with rows but no prices while live has 3+ priced plans is treated as degraded and left as-is.
- Held buildings' batches carry held_building=true and refuse --apply unless the approval file has override_held: true.
- runs/<date>/review_notes.md, held_recommendations.json and held_extra.md are optional hand-written inputs to review.md / held-buildings.md.
