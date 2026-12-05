# PassIQ xPass and xT model card

## Release

- **Model version:** `67758888b57e`
- **Data:** StatsBomb Open Data, 2022 FIFA World Cup, source commit `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`
- **Evaluation unit:** match-grouped held-out passes
- **Intended use:** explain and compare model-estimated completion and positional-threat values for visible passing locations
- **Not intended for:** causal decision grading, player recruitment, live coaching, or claiming an unattempted pass would succeed

## Models

The xPass estimator is logistic regression over pass geometry, progression, visible-defender distance, corridor pressure, teammate count, and actor count. Missing 360 features are median-imputed with missingness indicators. Probabilities are calibrated using isotonic regression fitted only on validation matches.

The xT component is a 12×8 Markov-style grid learned only from training-match moves and shots. Attacking direction is normalized left-to-right. Candidate utility is `xPass × max(ΔxT, 0)` for the high-threat ranking; the safety-adjusted ranking applies the separately documented penalty configuration.

## Split and leakage controls

Matches are assigned before fitting: **44 training, 10 validation, and 10 test matches**. Training contains 42,273 eligible passes, validation 10,111, and test 9,868. The xPass estimator and xT grid use training matches; the calibrator uses validation matches; final metrics use test matches.

No future event, later frame, final score, inferred anonymous-player identity, validation label, or test label is used as a pre-decision feature. Pre-event game state is created from ordered prior goals.

## Held-out performance

| Metric | Calibrated xPass |
| --- | ---: |
| Brier score | 0.1147 |
| Match-bootstrap 95% Brier interval | 0.1046–0.1232 |
| Log loss | 0.3638 |
| ROC-AUC | 0.8135 |
| Expected calibration error | 0.0110 |

The constant training-rate baseline has Brier score 0.1435 and log loss 0.4616 on the same test rows. Calibrated xPass reduces Brier score by 20.0% relative to that baseline.

## Segment performance

| Segment | Rows | Completion rate | Brier | Log loss |
| --- | ---: | ---: | ---: | ---: |
| Drawing | 4,377 | 0.8197 | 0.1194 | 0.3762 |
| Leading | 2,827 | 0.8500 | 0.1030 | 0.3327 |
| Trailing | 2,664 | 0.8123 | 0.1195 | 0.3766 |
| Short, under 15 units | 4,077 | 0.8433 | 0.1194 | 0.3842 |
| Medium, 15–30 units | 4,033 | 0.8879 | 0.0887 | 0.2892 |
| Long, 30+ units | 1,758 | 0.6462 | 0.1636 | 0.4879 |

Long passes are the weakest reported distance segment. Segment tables are diagnostic rather than proof of equal performance across teams, roles, or tactical systems.

## Limitations and responsible use

- Training examples are selected actions; hypothetical alternatives may differ from that distribution.
- One 360 snapshot cannot show movement, body shape, communication, intent, or future defensive reaction.
- Most hypothetical receivers are anonymous.
- The xT grid is coarse and values nearby endpoints identically when they share a cell.
- Completion and threat estimates are not goal probabilities and do not establish counterfactual outcomes.
- Performance is specific to the pinned World Cup release and should be re-evaluated before transfer to another competition.

## Reproducibility

Run `uv run --locked passiq phase8-package` after producing the pinned real-data model release. Machine-readable findings and all output hashes are stored in `reports/phase8/`. Run `uv run --locked passiq verify-phase8` to verify both input and output artifacts, or add `--outputs-only` in a checkout containing only the published showcase package.
