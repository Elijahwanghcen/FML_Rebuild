# Completeness: The Ohio State University

Reference buildings: 33
Roster rows: 187
Reference names absent from the roster: 3

## Causes

- **ranked_below_cut** (3): A real building can rank below the top-N cut (small condo, few reviews, no Reddit). Pinned and ADD buildings are unioned into the enrich set after the cut. campus_completeness.py reports every reference name that the cut dropped.

## Missing

- Kendall Park [n/a] cause `ranked_below_cut`
- Luxe 88 [n/a] cause `ranked_below_cut`
- The District at Tuttle [n/a] cause `ranked_below_cut`
