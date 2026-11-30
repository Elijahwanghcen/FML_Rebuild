# CLAUDE_WEEKLY.md — Weekly Refresh Run

## What this is
The one-time build phase (see CLAUDE_BUILD.md) already produced `properties_config.json` and the extractors in `extractors/`. This file governs the **recurring weekly refresh** — a cheap, deterministic re-scrape, not a rebuild.

## Your job
1. Run `run.py`. It reads `properties_config.json`, calls the existing extractors (`extractors/http_extractors.py` for plain-HTTP backends, `extractors/dom_extract.js` for Playwright/DOM backends), and writes a fresh `output/advertised_prices.csv`.
2. **Do not write new extractors or "improve" existing ones on a routine run.** If a property fails, log it and move on — do not attempt to reverse-engineer a new approach for that site mid-run. Backend/extractor changes belong in a separate build session using CLAUDE_BUILD.md, not here.
3. **Do not touch properties or rows outside `properties_config.json`.** This run only refreshes what the build phase already mapped.

## Handling failures (this run should stay cheap — don't burn tokens debugging)
- If a source 404s, times out, or returns unexpected structure: log it as a failure with the error, keep last week's value in a `stale` note if useful, and continue to the next property. Do not retry aggressively or fall back to agentic browsing.
- If a Cloudflare or bot-wall site (Quarters, Skyloft, 1883, or similar) now shows an **interactive CAPTCHA** rather than passing automatically: log it as `blocked_manual_review_needed` and stop touching that property for this run. Do not attempt to solve it.
- If a shared-source property (see `scrape_source_id` in the config) fails, mark all rows sharing that ID as failed together — don't scrape the shared source multiple times trying to recover.

## Output
- Overwrite/append to `output/advertised_prices.csv` using the same schema as the build phase (`property_name, address, unit_or_floorplan_label, beds, baths, sqft, base_rent, total_price_with_mandatory_fees, price_basis, concessions_raw, concessions_type, concessions_value, availability, source_url, source_type, price_status, scraped_at`).
- Write a short `output/weekly_run_log.md`: timestamp, row count, count of failures/blocked properties, and a list of any property whose price changed by more than a reasonable threshold since last run (flag big swings for a human glance, don't investigate them yourself).

## When to stop and ask me
- Any property newly shows an interactive CAPTCHA.
- A backend's data structure appears to have changed (extractor runs but output looks malformed/empty for many rows at once — possible site redesign).
- Failure rate for this run is unusually high compared to past runs.

## Explicitly not this file's job
- Resolving new property websites.
- Fingerprinting new backends or writing new extractors.
- Deciding whether concessions-as-images should be OCR'd.
- Any judgment call about data quality beyond flagging it — that's for CLAUDE_BUILD.md sessions or for me.
