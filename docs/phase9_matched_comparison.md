# Phase 9: matched passer-history comparison

Status: exploratory, not a release-quality evaluation. This follows the earlier [unmatched prototype](phase9_skill_prototype.md).

## Method

Both logistic models are trained on the same 83,170 eligible training passes with prior passer history from the 2018 World Cup and Euro 2020. The matched context model uses location and time only; the history model adds the same passer-history features used in the original prototype. Both use the same fitting procedure and are evaluated on identical history-available rows. Histories use training matches on strictly earlier dates, excluding same-day, validation and feasibility matches. Models are not post-hoc calibrated.

The target is a later same-possession team shot goal, not the outcome of an alternative pass. The exploratory cohort excludes own-goal or ambiguous possessions based on later events and is not directly deployable. The feasibility period has already been inspected and cannot serve as an untouched final test. Results are pass-row weighted; positive rows from the same possession are correlated.

## Results

Lower Brier score and log loss are better. The gains below are small.

| Matched evaluation | Matches | Pass rows | Positive possessions | Context Brier | History Brier | Context log loss | History log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| World Cup 2022 validation | 63 | 36,283 | 120 | 0.018973 | 0.018963 | 0.094923 | 0.094491 |
| Mixed feasibility | 64 | 10,334 | 75 | 0.018606 | 0.018592 | 0.091963 | 0.091682 |

The 95% match-bootstrap interval for history-minus-context Brier is approximately [-0.0000400, 0.0000129] in validation and [-0.0000358, 0.0000060] in feasibility. Both include zero; log-loss intervals also include zero. These intervals are descriptive, conditional on the fitted models and observed data, and do not account for model selection, training uncertainty or domain transfer. They do not establish that the history features improve performance. Calibration quintiles in the [full report](phase9_skill_matched_evidence/skill_prototype_report.json) show underprediction in several higher-risk bins; they are descriptive and not proof of acceptable calibration.

| Feasibility segment | Matches with history | Pass rows | Context Brier | History Brier | Context log loss | History log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AFCON 2023 | 22 | 2,561 | 0.019280 | 0.019292 | 0.091577 | 0.091845 |
| Bundesliga 2024 subset | 18 | 3,540 | 0.020439 | 0.020407 | 0.100738 | 0.100064 |
| Copa América 2024 | 24 | 4,233 | 0.016666 | 0.016650 | 0.084857 | 0.084573 |

AFCON has a small observed regression in both scores; the other two segments have small improvements. These segment numbers are exploratory, sparse and not individually uncertainty-tested. All 10,334 matched feasibility passes account for only 11.8% of the 87,569 eligible feasibility passes; this comparison does not establish performance for the rest. No anonymous 360 teammate is assigned a player identity.

## Decision and reproduction

Do not promote the history model based on this evidence. A release evaluation needs broader relevant earlier player histories, a predefined matching and evaluation protocol, a genuinely untouched test set, credible precision and competition-level analysis, and a pre-event cohort that does not use future information for inclusion. A null result remains a valid finding.

With a fresh pinned inventory, run `python scripts/phase9_skill_prototype.py --inventory .run/phase9-scope-inventory-v2 --output .run/phase9-skill-matched-new --evidence .run/phase9-skill-matched-evidence-new`. Network access is required and existing directories are not overwritten. The full report records source and code hashes, calibration bins, bootstrap intervals and subgroup metrics. Generated models remain local, and the live app is unchanged.
