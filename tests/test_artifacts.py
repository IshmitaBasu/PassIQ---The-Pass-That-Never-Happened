from __future__ import annotations

import json
from pathlib import Path

import pytest

from passiq.paths import project_root
from passiq.quality.artifacts import verify_artifacts


def test_project_root_rejects_invalid_environment_override(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PASSIQ_PROJECT_ROOT", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="source_data.json"):
        project_root()


@pytest.mark.integration
def test_reproduced_artifacts_and_media_are_verified() -> None:
    root = project_root()
    result = verify_artifacts(root, require_media=True)
    assert result["status"] == "verified"
    assert result["verified_media_manifests"] >= 1


@pytest.mark.integration
def test_media_tampering_is_detected() -> None:
    root = project_root()
    manifests = sorted((root / "reports/media").glob("*.render_manifest.json"))
    manifest_path = manifests[0]
    original = manifest_path.read_text(encoding="utf-8")
    manifest = json.loads(original)
    next(iter(manifest["outputs"].values()))["sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    try:
        with pytest.raises(ValueError, match="Media checksum mismatch"):
            verify_artifacts(root, require_media=True)
    finally:
        manifest_path.write_text(original, encoding="utf-8")
