# Phase 9: player-skill-adjusted goal probability (planned)

## Status and dependency

Phase 9 is a planned research extension. It can begin after the Phase 8 evidence package, hosted deployment, README, and portfolio draft are ready. The final Phase 8 screen recording and release audit are deferred until after Phase 9; this extension does not change the verified claims of the existing release.

## Objective

Test whether training-only player skill estimates improve calibrated predictions of whether the team in possession scores before that possession ends. The extension must separate the effect of match context from repeatable player tendencies and must not describe an observational prediction as proof that a player or pass caused a goal.

The first comparison is:

1. the existing context-only xPass/xT decision model;
2. the same model with shrinkage-based passer, receiver, progression, and finishing estimates; and
3. team/position priors where a candidate player's identity is unavailable.

## Identity boundary

StatsBomb event data identifies players involved in recorded actions, but an open 360 freeze frame does not reliably identify every visible hypothetical receiver. Phase 9 must never infer or present an anonymous alternative as a named player without a separately verified identity source.

- Recorded actions may use verified passer and receiver identities.
- Hypothetical candidates may use player skill only when identity is independently verified.
- Anonymous candidates use a documented team/position prior or the context-only model.
- Every comparison reports identity coverage and which type of estimate was used.

## Proposed skill estimates

- **Passing:** completion over expectation and progressive-value creation after controlling for pass geometry and match context.
- **Receiving:** retention and progression over expectation after controlling for delivery difficulty and pressure proxies.
- **Finishing:** goals over expected goals with strong shrinkage for small samples.
- **Possession value:** contribution to the probability of a goal before the current possession ends.

These are model estimates, not fixed player attributes. Each estimate requires an uncertainty interval, sample count, reference period, and fallback prior.

## Outcome and evaluation

The primary target is a goal by the team in possession before that possession ends. Because goals are sparse, Phase 9 may also report prespecified secondary targets such as a shot or expected-goal value before possession ends, but it must not replace the primary target after seeing results.

Evaluation is match-grouped and out of sample. Player estimates for an evaluation match are built only from its training partition; later matches, later actions, final scores, and evaluation outcomes cannot enter the features. The context-only and skill-adjusted models are compared using:

- log loss and Brier score;
- calibration curves and expected calibration error;
- precision/recall at a prespecified review threshold;
- performance by identity coverage, sample-size band, team, role, and match state; and
- bootstrap confidence intervals over held-out matches.

The skill-adjusted model is promoted only if it improves held-out calibration or proper scoring without creating unacceptable segment regressions. A null result is a valid finding and must be published.

## Data-feasibility gate

Before modeling, Phase 9 must audit player-event coverage, goal frequency, possession labeling, receiver identity, minutes/sample counts, and competition drift. If the current World Cup scope is too small, any expanded StatsBomb Open Data scope must be pinned in the source manifest and evaluated with competition- and time-aware splits. No extra data source is added without documenting its license and retrieval rules.

## Deliverables

1. A reproducible feasibility and identity-coverage report.
2. Versioned player-skill tables with sample counts, uncertainty, and fallback priors.
3. A leakage-safe context-only versus skill-adjusted model comparison.
4. An updated model card and data dictionary.
5. A Decision Room layer that clearly labels player-specific, prior-based, and unavailable estimates.
6. At least one real decision case study showing whether player skill changes the ranking.
7. Tests for split isolation, prior fallback, anonymous-player handling, calibration artifacts, and reproducibility.

## Non-goals

- Claiming that an unattempted pass would have produced a goal.
- Causal player ranking, recruitment scoring, or definitive talent evaluation.
- Inferring anonymous 360 identities from formation or proximity alone.
- Continuous tracking, live prediction, or real-time coaching recommendations.
- Replacing xPass or xT without a documented held-out improvement.

## Completion criteria

Phase 9 is complete only when the feasibility gate passes, all estimates are leakage-safe and reproducible, identity limitations are visible in the product, the comparison is evaluated on held-out matches, and the documentation reports both improvements and regressions. If feasibility fails, Phase 9 closes with an evidence-backed no-go report rather than an underpowered player leaderboard.
