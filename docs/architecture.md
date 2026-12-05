# PassIQ architecture and evidence lineage

![PassIQ architecture and evidence lineage](../reports/phase8/architecture_lineage.png)

```mermaid
flowchart LR
  S[StatsBomb Open Data\npinned commit] --> F[fetch\nSHA-256 manifest]
  F --> R[gitignored raw JSON]
  R --> N[streaming normalizer]
  N --> P[Silver Parquet\nevents, passes, frames, actors]
  P --> Q[reconciliation QA]
  P --> V[source-preview pitch]
  Q --> A[feasibility audit]
```

The fetcher follows only the commit in `manifests/source_data.json`. The normalizer writes typed Parquet a match at a time, so all 64 matches do not have to be held in memory. Anonymous 360 actors have their own table and never acquire player IDs.

```mermaid
flowchart LR
  P[Silver Parquet] --> D[dbt / DuckDB marts]
  D --> XP[calibrated xPass]
  D --> XT[training-only xT]
  XP --> R[sensitivity-tested rankings]
  XT --> R
  R --> APP[Streamlit Decision Room]
  R --> IMG[PNG / SVG]
  R --> VID[MP4 / GIF]
  APP --> V[artifact verification]
  IMG --> V
  VID --> V
  V --> CI[clean-copy, Docker, CI]
```

Every public decision output records the pinned source revision and model version. Phase 8 adds SHA-256 manifests for the input model/data artifacts and reviewer-facing figures and media.

