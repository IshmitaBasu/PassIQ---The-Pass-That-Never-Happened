from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import duckdb
import pandas as pd

from passiq.paths import project_root

FLAGSHIP_EVENT_ID = "cc31d4b4-80a2-4914-9dc4-bc618f6efc66"
RANKING_COLUMNS = [
    "match_id",
    "event_id",
    "origin_x",
    "origin_y",
    "actual_end_x",
    "actual_end_y",
    "destination_x",
    "destination_y",
    "candidate_index",
    "defenders_in_2_5m_corridor",
    "is_nearest_actual_end",
    "selected_pass_association_confident",
    "p_success",
    "xt_delta",
    "expected_positive_threat",
    "model_version",
    "model_estimated_frontier",
    "rank_high_threat",
    "rank_safety_adjusted",
    "decision_status",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _artifact(root: Path, relative: str) -> dict:
    path = root / relative
    return {"path": relative.replace("\\", "/"), "bytes": path.stat().st_size, "sha256": _sha256(path)}


def _copy_text_lf(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8").replace("\r\n", "\n")
    target.write_text(text, encoding="utf-8", newline="\n")


def deployment_root(root: Path | None = None) -> Path:
    """Return the complete analytical root locally or the compact hosted root."""
    root = root or project_root()
    required = (Path("data/gold/decision_rankings.parquet"), Path("data/gold/passiq.duckdb"))
    if all((root / path).is_file() for path in required):
        return root
    hosted = root / "deployment" / "artifacts"
    if all((hosted / path).is_file() for path in required):
        return hosted
    raise FileNotFoundError("No complete PassIQ runtime artifact bundle was found")


def build_deployment_package(root: Path | None = None) -> dict:
    """Build the minimal real-data bundle required by the hosted Decision Room."""
    root = root or project_root()
    output = root / "deployment" / "artifacts"
    gold = output / "data" / "gold"
    media = output / "reports" / "media"
    evaluation = output / "reports" / "evaluation"
    manifests = output / "manifests"
    model_output = output / "models"
    for directory in (gold, media, evaluation, manifests, model_output):
        directory.mkdir(parents=True, exist_ok=True)
    for directory in (media, evaluation, model_output):
        for existing in directory.iterdir():
            if existing.is_file():
                existing.unlink()

    source_rankings = root / "data" / "gold" / "decision_rankings.parquet"
    rankings = pd.read_parquet(source_rankings, columns=RANKING_COLUMNS)
    rankings_path = gold / "decision_rankings.parquet"
    rankings.to_parquet(rankings_path, index=False, compression="zstd")

    database_path = gold / "passiq.duckdb"
    if database_path.exists():
        database_path.unlink()
    source_database = root / "data" / "gold" / "passiq.duckdb"
    source = duckdb.connect(str(source_database), read_only=True)
    destination = duckdb.connect(str(database_path))
    event_ids = rankings[["event_id"]].drop_duplicates()
    source.register("ranked_event_ids", event_ids)
    projections = {
        "fct_pass": "match_id, event_id, team, player_name, minute, second, home_team, away_team, home_score_pre_event, away_score_pre_event, game_state",
        "fct_360_actor": "match_id, event_id, frame_actor_index, x, y, teammate, actor, keeper",
        "fct_360_frame": "match_id, event_id, visible_area",
    }
    try:
        for table, columns in projections.items():
            relation = source.sql(
                f"select {columns} from {table} join ranked_event_ids using (event_id)"
            ).arrow()
            destination.register("runtime_relation", relation)
            destination.execute(f"create table {table} as select * from runtime_relation")
            destination.unregister("runtime_relation")
        destination.execute("checkpoint")
    finally:
        destination.close()
        source.close()

    _copy_text_lf(root / "manifests" / "source_data.json", manifests / "source_data.json")
    media_source = root / "reports" / "phase8" / "media"
    media_stem = f"decision_{FLAGSHIP_EVENT_ID}_high_threat"
    for suffix in (".mp4", ".gif", ".render_manifest.json"):
        source_file = media_source / f"{media_stem}{suffix}"
        target_file = media / f"{media_stem}{suffix}"
        if suffix == ".render_manifest.json":
            _copy_text_lf(source_file, target_file)
        else:
            shutil.copy2(source_file, target_file)

    for source_file in sorted((root / "models").iterdir()):
        if source_file.is_file():
            shutil.copy2(source_file, model_output / source_file.name)
    for source_file in sorted((root / "reports" / "evaluation").iterdir()):
        if source_file.is_file() and source_file.suffix != ".svg":
            target_file = evaluation / source_file.name
            if source_file.suffix == ".json":
                _copy_text_lf(source_file, target_file)
            else:
                shutil.copy2(source_file, target_file)

    relative_outputs = [
        "data/gold/decision_rankings.parquet",
        "data/gold/passiq.duckdb",
        "manifests/source_data.json",
        f"reports/media/{media_stem}.mp4",
        f"reports/media/{media_stem}.gif",
        f"reports/media/{media_stem}.render_manifest.json",
    ]
    relative_outputs.extend(
        f"models/{path.name}" for path in sorted(model_output.iterdir()) if path.is_file()
    )
    relative_outputs.extend(
        f"reports/evaluation/{path.name}"
        for path in sorted(evaluation.iterdir())
        if path.is_file()
    )
    source_manifest = json.loads((manifests / "source_data.json").read_text(encoding="utf-8"))
    manifest = {
        "package": "passiq-hosted-decision-room",
        "flagship_event_id": FLAGSHIP_EVENT_ID,
        "source_commit": source_manifest["source"]["commit"],
        "model_version": str(rankings.model_version.iloc[0]),
        "ranked_events": int(rankings.event_id.nunique()),
        "candidate_options": len(rankings),
        "artifacts": [_artifact(output, path) for path in relative_outputs],
    }
    manifest_path = output / "deployment_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return {
        "status": "deployment-package-built",
        "output": str(output),
        "bytes": sum(item["bytes"] for item in manifest["artifacts"]),
        "ranked_events": manifest["ranked_events"],
        "candidate_options": manifest["candidate_options"],
    }


def verify_deployment_package(root: Path | None = None) -> dict:
    root = root or project_root()
    output = root / "deployment" / "artifacts"
    manifest_path = output / "deployment_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for artifact in manifest["artifacts"]:
        path = output / artifact["path"]
        if not path.is_file() or path.stat().st_size != artifact["bytes"]:
            raise ValueError(f"Deployment artifact is missing or has the wrong size: {artifact['path']}")
        if _sha256(path) != artifact["sha256"]:
            raise ValueError(f"Deployment artifact checksum mismatch: {artifact['path']}")
    rankings = pd.read_parquet(output / "data/gold/decision_rankings.parquet")
    if manifest["flagship_event_id"] not in set(rankings.event_id):
        raise ValueError("The flagship event is absent from the deployment rankings")
    database = duckdb.connect(str(output / "data/gold/passiq.duckdb"), read_only=True)
    try:
        row = database.execute(
            "select count(*) from fct_pass where event_id=?", [manifest["flagship_event_id"]]
        ).fetchone()
        if row is None or row[0] != 1:
            raise ValueError("The flagship event is absent from the deployment database")
    finally:
        database.close()
    return {
        "status": "deployment-package-verified",
        "verified_files": len(manifest["artifacts"]),
        "manifest_sha256": _sha256(manifest_path),
        "ranked_events": manifest["ranked_events"],
        "candidate_options": manifest["candidate_options"],
    }
