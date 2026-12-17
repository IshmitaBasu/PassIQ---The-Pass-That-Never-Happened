# Phase 9 Step 4: exploratory player-history snapshots

## Status

This is a research prototype, not a validated player-skill model or a goal-probability feature release. The [feasibility no-go](phase9_feasibility.md) still applies. The snapshots are local, are not used in the live app, and have not been compared against the context-only model on held-out goal outcomes. They should not be used to rank players or evaluate unattempted passes.

## What is computed

For each observed passer in each match, construct a snapshot using only eligible actions in **training matches on strictly earlier calendar dates**. The training period ends 30 November 2022, matching the exploratory baseline split. Same-day matches, the prediction match, validation history, and test history are excluded. There are no rolling updates from evaluation matches. A snapshot is keyed by match ID and recorded passer ID; it does not identify any 360 actor.

- **Passing completion over context:** historical completed minus reference completion, divided by the player's historical pass count plus 50. The reference groups recorded historical passes by length band and under-pressure flag, uses a 20-action global smoothing prior, and excludes that player's own actions. Historical pass length uses the observed endpoint only to describe past actions; the current pass endpoint is never used.
- **Completed x-displacement over context:** the same calculation using historical completed-pass x displacement; incomplete passes contribute zero. This is measured in source coordinate units, conditional on the same limited context, and is not xT or a validated measure of player progression. Direction conventions and contextual confounding require further study.
- **Finishing goals minus source xG:** historical shot goals minus StatsBomb xG, divided by historical shots plus 50. This includes non-shootout shots with source xG, including ordinary match penalties. It is an exploratory residual, not an independently validated finishing-skill estimate.
- **Receiving:** explicitly unavailable. A retention/progression target, identity-at-decision-time, and exposure rules have not been validated. No receiver is inferred from 360 geometry.

Set-piece passes are excluded from passing summaries. Passing summaries require another player's training history to construct a reference; without it, the snapshot says `unavailable` and the fallback is `context_only`. Finishing is unavailable without an earlier historical shot with xG. No team or position prior is asserted because role and minutes have not been validated. A snapshot contains sample and match counts, player-specific first/last historical dates, statuses, and conditional approximate intervals. Intervals use a normal approximation with a 50-action shrinkage denominator; they do not include uncertainty in reference construction, xG, selection, player identity, or clustered match effects and are **not calibrated credible intervals**. A one-pass history has no passing interval.

The recorded passer ID is available for that recorded event, but a recorded receiver and endpoint are not generally available before the pass. Do not assign named-player values to anonymous alternatives or interpret a skill residual as the probability of a goal.

## Reproduce and inspect

```powershell
uv sync --locked --extra dev
uv run --locked python scripts/phase9_player_history.py --output .run/phase9-player-history-new
```

Use a fresh output directory; the script refuses to overwrite an existing one. It verifies all 64 pinned event files and match metadata, writes `player_history.parquet` and `report.json` with source revision, builder/split-definition hashes, and artifact hash, and labels the result `exploratory_not_for_deployment`. The current local run is `.run/phase9-player-history-v3`. Coverage counts refer to player–match snapshots, not unique players or pass rows.

## Remaining work before Step 4 can be release-ready

- Obtain and audit a larger, pinned dataset with validated minutes, roles, identity coverage, and time/competition splits.
- Validate direction conventions and define a robust progression outcome, with appropriate context and match-clustered uncertainty.
- Define and validate a receiving/retention outcome; do not use recorded receivers as known pre-action hypothetical receivers.
- Evaluate the stability and calibration of estimates and uncertainty, including sample-size bands and prior fallback, before any use in a goal-probability model.
- Perform the prespecified held-out context-only versus skill-adjusted comparison only once feasibility and label gates pass.
