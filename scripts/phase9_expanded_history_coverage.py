"""Audit prior action counts for recorded passers, not skill or model performance."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase9_expanded_audit import git_blob
from phase9_mixed_scope_audit import SCOPES
from phase9_player_history import historical_actions
from phase9_scope_catalog import COMMIT, SOURCE, TREE_URL, digest, get_bytes

ROOT = Path(__file__).resolve().parents[1]


def coverage(history: dict[int, Counter], evaluation: Counter) -> dict:
    """Count both player-match snapshots and eligible recorded-pass opportunities."""
    totals = Counter()
    for player, weight in evaluation.items():
        prior = history.get(player, Counter())
        for feature in ("passes", "shots"):
            n = prior[feature]
            for threshold in (1, 10, 50):
                if n >= threshold:
                    totals[f"{feature}_at_least_{threshold}_player_matches"] += 1
                    totals[f"{feature}_at_least_{threshold}_evaluation_passes"] += weight
        totals["player_match_snapshots"] += 1
        totals["eligible_evaluation_passes"] += weight
    keys = [f"{kind}_at_least_{threshold}_{unit}" for kind in ("passes", "shots") for threshold in (1, 10, 50) for unit in ("player_matches", "evaluation_passes")]
    return {key: totals[key] for key in ["player_match_snapshots", "eligible_evaluation_passes", *keys]}


def build(inventory: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Choose a fresh output directory: {output}")
    catalog = json.loads((inventory / "scope_inventory.json").read_text(encoding="utf-8"))
    if catalog["source_commit"] != COMMIT:
        raise ValueError("Source revision mismatch")
    tree_bytes = get_bytes(TREE_URL)
    tree = json.loads(tree_bytes)
    if tree.get("truncated"):
        raise ValueError("Truncated source tree")
    blobs = {item["path"]: item["sha"] for item in tree["tree"] if item.get("type") == "blob"}
    expected = {item["path"]: item["sha256"] for item in catalog["source_files"]}
    matches, manifest = [], []
    for (competition, season), (split, name) in SCOPES.items():
        if split == "validation":
            continue
        path = f"data/matches/{competition}/{season}.json"
        raw = (inventory / path).read_bytes()
        if digest(raw) != expected[path] or git_blob(raw) != blobs.get(path):
            raise ValueError(f"Metadata mismatch: {path}")
        manifest.append({"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]})
        for match in json.loads(raw):
            if name == "bundesliga_2024" and match["match_date"] < "2024-01-01":
                continue
            matches.append({"match_id": match["match_id"], "match_date": match["match_date"], "split": split, "competition": name})
    ids = [m["match_id"] for m in matches]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate match ID")
    if max(m["match_date"] for m in matches if m["split"] == "train") >= min(m["match_date"] for m in matches if m["split"] == "feasibility"):
        raise ValueError("Training is not strictly earlier than feasibility")
    def fetch(match):
        path = f"data/events/{match['match_id']}.json"
        raw = get_bytes(f"{SOURCE}/{path}")
        if git_blob(raw) != blobs.get(path):
            raise ValueError(f"Blob mismatch: {path}")
        passes, shots, _ = historical_actions(match, json.loads(raw))
        return match, passes, shots, {"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]}
    history = defaultdict(Counter)
    evaluation = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        for match, passes, shots, entry in executor.map(fetch, matches):
            manifest.append(entry)
            if match["split"] == "train":
                for action in passes:
                    history[action["player_id"]]["passes"] += 1
                for action in shots:
                    history[action["player_id"]]["shots"] += 1
            else:
                evaluation.append((match["competition"], Counter(p["player_id"] for p in passes)))
    totals = defaultdict(Counter)
    for competition, players in evaluation:
        totals[competition].update(coverage(history, players))
        totals["pooled"].update(coverage(history, players))
    report = {"status": "exploratory_coverage_only", "source_commit": COMMIT, "tree_sha256": digest(tree_bytes), "builder_sha256": digest(Path(__file__).read_bytes()), "action_definition_sha256": digest((ROOT / "scripts/phase9_player_history.py").read_bytes()), "training_matches": sum(m["split"] == "train" for m in matches), "feasibility_matches": sum(m["split"] == "feasibility" for m in matches), "training_player_ids_with_actions": len(history), "coverage": {name: dict(result) for name, result in totals.items()}, "source_files": sorted(manifest, key=lambda x: x["path"]), "limitations": ["Counts are descriptive thresholds, not validated minimums or skill estimates.", "The 2022 validation tournament and all feasibility matches are excluded from history.", "Evaluation weights count eligible recorded passes, not independent players or possessions.", "Only recorded passer identities are used; 360 teammates remain anonymous.", "The feasibility period was already inspected and is not an untouched final test.", "Training histories are pooled across international competitions; transfer across populations is not established."]}
    output.mkdir(parents=True)
    (output / "expanded_history_coverage.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return {k: v for k, v in report.items() if k != "source_files"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, default=ROOT / ".run/phase9-scope-inventory-v2")
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-expanded-history-coverage")
    args = parser.parse_args()
    print(json.dumps(build(args.inventory, args.output), indent=2))
