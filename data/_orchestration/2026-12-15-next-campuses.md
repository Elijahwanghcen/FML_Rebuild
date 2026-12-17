# Next campuses (Elijah, 2026-12-15). Start at 3:40 pm, not before (usage limit).
Run docs/NEW_CAMPUS_COLLECT_PROMPT.md for four new campuses, same setup as data/_orchestration/2026-12-15-campus-agent-brief.md:
University of Washington Seattle (`washington`), New York University (`nyu`), Penn State Main Campus (`penn_state`),
Michigan State (`michigan_state`). One agent per campus; main session runs Reddit (lanes_2026-12-15.sh, shared quota gate).
Elijah also named Minnesota Twin Cities: already collected today (253 buildings, 167 ready with rent). Do not redo it; it only
needs its second refresh (Dec 16 or later).
Rules learned today, add to the agents' brief:
- WebSearch is limited to 200 per session for all agents. When used up, never search Bing in a browser or with curl: mark `not_searched`.
- Sites that 403 scripts may be read in the shared scrape browser at normal speed; stop at any CAPTCHA or bot check (Elijah: yes).
- $30 Google cap per campus (raised from $25 by Elijah, 2026-12-15 9:40 pm). No listing sites. Read robots.txt and the notice of any brokerage / MLS page before using it.
- `discover_reddit.py <slug> --batch`, then reddit_aliases.py, and read the applied aliases by eye (no manager or brand names).
- Count `reddit_threads` on whole names only. Read feeds past page 1. Local only: no push, commit or publish.
First: check old answers still coming in from florida, uiuc, purdue, fiu (decisions applied 2026-12-15; verify counts).
