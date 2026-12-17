# Phase 9 prediction and evaluation plan

## Status

This is the design for future release-quality work. The [feasibility audit](phase9_feasibility.md) records a no-go for promoting a player-specific goal-probability model from the World Cup data alone. A small [exploratory baseline](phase9_context_baseline.md) was subsequently fitted to investigate the workflow; it does not satisfy this plan's final evaluation gates. A broader data scope and final split must be specified and audited before release-quality training; thresholds below are planning gates, not guarantees of statistical power.

## Target and decision time

The primary prediction is the probability that the team in possession scores **after the prediction instant and before that same possession ends**. The first proposed unit is one eligible recorded pass event, immediately before the recorded pass is taken. Group using the source's match, period, possession, and possession-team identifiers; validate boundaries against raw events. All passes in one possession remain in the same match split.

The initial audit counts later same-team shot goals, excludes shootouts, own-goal groups, inconsistent possession-team groups, and passes made by a different team. Before training, define and test how own goals, stoppages, restarts, period changes, and ambiguous records are handled. Report exclusions and avoid classifying unresolvable cases as non-goals. No label may use the current pass outcome as an input.

This target concerns the observed decision context. A hypothetical candidate's endpoint, receiver, or completion cannot automatically be treated as an observed pre-pass fact. A candidate-specific comparison would require a separately defined conditional target, valid pre-decision inputs, support in training data, and its own evaluation; it must not be presented as a causal counterfactual or as an automatic consequence of this baseline.

## Input and identity rules

- At decision time allow only information available before the action: match clock, pre-event score state, observed player/team and pre-action location, and legitimately available visible geometry. Construct orientation without using later actions in the same match.
- Never use actual endpoint, recorded recipient, pass completion, future events, final score, or possession outcome as unconditional pre-pass features. Historical player statistics must use only eligible matches completed before the prediction match; exclude the same match, future matches, validation/test outcomes, and uncertain same-date ordering.
- The source event can ground the passer. The recorded recipient is an outcome of the selected pass; it is not a generally available pre-action receiver feature. 360 actors remain anonymous absent independently verified identity. Do not infer named players or positions from location alone.
- A team or position prior is permitted only when that team or role is known at the prediction instant and the prior is fitted on permitted training history; otherwise use a global or context-only prior. Report fallback and missingness rates.

## Splits and feasibility gates

Select competitions, seasons, cutoff dates, and a competition-aware, chronological train/validation/test assignment before training. Prevent match and possession overlap. Construct every history feature as of the prediction match using earlier permitted training data only. Freeze the final test period, and use validation for feature selection, calibration, and thresholds. Report per-split independent scoring possessions, matches, identity coverage, and subgroup counts, not merely positive pass rows.

For a *first proposed promotion gate*, require at least 200 independent scoring possessions in the held-out test period across at least 30 matches, with at least 200 non-scoring possessions; require adequate comparable counts in validation. This is a conservative planning floor, not a power calculation. Before modeling, derive and record a precision or power analysis based on clustered outcomes and the proposed model comparison; raise the floor if it requires more data. If a credible interval or segment is too wide, or a required group is too small, report it as inconclusive rather than promoting or tuning on the test set. Freeze the finalized thresholds before fitting models.

## Model comparisons and evaluation

1. Compare a training-rate constant baseline with a context-only model trained on the same eligible rows and splits.
2. Compare context-only with a skill-adjusted model using permitted, shrinkage-based **passer** history. Add receiving or finishing histories only when their identity and availability at the decision instant are independently established. Include sample counts, uncertainty, and prior fallback.
3. Use Brier score and log loss as primary proper scoring rules; report calibration curves and expected calibration error as descriptive diagnostics. Report the constant baseline and class prevalence.
4. Compute paired model differences with match-level bootstrap intervals, respecting the possession/match clustering. Report match count, possession counts, class counts, and interval width. Predefine any precision/recall threshold using validation data only.
5. Report performance and coverage by verified identity versus fallback, history sample band, team, role where known, and match state. Do not report unstable small segments as reliable comparisons.
6. Promote only after a documented pre-test decision rule shows an improvement in proper scoring and acceptable calibration without material segment regressions. Specify the regression tolerance and uncertainty criteria before fitting. Otherwise retain the baseline or publish an inconclusive/null result.

Shot or possession xG can be secondary outcomes if specified before training; they do not replace the primary goal target. The original xPass/xT system is a separate benchmark for its existing tasks, not automatically a calibrated goal-probability model.

## Deliverables before implementation continues

Record the pinned source/license review, expanded-scope feasibility report, final split and temporal cutoffs, independent outcome counts, label and exclusion rules, fixed decision thresholds, and tests for temporal isolation and identity fallback. Only after these gates pass should release-quality baseline and skill modeling proceed.
