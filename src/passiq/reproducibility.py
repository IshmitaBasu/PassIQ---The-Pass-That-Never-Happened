from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from dbt.adapters.duckdb.connections import DuckDBConnectionManager
from dbt.adapters.factory import reset_adapters
from dbt.cli.main import dbtRunner

from passiq.ingest.normalize import normalize_profile
from passiq.ingest.source import sha256_file
from passiq.models.training import train_and_score
from passiq.quality.artifacts import verify_artifacts
from passiq.scoring.rankings import rank_decisions
from passiq.visuals.animations import render_decision_clip
from passiq.visuals.decisions import render_decision, scene_for_event

FIXTURE_MATCH_IDS = tuple(range(900001, 900007))


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _pass_event(match_id: int, index: int, number: int) -> tuple[dict, dict]:
    home = number % 2 == 0
    team = f"Fixture Home {match_id}" if home else f"Fixture Away {match_id}"
    direction = 1 if home else -1
    progress = 8 + (number % 6) * 4
    origin_x = 18 + (number % 9) * 7 if home else 102 - (number % 9) * 7
    origin_y = 10 + (number * 11) % 60
    end_x = max(2, min(118, origin_x + direction * progress))
    end_y = max(3, min(77, origin_y + ((number % 5) - 2) * 3))
    complete = number % 4 != 0
    event_id = f"fixture-{match_id}-pass-{number:02d}"
    pass_data: dict[str, object] = {
        "end_location": [end_x, end_y],
        "recipient": {"id": match_id * 10 + 2, "name": f"Fixture Receiver {match_id}"},
    }
    if not complete:
        pass_data["outcome"] = {"name": "Incomplete"}
    event = {
        "id": event_id,
        "index": index,
        "period": 1 if number < 18 else 2,
        "minute": number + 1,
        "second": (number * 7) % 60,
        "timestamp": f"00:{number + 1:02d}:{(number * 7) % 60:02d}.000",
        "type": {"name": "Pass"},
        "team": {"name": team},
        "player": {"id": match_id * 10 + 1, "name": f"Fixture Passer {match_id}"},
        "possession": number + 1,
        "location": [origin_x, origin_y],
        "pass": pass_data,
    }
    alternate_x = max(2, min(118, origin_x + direction * (progress + 9)))
    alternate_y = max(3, min(77, origin_y + (10 if number % 2 else -10)))
    defender_x = (origin_x + alternate_x) / 2
    defender_y = max(3, min(77, alternate_y + 8))
    frame = {
        "event_uuid": event_id,
        "visible_area": [0, 0, 120, 0, 120, 80, 0, 80],
        "freeze_frame": [
            {"location": [origin_x, origin_y], "teammate": True, "actor": True, "keeper": False},
            {"location": [end_x + direction * 0.1, end_y], "teammate": True, "actor": False, "keeper": False},
            {"location": [alternate_x, alternate_y], "teammate": True, "actor": False, "keeper": False},
            {"location": [defender_x, defender_y], "teammate": False, "actor": False, "keeper": False},
            {"location": [max(1, min(119, end_x - direction * 4)), max(2, min(78, end_y + 12))], "teammate": False, "actor": False, "keeper": False},
        ],
    }
    return event, frame


def write_fixture_source(root: Path) -> dict:
    """Create a deterministic six-match source fixture with no network dependency."""
    root = root.resolve()
    raw = root / "data/raw"
    matches = []
    for match_id in FIXTURE_MATCH_IDS:
        matches.append(
            {
                "match_id": match_id,
                "match_date": "2022-01-01",
                "kick_off": "12:00:00.000",
                "competition_stage": {"name": "Fixture"},
                "home_team": {"home_team_id": match_id * 2, "home_team_name": f"Fixture Home {match_id}"},
                "away_team": {"away_team_id": match_id * 2 + 1, "away_team_name": f"Fixture Away {match_id}"},
                "home_score": 1,
                "away_score": 0,
            }
        )
        events, frames = [], []
        event_index = 1
        for number in range(36):
            event, frame = _pass_event(match_id, event_index, number)
            events.append(event)
            frames.append(frame)
            event_index += 1
            if number % 6 == 5:
                home = number % 2 == 0
                team = f"Fixture Home {match_id}" if home else f"Fixture Away {match_id}"
                events.append(
                    {
                        "id": f"fixture-{match_id}-shot-{number // 6:02d}",
                        "index": event_index,
                        "period": 1 if number < 18 else 2,
                        "minute": number + 1,
                        "second": 55,
                        "timestamp": f"00:{number + 1:02d}:55.000",
                        "type": {"name": "Shot"},
                        "team": {"name": team},
                        "player": {"id": match_id * 10 + 3, "name": f"Fixture Shooter {match_id}"},
                        "possession": number + 1,
                        "location": [105 if home else 15, 25 + (number % 4) * 10],
                        "shot": {"outcome": {"name": "Goal" if number % 12 == 5 else "Saved"}},
                    }
                )
                event_index += 1
        _write_json(raw / f"events/{match_id}.json", events)
        _write_json(raw / f"three-sixty/{match_id}.json", frames)

    _write_json(raw / "competitions.json", [{"competition_id": 43, "season_id": 106}])
    _write_json(raw / "matches/43/106.json", matches)
    fixture_files = [raw / "competitions.json", raw / "matches/43/106.json"]
    fixture_files.extend(raw / f"events/{match_id}.json" for match_id in FIXTURE_MATCH_IDS)
    fixture_files.extend(raw / f"three-sixty/{match_id}.json" for match_id in FIXTURE_MATCH_IDS)
    files = {}
    for path in sorted(fixture_files):
        relative = path.relative_to(raw).as_posix()
        files[relative] = {
            "sha256": sha256_file(path),
            "url": f"fixture://{relative}",
            "fetched_at_utc": "2026-01-01T00:00:00+00:00",
            "source_commit": "passiq-ci-fixture-v1",
        }
    manifest = {
        "competition": {"competition_id": 43, "name": "PassIQ deterministic CI fixture", "season_id": 106},
        "source": {"commit": "passiq-ci-fixture-v1", "raw_base_url": "fixture://"},
        "profiles": {"feasibility": list(FIXTURE_MATCH_IDS[:3]), "tournament": "all"},
        "files": files,
    }
    _write_json(root / "manifests/source_data.json", manifest)
    return {"matches": len(matches), "passes": len(matches) * 36, "source_files": len(files)}


