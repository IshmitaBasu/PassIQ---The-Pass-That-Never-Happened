# PassIQ — The Pass That Never Happened

[![PassIQ CI](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/workflows/ci.yml)

PassIQ reconstructs the visible passing options around historical StatsBomb 360 events, scores them with transparent models, and presents the chosen action alongside *model-estimated* alternatives. It does not claim that an alternative pass would have succeeded or changed the match.

**[Explore the live Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat)** · [Read the flagship case study](docs/phase8_case_study.md) · [See the model card](docs/model_card.md)

![Flagship passing decision from Wales versus England](reports/phase8/flagship_decision.png)

## The project at a glance

Across the 2022 World Cup, PassIQ ranks visible options for **57,330 of 68,515 recorded passes** (83.7%). On 9,868 held-out passes from ten matches, its calibrated completion model achieved a **0.1147 Brier score**, compared with **0.1435** for a constant-rate baseline. The leading option was stable under the specified sensitivity checks in **36,972 of 57,330 events** (64.5%); the rest were inconclusive. See the [findings](docs/phase8_findings.md) for intervals, denominators, and limitations.

The flagship scene examines Jack Grealish's recorded pass to Callum Wilson at 93:19 in Wales–England. The recorded option ranks second; the leading alternative is an anonymous visible location, not an identified player.

## Status

This repository contains the scoped 2022 FIFA World Cup pipeline from source retrieval through an interactive decision product, audited tactical clips, and a verified release gate. It includes immutable raw-file manifests, normalization to Parquet, dbt/DuckDB candidate marts, calibrated xPass and xT models, sensitivity-tested decision rankings, a Streamlit Decision Room, reproducible PNG/SVG/MP4/GIF outputs, deterministic fixture reproduction, artifact verification, clean-copy validation, and a smoke-tested Docker image. Source files are fetched only from the commit pinned in `manifests/source_data.json`.

Phase 7's engineering gate passed on GitHub Actions for commit [`fe4f2c3`](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/commit/fe4f2c3d2b179f947fedac4fee5446e280eb35c7) on 4 December 2026. The [successful run](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/runs/47349846396) completed linting, unit and integration tests, deterministic fixture reproduction, clean-copy validation, Docker build, and the container health check in 2 minutes 10 seconds. The [public Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) is now available.

The selected flagship decision is Jack Grealish's completed pass to Callum Wilson at 93:19 in Wales–England (`cc31d4b4-80a2-4914-9dc4-bc618f6efc66`). The recorded option is confidently associated with a visible teammate and ranks second under the high-threat method; the leading anonymous alternative remains stable under the prespecified sensitivity test. This is a model comparison, not a claim that the alternative would have succeeded or changed the match.

## Quick start: reproduce the fixture

The six-match synthetic fixture runs the pipeline without downloading match data. It is separate from the real-data hosted demo.

```powershell
uv sync --locked --extra dev
uv run --locked passiq reproduce-fixture --output-root .run/fixture
$env:PASSIQ_PROJECT_ROOT = ".run/fixture"
uv run --locked streamlit run app/Home.py
```

When finished, run `Remove-Item Env:PASSIQ_PROJECT_ROOT`. The fixture command will not overwrite an existing unmarked directory. For a full real-data release, see the [source and model documentation](docs/phase3_models.md) and [release instructions](docs/phase8_release.md); the flagship event is not part of the synthetic fixture.

To verify the checked-in real-data deployment bundle and published showcase outputs:

```powershell
uv run --locked passiq verify-deployment
uv run --locked passiq verify-phase8 --outputs-only
```

## What this demonstrates

- **Analytics engineering:** pinned source manifests, normalized Parquet, dbt/DuckDB marts, and reconciliation.
- **Machine learning:** match-grouped splits, validation-only calibration, held-out evaluation, and sensitivity checks.
- **Product and visualization:** an interactive decision room with event selection, explainable rankings, and exportable scenes.
- **Engineering and communication:** fixture reproduction, CI, container checks, provenance, and explicit limits on model claims.

The model sees a single freeze frame, not movement or player intent. Most hypothetical receivers are anonymous; xT is a coarse positional-threat measure, not a goal probability. See the [model card](docs/model_card.md) and [data policy](docs/data_policy.md).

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

Phase 8's evidence package and hosted demo are available. The final screen recording and release audit are deferred until after the [Phase 9 player-skill extension](docs/phase9_player_skill.md), which will first assess whether a leakage-safe goal-probability model is feasible. A no-go finding remains a valid result. Anonymous-player fallbacks and non-causal interpretation remain required.

Phase 8's [reviewer evidence package](docs/phase8_release.md) includes the image-led [flagship case study](docs/phase8_case_study.md), [quantitative findings](docs/phase8_findings.md), and [model card](docs/model_card.md). The [hosted Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) opens the flagship event; its live acceptance evidence is documented [here](docs/phase8_deployment.md).

