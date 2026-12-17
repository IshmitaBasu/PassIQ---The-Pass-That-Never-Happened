"""Audit a pinned, non-promotable international tournament scope without training."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase9_feasibility import possession_goal_indices
from phase9_scope_catalog import COMMIT, SOURCE, TREE_URL, digest, get_bytes

ROOT = Path(__file__).resolve().parents[1]
SCOPES = {(55, 43): "train", (43, 106): "validation", (55, 282): "test"}


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def count_test_goals(events: list[dict]) -> dict:
    groups: dict[tuple[int, int], list[dict]] = defaultdict(list)
    missing = 0
    for event in events:
        period, possession = event.get("period"), event.get("possession")
        if isinstance(period, int) and 1 <= period <= 4:
            if possession is None:
                missing += 1
            else:
                groups[(period, possession)].append(event)
    counts = Counter({"groups": len(groups), "missing_possession_events": missing})
    for group in groups.values():
        valid, team, goals = possession_goal_indices(group)
        if not valid:
            counts["excluded_ambiguous_or_own_goal_groups"] += 1
            continue
        counts["valid_groups"] += 1
        if goals:
            counts["goal_possessions"] += 1
        for event in group:
            if event.get("type", {}).get("name") == "Pass" and event.get("team", {}).get("id") == team:
                counts["eligible_passes"] += 1
                if any(index > event["index"] for index in goals):
                    counts["positive_pass_rows"] += 1
    return dict(counts)


def build(inventory_dir: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a fresh directory: {output}")
    inventory = json.loads((inventory_dir / "scope_inventory.json").read_text(encoding="utf-8"))
    if inventory["source_commit"] != COMMIT:
        raise ValueError("Inventory uses a different source revision")
    tree_bytes = get_bytes(TREE_URL)
    tree = json.loads(tree_bytes)
    if tree.get("truncated"):
        raise ValueError("Pinned tree is truncated")
    blobs = {item["path"]: item["sha"] for item in tree["tree"] if item.get("type") == "blob"}
    expected_metadata = {source["path"]: source["sha256"] for source in inventory["source_files"]}
    match_details = {}
    metadata_files = []
    for (competition, season), split in SCOPES.items():
        rel = f"data/matches/{competition}/{season}.json"
        raw = (inventory_dir / rel).read_bytes()
        if digest(raw) != expected_metadata[rel] or git_blob(raw) != blobs.get(rel):
            raise ValueError(f"Inventory metadata checksum mismatch: {rel}")
        metadata_files.append({"path": rel, "url": f"{SOURCE}/{rel}", "sha256": digest(raw), "git_blob_sha1": blobs[rel]})
        for match in json.loads(raw):
            match_id = int(match["match_id"])
            if match_id in match_details:
                raise ValueError(f"Duplicate match ID: {match_id}")
            match_details[match_id] = {"split": split, "date": match["match_date"], "score_goals": match["home_score"] + match["away_score"]}
    train_dates = [v["date"] for v in match_details.values() if v["split"] == "train"]
    val_dates = [v["date"] for v in match_details.values() if v["split"] == "validation"]
    test_dates = [v["date"] for v in match_details.values() if v["split"] == "test"]
    if not (max(train_dates) < min(val_dates) and max(val_dates) < min(test_dates)):
        raise ValueError("Candidate tournament periods are not strictly chronological")
    paths = [f"data/lineups/{match_id}.json" for match_id in match_details]
    paths += [f"data/events/{match_id}.json" for match_id, meta in match_details.items() if meta["split"] == "test"]
    for rel in paths:
        if rel not in blobs:
            raise ValueError(f"Required pinned file absent: {rel}")
    def fetch(rel: str) -> tuple[str, bytes]:
        data = get_bytes(f"{SOURCE}/{rel}")
        if git_blob(data) != blobs[rel]:
            raise ValueError(f"Git blob mismatch: {rel}")
        return rel, data

    with ThreadPoolExecutor(max_workers=8) as executor:
        downloaded = dict(executor.map(fetch, sorted(paths)))
    players: dict[str, set[int]] = defaultdict(set)
    team_players: dict[str, set[tuple[int, int]]] = defaultdict(set)
    lineup_counts: dict[str, Counter] = defaultdict(Counter)
    test_outcomes: Counter = Counter()
    split_summary: dict[str, Counter] = defaultdict(Counter)
    for match_id, meta in match_details.items():
        split = meta["split"]
        split_summary[split]["matches"] += 1
        split_summary[split]["match_score_goals"] += meta["score_goals"]
        for team in json.loads(downloaded[f"data/lineups/{match_id}.json"]):
            for player in team.get("lineup", []):
                lineup_counts[split]["roster_entries"] += 1
                player_id = player.get("player_id")
                if player_id is None:
                    lineup_counts[split]["missing_player_id"] += 1
                    continue
                positions = player.get("positions") or []
                if not positions:
                    lineup_counts[split]["no_position_intervals"] += 1
                    continue
                players[split].add(player_id)
                team_players[split].add((team["team_id"], player_id))
                lineup_counts[split]["player_match_with_position_intervals"] += 1
                for position in positions:
                    lineup_counts[split]["position_intervals"] += 1
                    if position.get("position_id") is None:
                        lineup_counts[split]["intervals_missing_role_id"] += 1
                    if position.get("from") is None:
                        lineup_counts[split]["intervals_missing_start"] += 1
                    if position.get("to") is None:
                        lineup_counts[split]["intervals_open_ended"] += 1
        if split == "test":
            test_outcomes.update(count_test_goals(json.loads(downloaded[f"data/events/{match_id}.json"])))
    files = metadata_files + [{"path": rel, "url": f"{SOURCE}/{rel}", "sha256": digest(data), "git_blob_sha1": blobs[rel]} for rel, data in sorted(downloaded.items())]
    report = {
        "status": "no_go_candidate_not_approved", "source_commit": COMMIT,
        "tree_url": TREE_URL, "tree_response_sha256": digest(tree_bytes), "builder_sha256": digest(Path(__file__).read_bytes()),
        "candidate": {"train": "UEFA Euro 2020 (played 2021)", "validation": "FIFA World Cup 2022", "test": "UEFA Euro 2024"},
        "splits": {split: dict(counts) for split, counts in split_summary.items()},
        "lineup_coverage": {split: dict(counts) for split, counts in lineup_counts.items()},
        "distinct_active_lineup_players": {split: len(ids) for split, ids in players.items()},
        "test_active_players_seen_in_train": len(players["test"] & players["train"]),
        "test_active_player_team_pairs_seen_in_train": len(team_players["test"] & team_players["train"]),
        "test_outcome_audit": dict(test_outcomes),
        "source_files": files,
        "limitations": ["Player overlap is roster interval presence, not verified event-level history or minutes.", "Open-ended intervals require match-end and stoppage-time reconciliation; minutes and identity at each event remain unvalidated.", "Test outcome rule excludes own-goal and ambiguous possessions, so this is not a final label definition.", "The 2024 test period was inspected during feasibility; it is not an untouched final test set.", "No 360 actor identities are inferred, and 360 frame quality was not examined."],
    }
    output.mkdir(parents=True)
    (output / "expanded_scope_audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {key: value for key, value in report.items() if key != "source_files"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, default=ROOT / ".run/phase9-scope-inventory")
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-expanded-audit")
    args = parser.parse_args()
    print(json.dumps(build(args.inventory, args.output), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
