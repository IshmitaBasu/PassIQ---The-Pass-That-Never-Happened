# PassIQ — The Pass That Never Happened

[![PassIQ CI](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/workflows/ci.yml)

PassIQ reconstructs the visible passing options around historical StatsBomb 360 events, scores them with transparent models, and presents the chosen action alongside *model-estimated* alternatives. It does not claim that an alternative pass would have succeeded or changed the match.

## Phase 0–7 status

This repository contains the scoped 2022 FIFA World Cup pipeline from source retrieval through an interactive decision product, audited tactical clips, and a verified release gate. It includes immutable raw-file manifests, normalization to Parquet, dbt/DuckDB candidate marts, calibrated xPass and xT models, sensitivity-tested decision rankings, a Streamlit Decision Room, reproducible PNG/SVG/MP4/GIF outputs, deterministic fixture reproduction, artifact verification, clean-copy validation, and a smoke-tested Docker image. Source files are fetched only from the commit pinned in `manifests/source_data.json`.

Phase 7's engineering gate passed on GitHub Actions for commit [`fe4f2c3`](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/commit/fe4f2c3d2b179f947fedac4fee5446e280eb35c7) on 4 December 2026. The [successful run](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/runs/47349846396) completed linting, unit and integration tests, deterministic fixture reproduction, clean-copy validation, Docker build, and the container health check in 2 minutes 10 seconds. Publishing the Decision Room to a permanent public URL remains part of the reviewer-facing release package.

The selected flagship decision is Jack Grealish's completed pass to Callum Wilson at 93:19 in Wales–England (`cc31d4b4-80a2-4914-9dc4-bc618f6efc66`). The recorded option is confidently associated with a visible teammate and ranks second under the high-threat method; the leading anonymous alternative remains stable under the prespecified sensitivity test. This is a model comparison, not a claim that the alternative would have succeeded or changed the match.

## Quick start

```powershell
uv sync --extra dev
uv run passiq fetch --profile feasibility
uv run passiq normalize --profile feasibility
uv run passiq qa
uv run passiq preview-pitch --output reports/phase1_preview.png
uv run dbt build --project-dir dbt_passiq --profiles-dir dbt_passiq
uv run passiq phase2-visuals --output-dir reports/phase2
uv run passiq train-models
uv run passiq rank-decisions
uv run passiq render-audit --limit 20 --output-dir reports/phase4
uv run passiq render-clip --event-id cc31d4b4-80a2-4914-9dc4-bc618f6efc66 --output-dir reports/media
uv run pytest
```

`--profile feasibility` downloads three auditable fixtures. `--profile tournament` downloads the full 2022 World Cup scope. Both runs are idempotent: a raw file is retained only when its checksum agrees with the manifest record.

## Data and media policy

StatsBomb Open Data is the source. The code does not redistribute raw match data. See [data policy](docs/data_policy.md), [research questions](docs/research_questions.md), and [visual style guide](docs/visual_style_guide.md). Public outputs must include data attribution, source revision, match/event identity, and the notice: “data-based tactical illustration, not match footage.”

## Commands

| Command | Purpose |
| --- | --- |
| `passiq fetch --profile feasibility` | retrieve and checksum raw source files |
| `passiq normalize --profile feasibility` | write normalized Silver Parquet tables |
| `passiq qa` | write and print reconciliation counts |
| `passiq preview-pitch` | render a source-grounded freeze-frame PNG |
| `dbt build --project-dir dbt_passiq --profiles-dir dbt_passiq` | materialize and test Gold marts |
| `passiq phase2-visuals` | render network, candidate-geometry, and pre-model zone figures |
| `passiq train-models` | train and evaluate the first-release xPass and xT models |
| `passiq rank-decisions` | rank visible alternatives and run sensitivity analysis |
| `passiq render-audit` | export reviewable decision scenes and provenance sidecars |
| `passiq render-clip` | export an audited H.264 MP4, GIF preview, and render manifest |
| `streamlit run app/Home.py` | launch the interactive Decision Room |

The `Makefile` preserves the planned command contract for environments with GNU Make.

See the [reviewer release checklist](docs/reviewer_release_checklist.md) for the selected flagship decision and the remaining Phase 8 portfolio outputs.

## Roadmap

Phase 8 packages the verified system as a reviewer-facing case study, hosted demo, findings, and media showcase. After that release is complete, the planned [Phase 9 player-skill extension](docs/phase9_player_skill.md) will test whether leakage-safe passer, receiver, progression, and finishing estimates improve downstream goal-probability calibration. It preserves anonymous-player fallbacks and does not make causal claims about unattempted passes.

Phase 8 steps 1–5 are available in the [reviewer evidence package](docs/phase8_release.md), including the image-led [flagship case study](docs/phase8_case_study.md), [quantitative findings](docs/phase8_findings.md), and [model card](docs/model_card.md). The [hosted Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) opens the flagship event; see [deployment status](docs/phase8_deployment.md) for the remaining live acceptance checks.

