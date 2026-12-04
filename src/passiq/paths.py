from __future__ import annotations

import os
from pathlib import Path


def project_root() -> Path:
    """Locate the repository from this installed source tree or current directory."""
    configured = os.environ.get("PASSIQ_PROJECT_ROOT")
    if configured:
        root = Path(configured).expanduser().resolve()
        if not (root / "manifests" / "source_data.json").exists():
            raise FileNotFoundError(
                f"PASSIQ_PROJECT_ROOT does not contain manifests/source_data.json: {root}"
            )
        return root
    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        if (candidate / "manifests" / "source_data.json").exists():
            return candidate
    return Path(__file__).resolve().parents[2]