def prepare_fixture_workspace(source_root: Path, output_root: Path) -> None:
    source_root, output_root = source_root.resolve(), output_root.resolve()
    if output_root == source_root or source_root in output_root.parents and output_root.name != "fixture":
        raise ValueError("Fixture output must be a dedicated directory, conventionally .run/fixture")
    marker = output_root / ".passiq-fixture"
    if output_root.exists() and any(output_root.iterdir()) and not marker.exists():
        raise ValueError(f"Refusing to overwrite an unmarked directory: {output_root}")
    output_root.mkdir(parents=True, exist_ok=True)
    if marker.exists():
        for directory in ("app", "configs", "dbt_passiq", "manifests", "data", "models", "reports"):
            shutil.rmtree(output_root / directory, ignore_errors=True)
    marker.write_text("PassIQ deterministic fixture workspace\n", encoding="utf-8")
    for directory in ("app", "configs", "dbt_passiq", "manifests"):
        shutil.copytree(source_root / directory, output_root / directory, dirs_exist_ok=True)


def _run_dbt(root: Path) -> None:
    (root / "data/gold").mkdir(parents=True, exist_ok=True)
    previous = os.environ.get("PASSIQ_DUCKDB_PATH")
    os.environ["PASSIQ_DUCKDB_PATH"] = str(root / "data/gold/passiq.duckdb")
    try:
        result = dbtRunner().invoke(
            [
                "build",
                "--project-dir",
                str(root / "dbt_passiq"),
                "--profiles-dir",
                str(root / "dbt_passiq"),
                "--vars",
                json.dumps({"silver_root": (root / "data/silver").as_posix()}),
            ]
        )
    finally:
        environment = DuckDBConnectionManager._ENV
        reset_adapters()
        if environment is not None:
            environment.close()
        DuckDBConnectionManager._ENV = None
        if previous is None:
            os.environ.pop("PASSIQ_DUCKDB_PATH", None)
        else:
            os.environ["PASSIQ_DUCKDB_PATH"] = previous
    if not result.success:
        raise RuntimeError("Fixture dbt build failed")


def reproduce_fixture(source_root: Path, output_root: Path) -> dict:
    """Run raw fixture through normalization, dbt, training, ranking, and media."""
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    prepare_fixture_workspace(source_root, output_root)
    source = write_fixture_source(output_root)
    normalized = normalize_profile("tournament", output_root)
    _run_dbt(output_root)
    trained = train_and_score(output_root)
    ranked = rank_decisions(output_root)
    rankings = __import__("pandas").read_parquet(output_root / "data/gold/decision_rankings.parquet")
    selected = rankings[rankings.selected_pass_association_confident].sort_values(
        ["recommendation_stable", "expected_positive_threat"], ascending=[False, False]
    )
    event_id = str(selected.iloc[0].event_id)
    render_decision(
        scene_for_event(event_id, output_root), output_root / "reports/smoke/decision.png"
    )
    media = render_decision_clip(
        event_id, output_root / "reports/media", output_root, fps=2, duration=10
    )
    verification = verify_artifacts(output_root, require_media=True)
    summary = {
        "source": source,
        "normalized": normalized,
        "model_version": trained["metrics"]["model_version"],
        "ranked": ranked,
        "smoke_event_id": event_id,
        "media": media,
        "verification": verification,
    }
    _write_json(output_root / "reports/fixture_reproduction.json", summary)
    return summary
