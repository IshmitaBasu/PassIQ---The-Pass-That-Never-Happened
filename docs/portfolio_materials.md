# PassIQ portfolio and CV draft

These are drafts for the existing 2022 World Cup release. Update them after Phase 9 and review attribution and visual requirements before publishing. The final screen recording and cover-image decisions remain open.

## Portfolio summary

PassIQ is a football analytics project that reconstructs visible passing options from StatsBomb 360 freeze frames. It combines a calibrated pass-completion model with a positional-threat model, then presents the recorded action and model-estimated alternatives in an interactive Decision Room.

The pipeline covers 64 World Cup matches and ranks visible options for 57,330 of 68,515 recorded passes (83.7%). On 9,868 held-out passes from ten matches, the calibrated completion model achieved a Brier score of 0.1147 versus 0.1435 for a constant-rate baseline. The leading option remained stable under the prescribed sensitivity checks in 64.5% of ranked events; the remainder were inconclusive. These results describe the pinned dataset and evaluation, not the outcome of an unattempted pass.

[Explore the live Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) · [Flagship case study](phase8_case_study.md) · [Findings and uncertainty](phase8_findings.md) · [Model card](model_card.md)

## CV bullet options

Select the bullets that match your role and accurately reflect your own contribution:

- Built a reproducible football analytics pipeline using Python, Parquet, dbt, and DuckDB to reconstruct visible passing options across 64 World Cup matches.
- Evaluated a calibrated pass-completion model on 9,868 held-out passes, achieving a 0.1147 Brier score versus 0.1435 for a constant-rate baseline.
- Developed a Streamlit Decision Room with explainable option rankings, sensitivity indicators, and image and video exports.
- Added fixture-based reproduction, automated tests, artifact checksums, and Docker validation to support review and deployment.

## Short project description

PassIQ turns historical StatsBomb 360 freeze frames into an interactive comparison of recorded passes and model-estimated alternatives. It combines transparent modeling, reproducible data engineering, and clear uncertainty reporting.

## Interview talking points

- **Problem:** a pass event records the chosen action but does not tell us what would have happened for an unattempted alternative.
- **Approach:** combine visible candidate locations, calibrated completion estimates, a training-only xT grid, and prespecified sensitivity checks.
- **Tradeoff:** only 7,085 of 57,330 ranked events (12.4%) have a confidently associated recorded candidate; hypothetical players generally remain anonymous.
- **Counterpoint:** 35.5% of ranked events were inconclusive under the sensitivity checks, so the interface should not present every ranking as robust.
- **Engineering:** pinned sources, a six-match synthetic fixture, clean-copy validation, CI, and a compact deployment bundle make the results easier to inspect.

## Visuals and attribution

Candidate cover assets include the verified [flagship decision image](../reports/phase8/flagship_decision.png) and [architecture diagram](../reports/phase8/architecture_lineage.png). They are starting points, not final cover images. Credit **StatsBomb Open Data** and follow the [data policy](data_policy.md), including checking the source's logo and attribution requirements before public use. Label tactical visuals as data-based illustrations, not match footage.

The current xT metric is positional threat, not a goal probability. Do not describe player-skill or goal-probability features as implemented until Phase 9 is evaluated.
