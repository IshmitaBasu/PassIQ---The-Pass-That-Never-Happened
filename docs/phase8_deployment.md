# Phase 8 Step 6: hosted Decision Room

## Current status

The real-data deployment package is complete and verified. It contains all 57,330 ranked events and 375,508 candidate locations from the pinned 64-match World Cup release, a compact read-only database for those events, the source manifest, and the audited flagship MP4/GIF. Training data, raw source files, and unused analytical tables are excluded.

The [public Decision Room](https://passiq-decision-room.streamlit.app/?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat) was opened in a private browser on 6 December 2026. The flagship match, event, and displayed candidate values matched the case study. Live download and interaction checks remain to be confirmed.

The app defaults to flagship event `cc31d4b4-80a2-4914-9dc4-bc618f6efc66` and preserves the selected event and ranking method in query parameters. The stable flagship path is:

```text
?event=cc31d4b4-80a2-4914-9dc4-bc618f6efc66&utility=high_threat
```

CI verifies the deployment checksums and uses Streamlit's application test harness to confirm that this link opens Wales–England, selects the audited event, renders without exceptions, and exposes PNG, SVG, MP4, and GIF downloads.

## Rebuild and verify

Rebuilding requires the full pinned analytical release:

```powershell
uv run --locked passiq deployment-package
uv run --locked passiq verify-deployment
```

The generated bundle and its checksum manifest are stored under `deployment/artifacts/`. The package is intentionally committed so a hosted checkout never fetches mutable data or retrains a model during startup.

## Streamlit Community Cloud settings

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with the GitHub account that administers the repository.
2. Select **Create app** and **Yup, I have an app**.
3. Use repository `IshmitaBasu/PassIQ---The-Pass-That-Never-Happened`.
4. Use branch `master` and entrypoint `app/Home.py`.
5. Choose an available subdomain such as `passiq-decision-room`.
6. In advanced settings choose Python `3.11`; no secrets are required.
7. Deploy, then append the flagship query string shown above.

## Live acceptance test

Before marking Step 6 complete:

- Confirm the health endpoint at `/_stcore/health` returns `ok`.
- Open the flagship deep link in a private browser window.
- Confirm Wales–England and event `cc31d4b4-80a2-4914-9dc4-bc618f6efc66` are selected.
- Confirm the displayed probability and threat values agree with the case study.
- Download and open the PNG, SVG, MP4, and GIF.
- Switch ranking view and select a second match/event.
- Record the permanent URL and verification date in the README and reviewer checklist.

Keep the hosted-download checklist open until the live acceptance test passes.
