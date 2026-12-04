# Phase 7: release engineering and deployment

Phase 7 provides a release gate that can run without the full World Cup dataset. A deterministic six-match fixture exercises normalization, dbt models and tests, model training and calibration, decision ranking, PNG rendering, MP4/GIF rendering, artifact checksums, and the Streamlit application.

## Verified release evidence

The first hosted release gate passed for commit [`fe4f2c3`](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/commit/fe4f2c3d2b179f947fedac4fee5446e280eb35c7) on 4 December 2026. [GitHub Actions run 47349846396](https://github.com/IshmitaBasu/PassIQ---The-Pass-That-Never-Happened/actions/runs/47349846396) completed successfully in 2 minutes 10 seconds. It verified the locked environment, linting, isolated unit tests, deterministic fixture pipeline, application and artifact integration tests, clean-copy reproduction, Docker build, and live container health endpoint. The workflow retains its fixture report, smoke PNG, and media manifest for 14 days.

This evidence closes the reproducible engineering gate. A permanent public deployment is still required before the hosted-demo items in the reviewer checklist can be marked complete.

## Local release gate

```powershell
uv sync --locked --extra dev
uv run --locked ruff check .
uv run --locked pytest -m "not integration"
uv run --locked passiq reproduce-fixture --output-root .run/fixture
$env:PASSIQ_PROJECT_ROOT = ".run/fixture"
uv run --locked pytest -m integration
Remove-Item Env:PASSIQ_PROJECT_ROOT
uv run --locked python scripts/validate_clean_copy.py
```

The fixture workspace is marked with `.passiq-fixture`; the command refuses to overwrite an existing unmarked directory. It never downloads data or changes the tracked World Cup source manifest.

## Artifact verification

Verify a full local World Cup release, including any rendered media:

```powershell
uv run --locked passiq verify-artifacts --root . --require-media
```

Verification checks required files, local raw-source checksums, finite model metrics, model-version agreement across serialized models and Parquet outputs, source/model provenance in media manifests, and MP4/GIF checksums. It prints a digest for the complete required artifact set.

## Container deployment

The image deliberately requires a precomputed artifact root. For the deterministic demonstration:

```powershell
uv run --locked passiq reproduce-fixture --output-root .run/fixture
docker compose up --build
```

For the real World Cup release, set `PASSIQ_ARTIFACT_ROOT` to a directory with verified `data/gold`, `manifests`, `models`, and `reports/evaluation` trees before building. Raw and Silver data are excluded from the image.

The runtime uses a non-root user, a read-only root filesystem under Compose, writable in-memory export directories, and Streamlit's `/_stcore/health` endpoint. Publishing the image or connecting a hosting account is intentionally separate from building and validating it locally.

## Continuous integration

`.github/workflows/ci.yml` performs the complete gate on each pull request and push to `master`: locked dependency installation, lint, isolated unit tests, deterministic fixture reproduction, application/artifact integration tests, clean-copy validation, container build, and HTTP health check. Release evidence is retained as a short-lived workflow artifact.
