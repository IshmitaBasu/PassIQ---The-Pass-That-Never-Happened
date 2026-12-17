# Phase 9 Step 3: exploratory context-only baseline

## Result and status

An exploratory model has been fitted and evaluated, but it does **not** pass the Phase 9 promotion gate. On the chronological held-out World Cup split, the calibrated context model had a Brier score of **0.015891** and log loss of **0.083001**, compared with **0.015874** and **0.082699** for a constant training-rate baseline. Lower is better for both. The paired match-bootstrap 95% interval for context minus constant Brier score is **−0.000034 to +0.000067**; it spans zero. These results do not establish an improvement.

The test set has only **31 positive possessions in 12 matches**. The previously proposed promotion floor is 200 scoring possessions across 30 matches, and the evaluation plan also requires a prospective expanded-scope split and power or precision analysis. The split and model were chosen after the earlier feasibility audit, so these results are exploratory rather than a prespecified final test. Do not deploy the model or use its scores as validated goal probabilities.

## Data, target, and exclusions

The script uses the 64 pinned World Cup raw event files and verifies their checksums and match metadata against the source manifest. A row is a non-shootout recorded pass made by the possession team. Its exploratory label is one when that team scores a shot goal later in the same `(match, period, possession)` group. It excludes groups with missing or inconsistent possession-team identifiers or an own-goal event. The latter exclusion depends on a later outcome and therefore causes selection unavailable at prediction time: this cohort is **not deployment-ready**. Labels, restarts, own goals, period boundaries, and missing records require further validation before a production baseline.

| Chronological split | Match dates | Matches | Eligible pass rows | Positive pass rows | Positive possessions represented |
| --- | --- | ---: | ---: | ---: | ---: |
| Train | 20–30 Nov 2022 | 40 | 39,226 | 717 | 85 |
| Validation | 1–4 Dec 2022 | 12 | 12,259 | 228 | 31 |
| Test | 5–18 Dec 2022 | 12 | 13,516 | 218 | 31 |

Multiple positive pass rows may share one possession; the independent scoring-possession count is the relevant warning about sparse outcomes. Matches on a calendar date are assigned together. This split is chronological within a single tournament, not an external-competition evaluation.

## Model and evaluation

The input features are the source event's pass-origin x and y, minute, second, and period. The pipeline uses training-only median imputation, scaling, and logistic regression. A separate logistic calibration layer is fitted only on validation predictions. The constant comparison is the training-row goal rate (1.828%); the test-row rate is 1.613%. No recorded recipient, pass endpoint, completion, final score, player-skill feature, or later event enters the model inputs. The pass event itself is observed, so the model estimates an observational pre-pass context, not a candidate-specific alternative or a causal outcome.

Test calibration quintiles had mean predictions of 1.51%, 1.69%, 1.88%, 2.11%, and 2.68%, versus observed row rates of 1.18%, 1.59%, 2.11%, 1.33%, and 1.85%, respectively. These are row-level descriptions with clustered outcomes and very small numbers of independent scoring possessions; they are not evidence of reliable calibration. Match-level paired bootstrap intervals use 1,000 resamples, but only 12 test matches, so intervals are unstable. The uncalibrated model scored 0.016481 Brier and 0.087931 log loss; calibration does not imply a validated model.

## Reproduce

With the full local pinned release available:

```powershell
uv sync --locked --extra dev
uv run --locked python scripts/phase9_context_baseline.py --output .run/phase9-context-baseline-new
```

Choose a fresh output directory: the script refuses to overwrite an existing one. It writes the decision-row dataset, fitted model and calibrator, held-out predictions, and a report with source/split details, summary metrics, calibration bins, bootstrap intervals, and file hashes. These local generated artifacts are ignored by Git and are not the public deployment. The existing run is in `.run/phase9-context-baseline-v2`. Source commit: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

The next gate is to specify and audit a larger, pinned dataset and finalized chronological evaluation, resolve cohort/label semantics, and validate sample size and uncertainty before fitting or promoting a player-skill-adjusted model. See the [feasibility report](phase9_feasibility.md) and [evaluation plan](phase9_evaluation_plan.md).
