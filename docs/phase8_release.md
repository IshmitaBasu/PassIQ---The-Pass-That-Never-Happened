# Phase 8: reviewer evidence package

## Status

Steps 1–6 are complete: the baseline, case study, findings, evidence package, and [hosted Decision Room](phase8_deployment.md) are available. The README and [portfolio draft](portfolio_materials.md) are prepared. The 60–90 second recording, final release review, and tag remain open and are scheduled after the Phase 9 feasibility and implementation work.

## Reproduce and verify

```powershell
uv run --locked passiq phase8-package
uv run --locked passiq verify-phase8
```

The package command uses the existing pinned World Cup source, model, and ranking artifacts. It creates 16:9 PNG/SVG figures, three MP4/GIF media examples, machine-readable findings, media provenance sidecars, and a release manifest. Verification recomputes every input and output SHA-256 checksum. Use `verify-phase8 --outputs-only` when the ignored raw/model artifacts have not been rebuilt locally.

The Step 6 [deployment package](phase8_deployment.md) is a separate, compact runtime artifact. It keeps all 57,330 ranked events and 375,508 candidate locations while excluding training-only tables and columns. CI verifies the bundle and opens the flagship deep link with all four reviewer downloads before a release can pass.

## Frozen baseline

- Source commit: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`
- Model version: `67758888b57e`
- Scope: 64 matches, 68,515 recorded passes, 57,330 ranked events, 375,508 candidate locations
- Flagship event: `cc31d4b4-80a2-4914-9dc4-bc618f6efc66`
- Package manifest: [`reports/phase8/release_manifest.json`](../reports/phase8/release_manifest.json)

## Reviewer entry points for steps 1–5

- [Flagship case study](phase8_case_study.md)
- [Quantitative findings](phase8_findings.md)
- [Model card](model_card.md)
- [Architecture and lineage](architecture.md)
- [Reviewer release checklist](reviewer_release_checklist.md)
- [Portfolio and CV draft](portfolio_materials.md)

The three videos are a model-estimated flagship decision, a sequence of distinct recorded events in the flagship possession, and a descriptive team comparison. None uses broadcast footage or invented player movement.
