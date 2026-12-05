import hashlib
import json

import pytest

from passiq.deployment import FLAGSHIP_EVENT_ID, deployment_root, verify_deployment_package


def test_deployment_root_falls_back_to_hosted_bundle(tmp_path):
    analytical = tmp_path / "data" / "gold"
    analytical.mkdir(parents=True)
    hosted = tmp_path / "deployment" / "artifacts" / "data" / "gold"
    hosted.mkdir(parents=True)
    (hosted / "decision_rankings.parquet").touch()
    (hosted / "passiq.duckdb").touch()

    assert deployment_root(tmp_path) == tmp_path / "deployment" / "artifacts"


def test_deployment_verification_detects_tampering(tmp_path):
    output = tmp_path / "deployment" / "artifacts"
    output.mkdir(parents=True)
    artifact = output / "evidence.txt"
    artifact.write_text("verified\n", encoding="utf-8")
    checksum = hashlib.sha256(artifact.read_bytes()).hexdigest()
    manifest = {
        "package": "passiq-hosted-decision-room",
        "flagship_event_id": FLAGSHIP_EVENT_ID,
        "ranked_events": 1,
        "candidate_options": 1,
        "artifacts": [{"path": "evidence.txt", "bytes": artifact.stat().st_size, "sha256": checksum}],
    }
    (output / "deployment_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    artifact.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="wrong size|checksum mismatch"):
        verify_deployment_package(tmp_path)
