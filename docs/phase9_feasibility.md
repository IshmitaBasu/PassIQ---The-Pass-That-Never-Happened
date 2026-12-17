# Phase 9 feasibility and identity audit

## Decision: no-go for a player-specific goal-probability release on this dataset alone

The 2022 World Cup release is suitable for auditing and exploratory baseline research, but it does not support a credible held-out player-skill-adjusted goal-probability comparison or player-level finishing estimates on its own. In the existing test split there are only **22 scoring possessions across 10 matches**; 122 ranked pass rows precede those goals, but multiple passes can belong to the same possession and must not be treated as independent goals. Only 23 of 428 identified shooters took ten or more shots across the tournament. These counts do not establish a formal power calculation; they motivate a conservative no-go for a promoted player-specific model.

The current data also cannot identify hypothetical receivers in 360 frames. The 7,085 confidently associated recorded passes identify the recorded recipient through the event and geometric association; this does not identify other visible actors. A candidate-specific, named-player comparison therefore remains out of scope without an independently verified identity source.

## Reproducibility and boundaries

Run `uv run --locked python scripts/phase9_feasibility.py` after producing the full pinned World Cup artifacts. The script checks all 64 raw event-file hashes and the match metadata hash against `manifests/source_data.json`, checks match IDs against `manifests/splits.json`, and reports hashes for the split and ranking inputs. This is a descriptive audit, not a feature-building or modeling pipeline.

- Source revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
- Split manifest SHA-256: `4b8a620fa5f54e8ea2e1ec9b17390f5173046c9ea192e18faa91f98fa683e68a`.
- Full decision-rankings SHA-256: `a9a569183fd5360ca88cbdfa65dc5ee94b7f10058c8ebebb0b6320cec19bfd19`.
- The split is the existing seeded 44/10/10 match split, not a chronological or competition-transfer evaluation. It is an audit reference, not an approved Phase 9 evaluation design.

## Possession and outcome coverage

All 234,637 raw events contain both possession and possession-team IDs. The existing normalized `events.parquet` retains possession but not possession-team ID, and the pass table does not retain possession ID; a future pipeline must preserve and validate both before labeling outcomes.

For this audit, a group is `(match, period, possession)`. Exclude shootouts, groups with missing or inconsistent possession-team ID, and groups containing an own-goal event. An eligible pass belongs to the possession team. A positive row is an eligible pass with a **later** shot goal by that team in the same group. These are exploratory label rules, not a production definition of all goals.

| Existing split | Eligible possessions | Scoring possessions | Eligible pass rows | Positive pass rows | Ranked pass rows | Positive ranked rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train, 44 matches | 7,668 | 127 | 44,259 | 864 | 36,915 | 733 |
| Validation, 10 matches | 1,810 | 17 | 10,533 | 151 | 8,885 | 123 |
| Test, 10 matches | 1,673 | 22 | 10,209 | 148 | 8,461 | 122 |

There are 11,154 non-shootout possession groups, including three excluded groups containing own-goal events. The source contains three `Own Goal Against` and three `Own Goal For` records; paired records are not six independent goals. Among 68,500 passes in otherwise valid non-shootout groups, 3,499 have an event team different from the possession team and are excluded from the 65,001 eligible rows. A production label must resolve and test these semantics, including restarts and own goals, instead of silently treating exclusions as negatives.

## Player and identity coverage

- All 65,001 eligible passes have a recorded passer ID; 61,301 (94.3%) have a recorded recipient ID. Recipient presence is an observed event field, not evidence that the identity is available before a pass.
- Across all matches, the median identified passer has 65 eligible passes (674 players), and the median recorded receiver has 66 (677 players). These are full-tournament descriptive counts, not training-only samples.
- Across 428 identified shooters, the median is two shots (interquartile range 1–4); 1,453 of 1,453 shots with a known player include source xG. The current normalized event table does not retain that xG.
- Across 680 players with recorded events, the median is three matches (interquartile range 2–4); none has ten. This is an appearance proxy, not minutes played. Minutes and substitution-derived exposure have **not** been validated and must be audited before rate-based skills are built.
- The pinned local release has no lineup files, and this audit does not calculate minutes or validate position/role history. The data covers one competition and season, so competition drift or cross-season transfer cannot be measured here. These are unresolved feasibility requirements, not passed checks.
- Of 10,209 eligible test passes with a known passer, 9,435 (92.4%) have a passer appearing in some training match, but only 8,138 (79.7%) have that passer in a training match on a strictly earlier date. The latter is an upper bound on usable historical coverage, not a count of sufficiently sampled players; same-date matches are conservatively excluded. Neither figure validates receiver or role coverage.
- Across 57,330 ranked events, 7,085 (12.4%) have a confident recorded-pass association. The open 360 actor table contains no reliable player IDs. Candidate-level identity coverage for hypothetical alternatives is therefore **not established**, not assumed to be 12.4%.

## Next feasibility gate

To move beyond this no-go, first specify and document a candidate expansion of StatsBomb Open Data, verify its terms and 360 availability, pin its source revision and files, and audit player identity, minutes, competition and season coverage, outcome semantics, and chronological overlap. Do not fetch or publish extra data as an implicit result of this audit. Decide on a fixed competition- and time-aware evaluation before training and reassess independent goal counts and uncertainty. See the [evaluation plan](phase9_evaluation_plan.md).
