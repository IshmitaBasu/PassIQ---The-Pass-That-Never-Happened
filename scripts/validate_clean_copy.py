from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _repository_files(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return [root / line for line in result.stdout.splitlines() if line]


def main() -> None:
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="passiq-clean-copy-") as temporary:
        clone = Path(temporary) / "PassIQ"
        for source_path in _repository_files(source):
            relative = source_path.relative_to(source)
            target = clone / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target)

        environment = os.environ.copy()
        existing_pythonpath = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = os.pathsep.join(
            value for value in (str(clone / "src"), existing_pythonpath) if value
        )
        environment["MPLBACKEND"] = "Agg"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "passiq.cli",
                "reproduce-fixture",
                "--output-root",
                ".run/fixture",
            ],
            cwd=clone,
            env=environment,
            check=True,
        )
        environment["PASSIQ_PROJECT_ROOT"] = str(clone / ".run/fixture")
        subprocess.run(
            [sys.executable, "-m", "pytest", "-m", "integration"],
            cwd=clone,
            env=environment,
            check=True,
        )
        evidence = clone / ".run/fixture/reports/fixture_reproduction.json"
        summary = json.loads(evidence.read_text(encoding="utf-8"))
        print(
            json.dumps(
                {
                    "status": "clean-copy-verified",
                    "model_version": summary["model_version"],
                    "artifact_set_sha256": summary["verification"]["artifact_set_sha256"],
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
