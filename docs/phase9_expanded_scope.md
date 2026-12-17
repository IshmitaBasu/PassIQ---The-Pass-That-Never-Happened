# Phase 9 expanded-data feasibility audit

## Decision

The candidate chronological international-tournament scope does **not** pass the proposed goal-count gate and is not an approved final split. Euro 2024 contains 104 scoring possession groups under the exploratory audit rules, below the planning floor of 200. Its outcome data was inspected for this feasibility audit, so it is no longer an untouched final test period. A larger or different source and a fresh evaluation design are needed; do not lower the threshold after seeing this result without a prospectively documented precision analysis and a new holdout.

## Pinned data and inventory

The audit uses StatsBomb Open Data at commit [`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`](https://github.com/hudl/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb). The pinned [source README](https://raw.githubusercontent.com/hudl/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/README.md) asks published research, analysis, or insights to credit StatsBomb and use its media-pack logo; it describes event, lineup, and selected 360 files. Consult the current terms and the [data policy](data_policy.md) before publishing derived data or assets. This audit is not a legal determination or an authorization to redistribute raw files.

The inventory checked match metadata against the complete pinned Git tree. File presence is not frame-quality verification:

| Candidate | Dates | Matches | Event files | Lineup files | 360 files |
| --- | --- | ---: | ---: | ---: | ---: |
| UEFA Euro 2020 | Jun–Jul 2021 | 51 | 51 | 51 | 51 |
| FIFA World Cup 2022 | Nov–Dec 2022 | 64 | 64 | 64 | 64 |
| UEFA Euro 2024 | Jun–Jul 2024 | 51 | 51 | 51 | 51 |
| Bundesliga 2023/24 | Aug 2023–May 2024 | 34 | 34 | 34 | 34 |
| Ligue 1 2021/22 | Aug 2021–May 2022 | 26 | 26 | 26 | 26 |
| Ligue 1 2022/23 | Aug 2022–Jun 2023 | 32 | 32 | 32 | 32 |
| African Cup of Nations 2023 | Jan–Feb 2024 | 52 | 52 | 52 | 1 |

These are only the matches in the open-data release, not complete league seasons. The full catalog inventory also includes La Liga 2020/21, MLS 2023, and women's international competitions. Different competitions and genders must not be pooled without an explicit population, transfer, and segment-evaluation plan.

## Explored international split

This split was selected for chronological international context and is now **exploratory**:

| Role | Tournament | Matches | Match-score goals |
| --- | --- | ---: | ---: |
| Train | Euro 2020, played 2021 | 51 | 142 |
| Validation | World Cup 2022 | 64 | 172 |
| Test feasibility | Euro 2024 | 51 | 117 |

Among Euro 2024's 8,102 non-shootout possession groups, 10 own-goal or ambiguous groups were excluded; 104 of the remaining 8,092 groups contained a same-team shot goal. There were 51,441 eligible pass rows and 748 positive pass rows. Multiple pass rows can share a possession, and the 104 count is **not** 748 independent goal outcomes. These exclusion rules are the same exploratory rules used in the World Cup audit; they are not yet a production label definition.

Euro 2024 lineups contain 493 distinct players with at least one position interval; 189 (38.3%) also have an interval in the proposed Euro 2020 training lineups. This is roster-level overlap, not evidence that these players have enough training actions, minutes, or matching roles. The World Cup is the validation period in this specific candidate and is not counted as training history.

All three tournament scopes have position-interval data, but entries with no position intervals include unused roster players; absence must not automatically be interpreted as missing playing time. Euro 2024 has 1,589 player-match records with position intervals and 2,275 intervals, of which 1,137 have no `to` time. Final-whistle, stoppage-time, substitution, red-card, and overlapping-interval semantics must be reconciled with event data before using minutes or roles. This audit does not calculate validated minutes or prove event-level player/role continuity.

## Provenance and reproduction

The [machine-readable audit](phase9_scope_evidence_v2/expanded_scope_audit.json) contains aggregate counts and pinned file URLs, SHA-256 hashes, and Git blob IDs for the three match metadata files, 166 lineup files, and 51 Euro 2024 event files. Downloaded files are checked against the pinned Git tree before analysis; raw event and lineup contents are not saved in that report. The initial local inventory stores match metadata under `.run/phase9-scope-inventory`, which is ignored by Git.

```powershell
uv sync --locked --extra dev
uv run --locked python scripts/phase9_scope_catalog.py --output .run/phase9-scope-inventory-new
uv run --locked python scripts/phase9_expanded_audit.py --inventory .run/phase9-scope-inventory-new --output .run/phase9-expanded-audit-new
```

These commands require network access, GitHub's API, and `curl`; they refuse to overwrite existing output directories. A pinned Git revision provides fixed source content, while recorded hashes make each audit input inspectable. The generated report is aggregate evidence, not a feature dataset or trained model.

## Remaining work

Evaluate a broader prospective scope against independent scoring-possession counts, player histories, 360 coverage, and a fresh chronological holdout. Validate event-level identities, position intervals and minutes, label semantics, and competition drift. Freeze the final scope, split, and power/precision criteria before model fitting. The present data does not justify a player-specific goal-probability release.
