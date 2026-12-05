# Flagship case study: Grealish to Wilson

## The decision

England led Wales 3–0 at 93:19 when Jack Grealish completed a short pass to Callum Wilson. The recorded action is event `cc31d4b4-80a2-4914-9dc4-bc618f6efc66` in match `3857261`. PassIQ compares that factual pass with the anonymous teammate locations visible in the same StatsBomb 360 freeze frame.

![Flagship decision comparing the recorded pass with three model-estimated options](../reports/phase8/flagship_decision.png)

The recorded pass is confidently associated with one visible candidate under the prespecified geometric rule. It ranks second under the high-threat method. The first-ranked candidate is an anonymous visible location; the data does not support naming that teammate.

| Option | xPass | ΔxT | Expected positive threat | High-threat rank |
| --- | ---: | ---: | ---: | ---: |
| Anonymous visible location | 0.8819 | 0.1605 | 0.1415 | 1 |
| Recorded pass to Wilson | 0.5833 | 0.1605 | 0.0936 | 2 |
| Anonymous visible location | 0.7797 | 0.0118 | 0.0092 | 3 |

The leading lane and the recorded pass end in the same xT cell, so their estimated threat gain is identical. Their ranking difference comes from estimated completion probability: 88.2% versus 58.3%. The expected-positive-threat difference is 0.0479. These are model comparisons under the selected-action training distribution—not evidence that the first option would have succeeded or changed the score.

## Why the threat values look alike

PassIQ uses a training-only 12×8 xT grid. Nearby destinations can share a cell and therefore receive the same xT value. The coarse grid keeps the first release transparent, but it cannot represent fine differences in shooting angle, body orientation, or defensive recovery.

![Training-only expected-threat heatmap](../reports/phase8/xt_heatmap.png)

## Sensitivity

The leading candidate remains first after the prespecified probability penalty, conservative xT multiplier, and open-corridor restriction. The event is therefore labelled `stable_under_prespecified_sensitivity`. Stability means the ranking survived those three checks; it does not remove model or data uncertainty.

## Model evidence

The calibrated xPass model was evaluated on 9,868 passes from ten held-out matches. Its Brier score is 0.1147 with a 95% match-bootstrap interval of 0.1046–0.1232, compared with 0.1435 for a constant training-rate baseline. The expected calibration error is 0.0110.

![Held-out xPass calibration](../reports/phase8/xpass_calibration.png)

## What this case demonstrates

- **Analytics engineering:** pinned sources, typed Parquet, dbt/DuckDB marts, and explicit event/frame reconciliation.
- **Machine learning:** match-grouped splits, validation-only calibration, held-out evaluation, and sensitivity testing.
- **Product design:** one decision can be traced from source event to dashboard, image, video, and checksum manifest.
- **Responsible communication:** recorded actions remain factual, anonymous players remain anonymous, and alternatives remain model estimates.

## Limitations

- The 360 data is one freeze frame, not continuous tracking.
- Visible candidate actors are anonymous except for the recorded-pass association.
- xPass is trained on selected historical passes, so unattempted options may be out of distribution.
- xT is a coarse training-only grid and is not a goal-probability model.
- No result supports a causal claim that Grealish should have chosen another pass.

The audited MP4, GIF, and render manifest are in [`reports/phase8/media`](../reports/phase8/media/). All public Phase 8 artifacts are checksummed in the [release manifest](../reports/phase8/release_manifest.json).
