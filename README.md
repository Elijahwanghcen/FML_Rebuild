# FML Rebuild

Campus apartment-listing rebuild for UT Austin, Texas A&M, and later campuses.

FML Rebuild stands alone: it scrapes every campus (UT's 145 FML_Data buildings included, matched row for row on
2026-11-30), finds building photos, and updates Rate My Rent through its own guarded tools. FML_Data is no longer
needed to run it.

| Task | Doc |
|---|---|
| Collect one or several new campuses (data only, the prompt to paste) | [docs/NEW_CAMPUS_COLLECT_PROMPT.md](docs/NEW_CAMPUS_COLLECT_PROMPT.md) |
| Bring a new university onto Rate My Rent, start to finish | [docs/NEW_CAMPUS_RUNBOOK.md](docs/NEW_CAMPUS_RUNBOOK.md) |
| Weekly refresh, add a building, propose site updates | [docs/GROKBOT_HANDBOOK.md](docs/GROKBOT_HANDBOOK.md) |
| Discovery rules / enrichment rules | [docs/PLAYBOOK_1_DISCOVERY.md](docs/PLAYBOOK_1_DISCOVERY.md), [docs/PLAYBOOK_2_ENRICHMENT.md](docs/PLAYBOOK_2_ENRICHMENT.md) |

**Start here if you are a Grok Bot maintaining an existing campus's listing scrape, adding a building, or preparing a Rate My Rent review:** [docs/GROKBOT_HANDBOOK.md](docs/GROKBOT_HANDBOOK.md). Discovery and enrichment rules stay in the playbooks that handbook links to.

## Scrape archive

`tools/scrape_archive/` saves every scrape and catalogues what changed between runs. A run that only refreshes some listings does not drop the rest: the master keeps last-seen values, `first_seen`, `last_seen`, and `last_changed`.

```bash
python3 -m tools.scrape_archive ingest --campus ut-austin --input scrape.csv
python3 -m tools.scrape_archive rebuild-history --campus ut-austin --fml-data /path/to/FML_Data
```

The archive is written to `tools/scrape_archive/output/` (not committed). `upload_plan.json` there maps each file to a path under the Google Drive folder `FML Scrape Archive`. Details, the change rules, and the optional Drive uploader are in `tools/scrape_archive/README.md`.
