# Reviewer release checklist

This checklist defines the reviewer-facing release target for Phases 7 and 8. A checked item must be reproducible from the pinned source and model artifacts; an output existing only on the author's machine does not satisfy a public-release item.

## Selected flagship decision

- **Event:** `cc31d4b4-80a2-4914-9dc4-bc618f6efc66`
- **Match:** Wales–England (`3857261`)
- **Moment:** 93:19, with England leading
- **Recorded action:** Jack Grealish completed a pass to Callum Wilson
- **Recorded candidate:** rank 2 by high-threat utility; estimated completion probability `0.5833`, ΔxT `0.1605`, expected positive threat `0.0936`
- **Leading anonymous alternative:** estimated completion probability `0.8819`, ΔxT `0.1605`, expected positive threat `0.1415`
- **Audit basis:** the recorded-pass association is confident and the leading option is stable under the prespecified sensitivity test

The alternative receiver remains anonymous because the open 360 frame does not provide a reliable player identity. The story must describe a model-estimated option, never an action that should or would have happened.

## Reviewer entry points

- [x] README opens with a concise product proposition, verified headline results, a flagship visual, and a live-demo link.
- [x] [Hosted Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) opened directly to the flagship event in a private browser on 6 December 2026.
- [ ] A 60–90 second real screen recording demonstrates event selection, ranking comparison, uncertainty, and exports (deferred until after Phase 9; [draft guide](phase8_demo_recording.md)).
- [x] A short "what this demonstrates" section maps the project to analytics engineering, ML, product, visualization, and communication skills.

## Flagship case study

- [x] Flagship event selected using auditable criteria.
- [x] Case-study narrative covers match context, recorded action, alternatives, ranking, sensitivity, and limitations.
- [x] Polished 16:9 PNG and SVG are exported from the pinned model release.
- [x] A 10–20 second MP4 and GIF are rendered for the flagship event with a verified sidecar manifest.
- [x] Dashboard and case-study values agree with the stored ranking artifact.

## Evidence and findings

- [x] Publish three to five quantitative findings with numerators, denominators, uncertainty, and plain-language interpretation.
- [x] Include at least one finding that challenges the initial hypothesis.
- [x] Publish a compact model card covering splits, leakage controls, baseline comparison, calibration, segment performance, limitations, and intended use.
- [x] Publish one architecture and data-lineage diagram from source files through dashboard/media outputs.
- [x] Publish a visible limitations and responsible-use statement.

## Engineering and reproducibility

- [x] CI passes lint, unit tests, fixture ingestion, dbt build, small-fixture training, render smoke tests, and app startup ([verified run](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/runs/47349846396), commit `fe4f2c3`).
- [x] A clean clone can reproduce the small fixture workflow with one documented command (`uv run --locked python scripts/validate_clean_copy.py`).
- [x] Docker or an equivalent pinned runtime reproduces the application environment; CI builds the image and verifies Streamlit's health endpoint.
- [x] Published model/media evidence artifacts have checksums and documented retrieval rules; hosted-demo verification remains separate.
- [x] Compact real-data deployment bundle is checksummed, CI-verified, and smoke-tested against the flagship deep link.
- [x] The hosted application loads a real decision and supports PNG, SVG, GIF, and MP4 downloads (owner-confirmed live on 6 December 2026).

## Final showcase package

- [x] Four or more verified figure types are included: decision pitch, xT heatmap, observed network, and calibration/uncertainty.
- [x] Three real-data-derived videos are included: decision, observed sequence, and player/team comparison.
- [ ] GitHub and professional-network cover images use verified project outputs.
- [ ] Final README commands, links, counts, metrics, credits, and media notices pass a release review.
- [x] [Portfolio and CV draft](portfolio_materials.md) uses verified results and avoids causal or counterfactual claims; review it again after Phase 9 before publication.
