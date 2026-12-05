import hashlib
import json

import pytest

from passiq.phase8 import verify_phase8_package


def test_phase8_output_verification_detects_tampering(tmp_path):
    output = tmp_path / "reports" / "phase8"
    output.mkdir(parents=True)
    artifact = output / "figure.png"
    artifact.write_bytes(b"verified")
    checksum = hashlib.sha256(artifact.read_bytes()).hexdigest()
    manifest = {
        "model_version": "test-model",
        "source_commit": "test-source",
        "artifacts": [{"path": "reports/phase8/figure.png", "sha256": checksum}],
        "input_artifacts": [],
    }
    (output / "release_manifest.json").write_text(json.dumps(manifest))

    result = verify_phase8_package(tmp_path, require_inputs=False)
    assert result["status"] == "phase8-verified"
    assert result["verified_files"] == 1

    artifact.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_phase8_package(tmp_path, require_inputs=False)
