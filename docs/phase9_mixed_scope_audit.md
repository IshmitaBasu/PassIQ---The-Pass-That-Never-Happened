# Phase 9: mixed-competition feasibility audit

Status: exploratory only; not a validated player-skill model or an untouched test set.

The audit expands earlier-match player history to the 2018 World Cup and Euro 2020, uses the 2022 World Cup as a chronological validation period, and inspects AFCON 2023 (played in 2024), Copa América 2024, and the 2024 portion of the 2023/24 Bundesliga as a feasibility period. This selection mixes international and club football. Its pooled results do not establish performance within any competition or across those populations.

| Feasibility competition | Matches | Qualifying scoring possessions | Active lineup IDs seen in training lineups | Matches with a 360 file |
| --- | ---: | ---: | ---: | ---: |
| AFCON 2023 | 52 | 114 | 28 / 512 | 1 |
| Copa América 2024 | 32 | 69 | 39 / 339 | 0 |
| Bundesliga 2024 subset | 18 | 54 | 49 / 295 | 18 |
| Total | 102 | 237 | Not pooled: players can appear in more than one competition | 19 |

The pooled 237 scoring possessions exceed the previously proposed planning floor of 200, but only after combining different populations; the floor is not evidence of statistical power or predictive performance. The outcome rule excludes own-goal and ambiguous possessions. Lineup overlap is an optimistic upper bound: a lineup position interval does not establish adequate previous passing or shooting history, verified minutes, or identity at an individual event.

Among the feasibility matches with a 360 file, 42 scoring possessions have an eligible pass with a matching frame and at least one visible non-actor teammate, all in the Bundesliga subset. The AFCON file contains one eligible matched pass in this audit and no qualifying positive possession. This simple frame check does not establish that the full Decision Room pipeline can rank these passes. The 19 matches with a 360 file also fall below the existing planning floor of 30 held-out matches. Players in the 360 freeze frame remain anonymous; roster overlap cannot be used to assign their identities.

The feasibility outcomes have been inspected, so this period is no longer an untouched final test. Before release, identify a genuinely untouched evaluation set, predefine population-specific analyses and uncertainty/precision, establish sufficient earlier player-event history, and evaluate against the context-only baseline. Do not infer named receivers or represent expected threat or passing success as goal probability. The existing app remains unchanged.

## Reproducibility

The source is StatsBomb open data, pinned at commit `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. Match metadata, lineup, event and available 360 payloads were verified against the pinned Git tree. The derived [audit report](phase9_mixed_scope_evidence/mixed_scope_audit.json) records SHA-256 and Git blob hashes; no raw match files are included in the report. Source data attribution and publication requirements are noted in [the expanded-scope audit](phase9_expanded_scope.md).

Run the catalog with `python scripts/phase9_scope_catalog.py --output .run/phase9-scope-inventory-v2`, then run `python scripts/phase9_mixed_scope_audit.py --inventory .run/phase9-scope-inventory-v2 --output .run/phase9-mixed-scope-audit`. Outputs must use fresh directories. Both commands require network access to the pinned source.
