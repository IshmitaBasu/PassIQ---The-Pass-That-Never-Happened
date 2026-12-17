# Phase 9: exploratory passer-history model

Status: research prototype only; not approved for deployment or a claim that player skill causes goals. The model predicts whether the team in possession scores later in the same possession after a recorded pass; it does not rank hypothetical receivers or estimate a pass's causal effect.

## Design

The context-only logistic model is fitted on all eligible training pass rows from the 2018 World Cup and Euro 2020. A separate logistic model is fitted on the subset of those rows whose recorded passer has usable earlier passing history. Its inputs include the same location and time context, prior context-adjusted completion and completed x-displacement summaries, and log prior-action count. The summaries use the existing exploratory shrinkage and context adjustment in [player history](phase9_player_history.md). All histories, including histories used during training, use only training matches on strictly earlier dates; same-day matches, validation and feasibility matches are excluded. If no history is available, the combined prototype returns the context model's prediction exactly. Both models use fixed regularization and are uncalibrated; no tuning or post-hoc calibration was performed in this comparison.

The 2022 World Cup is an exploratory validation period. The feasibility period mixes AFCON 2023, Copa América 2024 and the 2024 Bundesliga subset. It was inspected in earlier audits and is **not an untouched final test**. The cohort excludes own-goal or ambiguous possessions based on later events and is therefore not a deployable pre-event cohort. Repeated pass rows share possession outcomes. No 360 candidate identities are inferred.

## Results

Lower Brier score and log loss are better. The metrics are pass-row weighted and differences are small.

| Split | Matches | Pass rows | Positive pass rows | Context Brier | History with fallback Brier | Context log loss | History with fallback log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 validation | 64 | 65,001 | 1,163 | 0.017552 | 0.017539 | 0.089340 | 0.088850 |
| Mixed feasibility | 102 | 87,569 | 1,214 | 0.013620 | 0.013616 | 0.071217 | 0.071117 |

There are 199 distinct positive possessions represented by eligible positive pass rows in the feasibility comparison. This differs from the earlier audit's 237 scoring possessions, which also includes scoring possessions without an eligible pass before the goal; neither figure should be confused with the 1,214 correlated positive pass rows.

Only 10,334 / 87,569 feasibility rows (11.8%) have available passer history. On the other 77,235 rows, the two predictions and metrics are identical by construction. In the history-available subset, Brier was 0.018625 for context and 0.018592 for the history model. The competition-level and calibration results appear in the [full report](phase9_skill_prototype_evidence/skill_prototype_report.json). The match-bootstrap 95% interval for overall feasibility Brier difference (history minus context) is approximately -0.00000722 to -0.00000085; the corresponding validation interval spans zero. These descriptive intervals do not account for model selection, training uncertainty, multiple analyses or domain transfer, and the feasibility results were already inspected.

The models above were trained on different populations: context on all training rows, history model on the available-history subset. Therefore even a better score cannot be attributed to the skill features alone; subgroup selection and other differences may explain it. A subsequent [matched-training ablation](phase9_matched_comparison.md) found small, uncertain aggregate gains and an AFCON regression. Neither result satisfies the prespecified release-quality gate; a genuinely untouched prospective evaluation remains needed.

## Reproduction

Use the fresh pinned inventory described in [the history coverage audit](phase9_expanded_history_coverage.md), then run `python scripts/phase9_skill_prototype.py --inventory .run/phase9-scope-inventory-v2 --output .run/phase9-skill-prototype-new --evidence .run/phase9-skill-prototype-evidence-new`. Network access is required and existing directories are not overwritten. The model file is generated locally and is not part of the deployed app. The report records source and code hashes, segment metrics and calibration bins. Source data attribution requirements are documented in [the expanded-scope audit](phase9_expanded_scope.md).
