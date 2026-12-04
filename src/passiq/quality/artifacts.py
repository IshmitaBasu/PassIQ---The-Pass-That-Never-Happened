from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import joblib
import pandas as pd

from passiq.ingest.source import sha256_file
from passiq.paths import project_root

REQUIRED_ARTIFACTS = (
    "data/gold/passiq.duckdb",
    "data/gold/candidate_scores.parquet",
    "data/gold/decision_rankings.parquet",
    "data/gold/decision_sensitivity.parquet",
    "models/xpass_logistic.joblib",
    "models/xt_grid.npz",
    "reports/evaluation/metrics.json",
    "reports/evaluation/decision_ranking_summary.json",
    "manifests/model_release.json",
    "manifests/source_data.json",
    "manifests/splits.json",
)


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_output(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def verify_artifacts(root: Path | None = None, *, require_media: bool = False) -> dict:
    """Verify release artifacts agree on provenance, versions, and checksums."""
    root = (root or project_root()).resolve()
    missing = [relative for relative in REQUIRED_ARTIFACTS if not (root / relative).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required artifacts: {', '.join(missing)}")

    empty = [
        relative
        for relative in REQUIRED_ARTIFACTS
        if (root / relative).stat().st_size == 0
    ]
    if empty:
        raise ValueError(f"Empty required artifacts: {', '.join(empty)}")

    source = _json(root / "manifests/source_data.json")
    source_commit = source.get("source", {}).get("commit")
    if not source_commit or not source.get("files"):
        raise ValueError("Source manifest must record a source commit and file checksums")
    verified_sources = 0
    for relative, record in source["files"].items():
        expected = record.get("sha256", "")
        if len(expected) != 64 or record.get("source_commit") != source_commit:
            raise ValueError(f"Invalid source manifest record: {relative}")
        raw = root / "data/raw" / relative
        if raw.exists():
            if sha256_file(raw) != expected:
                raise ValueError(f"Source checksum mismatch: {relative}")
            verified_sources += 1

    model_manifest = _json(root / "manifests/model_release.json")
    report_metrics = _json(root / "reports/evaluation/metrics.json")
    if model_manifest != report_metrics:
        raise ValueError("Model release manifest and evaluation metrics differ")
    model_version = model_manifest.get("model_version")
    if not model_version:
        raise ValueError("Model release does not contain a model version")
    for section in (model_manifest.get("test", {}),):
        if not all(math.isfinite(float(value)) for value in section.values()):
            raise ValueError("Model metrics must be finite")

    scores = pd.read_parquet(root / "data/gold/candidate_scores.parquet")
    rankings = pd.read_parquet(root / "data/gold/decision_rankings.parquet")
    score_versions = set(scores["model_version"].dropna().astype(str).unique())
    ranking_versions = set(rankings["model_version"].dropna().astype(str).unique())
    if score_versions != {model_version} or ranking_versions != {model_version}:
        raise ValueError("Model version differs across manifest, scores, or rankings")
    stored_model = joblib.load(root / "models/xpass_logistic.joblib")
    if stored_model.get("model_version") != model_version:
        raise ValueError("Serialized xPass model version does not match the release")

    media_manifests = sorted((root / "reports/media").glob("*.render_manifest.json"))
    if require_media and not media_manifests:
        raise FileNotFoundError("No media render manifest was found")
    verified_media = 0
    for manifest_path in media_manifests:
        manifest = _json(manifest_path)
        if manifest.get("model_version") != model_version:
            raise ValueError(f"Media model version mismatch: {manifest_path.name}")
        if manifest.get("source_commit") != source_commit:
            raise ValueError(f"Media source revision mismatch: {manifest_path.name}")
        for output in manifest.get("outputs", {}).values():
            target = _resolve_output(root, output["path"])
            if not target.is_file() or sha256_file(target) != output.get("sha256"):
                raise ValueError(f"Media checksum mismatch: {target}")
        verified_media += 1

    digest = hashlib.sha256()
    for relative in REQUIRED_ARTIFACTS:
        digest.update(relative.encode("utf-8"))
        digest.update(sha256_file(root / relative).encode("ascii"))
    return {
        "status": "verified",
        "model_version": model_version,
        "source_commit": source_commit,
        "required_artifacts": len(REQUIRED_ARTIFACTS),
        "verified_local_sources": verified_sources,
        "verified_media_manifests": verified_media,
        "artifact_set_sha256": digest.hexdigest(),
    }
