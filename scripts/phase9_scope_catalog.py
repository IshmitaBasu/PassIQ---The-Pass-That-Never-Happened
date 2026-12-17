"""Inventory match metadata and file availability at the existing source revision."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
SOURCE = f"https://raw.githubusercontent.com/hudl/open-data/{COMMIT}"
TREE_URL = f"https://api.github.com/repos/hudl/open-data/git/trees/{COMMIT}?recursive=1"
# Historical event-only tournaments can provide player history, but are not 360 datasets.
EXTRA_EVENT_SCOPES = {(43, 3), (223, 282)}


def get_bytes(url: str) -> bytes:
    result = subprocess.run(
        ["curl", "--fail", "--location", "--silent", "--show-error", "--retry", "2", "--retry-delay", "1", "--max-time", "90", "--user-agent", "PassIQ-research-audit", url],
        check=True, capture_output=True,
    )
    return result.stdout


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(competition: dict, matches: list[dict], files: set[str]) -> dict:
    match_ids = [str(match["match_id"]) for match in matches]
    if len(set(match_ids)) != len(match_ids):
        raise ValueError("Duplicate match IDs in match metadata")
    coverage = {}
    for folder in ("events", "lineups", "three-sixty"):
        coverage[folder] = sum(f"data/{folder}/{match_id}.json" in files for match_id in match_ids)
    dates = [match["match_date"] for match in matches if match.get("match_date")]
    return {
        "competition_id": competition["competition_id"], "season_id": competition["season_id"],
        "competition": competition["competition_name"], "season": competition["season_name"],
        "gender": competition["competition_gender"], "matches": len(matches),
        "first_match_date": min(dates) if dates else None, "last_match_date": max(dates) if dates else None,
        "missing_match_dates": len(matches) - len(dates), "file_coverage": coverage,
        "matches_by_year": dict(sorted(Counter(date[:4] for date in dates).items())),
    }


def build(output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a fresh directory: {output}")
    competitions_bytes = get_bytes(f"{SOURCE}/data/competitions.json")
    competitions = json.loads(competitions_bytes)
    tree_bytes = get_bytes(TREE_URL)
    tree = json.loads(tree_bytes)
    if tree.get("truncated"):
        raise ValueError("GitHub tree was truncated; cannot assert match-level coverage")
    files = {item["path"] for item in tree["tree"] if item.get("type") == "blob"}
    results = []
    sources = [{"path": "data/competitions.json", "url": f"{SOURCE}/data/competitions.json", "sha256": digest(competitions_bytes)}, {"path": "git-tree", "url": TREE_URL, "sha256": digest(tree_bytes)}]
    metadata_bytes = {}
    candidates = [
        row for row in competitions
        if row.get("match_available_360")
        or (row["competition_id"], row["season_id"]) in EXTRA_EVENT_SCOPES
    ]
    for competition in candidates:
        rel = f"data/matches/{competition['competition_id']}/{competition['season_id']}.json"
        data = get_bytes(f"{SOURCE}/{rel}")
        metadata_bytes[rel] = data
        results.append(inventory(competition, json.loads(data), files))
        sources.append({"path": rel, "url": f"{SOURCE}/{rel}", "sha256": digest(data)})
    output.mkdir(parents=True)
    for rel, data in metadata_bytes.items():
        path = output / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (output / "competitions.json").write_bytes(competitions_bytes)
    report = {"source_commit": COMMIT, "status": "scope_inventory_only", "candidate_count": len(results), "candidates": results, "source_files": sources, "warnings": ["360 catalog metadata and file existence do not establish frame quality or identity.", "Counts describe match files, not goal outcomes, minutes, player identity overlap or validated role coverage.", "No scoring model or final test split is approved by this inventory."]}
    (output / "scope_inventory.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-scope-inventory")
    print(json.dumps(build(parser.parse_args().output), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
