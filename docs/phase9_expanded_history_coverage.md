# Phase 9: expanded player-event history coverage

Status: exploratory coverage audit, not a skill model or release evaluation. This follows the [mixed-scope feasibility audit](phase9_mixed_scope_audit.md).

We counted recorded passers' actions from 115 strictly earlier training matches (2018 World Cup and Euro 2020) and checked 102 feasibility matches (AFCON 2023, Copa América 2024, and the 2024 Bundesliga subset). The 2022 World Cup validation period and all feasibility matches were excluded from the history. The data source and each input event file are pinned and verified against the source Git tree; hashes are in the [machine-readable report](phase9_history_coverage_evidence/expanded_history_coverage.json).

| Feasibility competition | Eligible recorded passes | Passes with at least 1 prior pass | Passes with at least 50 prior passes | Passes with at least 10 prior shots |
| --- | ---: | ---: | ---: | ---: |
| AFCON 2023 | 39,140 | 2,469 (6.3%) | 1,908 (4.9%) | 0 (0.0%) |
| Copa América 2024 | 24,782 | 3,924 (15.8%) | 3,145 (12.7%) | 181 (0.7%) |
| Bundesliga 2024 subset | 18,872 | 3,397 (18.0%) | 2,996 (15.9%) | 372 (2.0%) |
| Pooled | 82,794 | 9,790 (11.8%) | 8,049 (9.7%) | 553 (0.7%) |

Thus 73,004 of 82,794 eligible passes (88.2%) have no eligible prior passing action in this particular training scope and would need a context-only fallback under the existing prototype's availability rule. This is not a claim that those players lack football experience: only the selected open-data matches were checked. The thresholds are descriptive, not validated minimum samples; having 50 passes does not prove a reliable skill estimate. The pooled result combines distinct populations and does not establish transfer across competitions.

Eligible passes use the existing exploratory player-history definition: identified passers, periods 1–4, non-set-piece passes with usable origin, endpoint and length. Prior shots require a recorded player and valid StatsBomb xG. Eligible evaluation passes exclude passes with missing identity or fields and are not the same denominator as all possession passes in the earlier goal audit. Counts are pass-weighted, not counts of independent players or scoring possessions. Player-match snapshot coverage is available in the JSON report. These counts do not validate position intervals, minutes, player identity at every frame, or the skill estimates themselves.

## Decision and next step

The current scope supports a cautious prototype with an explicit missing-history indicator and context-only fallback, but its low coverage makes broad claims or app integration inappropriate. Investigate broader, properly licensed **earlier** player-event history, separately for the intended populations, before freezing a new scope and an untouched final evaluation. Do not select or lower sample thresholds after observing model performance. The prior feasibility period has already been inspected and remains exploratory. Anonymous 360 teammates cannot be assigned named-player features.

To reproduce, first build a fresh inventory as described in the mixed-scope audit, then run `python scripts/phase9_expanded_history_coverage.py --inventory .run/phase9-scope-inventory-v2 --output .run/phase9-expanded-history-coverage-new`. Network access is required and the script refuses to overwrite an existing output directory. The report contains derived counts and source checksums, not raw event files.
