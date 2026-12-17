"""Audit the pinned World Cup release without fitting a model or changing inputs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def distribution(values: list[int]) -> dict:
    if not values:
        return {"players": 0}
    series = pd.Series(values)
    return {
        "players": len(values),
        "median": float(series.median()),
        "p25": float(series.quantile(0.25)),
        "p75": float(series.quantile(0.75)),
        "at_least_10": int((series >= 10).sum()),
        "at_least_50": int((series >= 50).sum()),
    }


def possession_goal_indices(group: list[dict]) -> tuple[bool, int | None, list[int]]:
    teams = {event.get("possession_team", {}).get("id") for event in group}
    own_goal = any("Own Goal" in event.get("type", {}).get("name", "") for event in group)
    if len(teams) != 1 or None in teams or own_goal:
        return False, None, []
    possession_team = next(iter(teams))
    indices = [
        event["index"] for event in group
        if event.get("type", {}).get("name") == "Shot"
        and event.get("shot", {}).get("outcome", {}).get("name") == "Goal"
        and event.get("team", {}).get("id") == possession_team
    ]
    return True, possession_team, indices


def main() -> None:
    manifest = json.loads((ROOT / "manifests/source_data.json").read_text(encoding="utf-8"))
    splits = json.loads((ROOT / "manifests/splits.json").read_text(encoding="utf-8"))
    split_by_match = {int(match): split for split, ids in splits.items() for match in ids}
    raw_files = sorted((ROOT / "data/raw/events").glob("*.json"))
    if {int(path.stem) for path in raw_files} != set(split_by_match):
        raise ValueError("Raw match IDs must exactly match the pinned split manifest")
    rankings = pd.read_parquet(
        ROOT / "data/gold/decision_rankings.parquet",
        columns=["match_id", "event_id", "selected_pass_association_confident"],
    )
    ranked_events = rankings.groupby(["match_id", "event_id"], as_index=False)[
        "selected_pass_association_confident"
    ].any()
    ranked_ids = set(zip(ranked_events.match_id, ranked_events.event_id, strict=True))
    counts: Counter = Counter()
    split_counts: dict[str, Counter] = defaultdict(Counter)
    passer_counts: Counter = Counter()
    receiver_counts: Counter = Counter()
    shots_by_player: Counter = Counter()
    player_matches: dict[int, set[int]] = defaultdict(set)
    training_players: set[int] = set()
    training_dates: dict[int, list[str]] = defaultdict(list)
    test_passes_by_date: list[tuple[int, str]] = []
    matches_path = ROOT / "data/raw/matches/43/106.json"
    if sha256(matches_path) != manifest["files"]["matches/43/106.json"]["sha256"]:
        raise ValueError("Source checksum mismatch: matches/43/106.json")
    match_dates = {
        int(match["match_id"]): match["match_date"]
        for match in json.loads(matches_path.read_text(encoding="utf-8"))
    }
    if set(match_dates) != set(split_by_match):
        raise ValueError("Match metadata must exactly match the pinned split manifest")
    test_passers: Counter = Counter()
    own_goal_types: Counter = Counter()
    matches_with_positive: dict[str, set[int]] = defaultdict(set)
    for path in raw_files:
        match = int(path.stem)
        entry = manifest["files"][f"events/{match}.json"]
        if sha256(path) != entry["sha256"]:
            raise ValueError(f"Source checksum mismatch: {path.name}")
        events = json.loads(path.read_text(encoding="utf-8"))
        split = split_by_match[match]
        possessions: dict[tuple[int, int], list[dict]] = defaultdict(list)
        for event in events:
            kind = event.get("type", {}).get("name", "")
            if "Own Goal" in kind:
                own_goal_types[kind] += 1
            counts["events"] += 1
            if event.get("possession") is not None:
                counts["events_with_possession"] += 1
            if event.get("possession_team", {}).get("id") is not None:
                counts["events_with_possession_team"] += 1
            if event.get("period", 0) <= 4 and event.get("possession") is not None:
                possessions[(event["period"], event["possession"])].append(event)
            player_id = event.get("player", {}).get("id")
            if player_id is not None:
                player_matches[player_id].add(match)
                if split == "train":
                    training_players.add(player_id)
            if kind == "Shot" and event.get("period", 0) <= 4 and player_id is not None:
                shots_by_player[player_id] += 1
                counts["shots_with_known_player"] += 1
                if event.get("shot", {}).get("statsbomb_xg") is not None:
                    counts["shots_with_known_player_and_xg"] += 1
        for group in possessions.values():
            valid, possession_team, goal_indices = possession_goal_indices(group)
            counts["possession_groups"] += 1
            if not valid:
                counts["ambiguous_or_own_goal_possessions"] += 1
                continue
            if goal_indices:
                split_counts[split]["goal_possessions"] += 1
                matches_with_positive[split].add(match)
            split_counts[split]["eligible_possessions"] += 1
            for event in group:
                if event.get("type", {}).get("name") != "Pass":
                    continue
                counts["passes_non_shootout"] += 1
                team_id = event.get("team", {}).get("id")
                if team_id != possession_team:
                    counts["passes_team_mismatch"] += 1
                    continue
                passer = event.get("player", {}).get("id")
                recipient = event.get("pass", {}).get("recipient", {}).get("id")
                split_counts[split]["eligible_passes"] += 1
                if passer is not None:
                    counts["eligible_passes_with_passer"] += 1
                    passer_counts[passer] += 1
                    if split == "train":
                        training_dates[passer].append(match_dates[match])
                    if split == "test":
                        test_passers[passer] += 1
                        test_passes_by_date.append((passer, match_dates[match]))
                if recipient is not None:
                    counts["eligible_passes_with_recipient"] += 1
                    receiver_counts[recipient] += 1
                positive = any(index > event["index"] for index in goal_indices)
                if positive:
                    split_counts[split]["goal_pass_rows"] += 1
                if (match, event["id"]) in ranked_ids:
                    split_counts[split]["ranked_passes"] += 1
                    if positive:
                        split_counts[split]["ranked_goal_pass_rows"] += 1
    result = {
        "source_commit": manifest["source"]["commit"],
        "source_event_files_verified": len(raw_files),
        "split_manifest_sha256": sha256(ROOT / "manifests/splits.json"),
        "rankings_sha256": sha256(ROOT / "data/gold/decision_rankings.parquet"),
        "counts": dict(counts),
        "splits": {key: dict(value) for key, value in split_counts.items()},
        "matches_with_goal_possessions": {
            key: len(value) for key, value in matches_with_positive.items()
        },
        "ranked_events": len(ranked_events),
        "ranked_events_confident_recorded_association": int(
            ranked_events.selected_pass_association_confident.sum()
        ),
        "player_action_samples": {
            "passing": distribution(list(passer_counts.values())),
            "recorded_receiving": distribution(list(receiver_counts.values())),
            "shots": distribution(list(shots_by_player.values())),
            "matches_with_any_recorded_action": distribution([len(v) for v in player_matches.values()]),
        },
        "test_passes_passer_seen_in_any_train_match": sum(
            n for player, n in test_passers.items() if player in training_players
        ),
        "test_passes_with_known_passer": sum(test_passers.values()),
        "test_passes_with_passer_in_strictly_earlier_training_match_date": sum(
            any(prior < date for prior in training_dates[player])
            for player, date in test_passes_by_date
        ),
        "own_goal_events": dict(own_goal_types),
        "definition": "Non-shootout passes by possession team with a later same-possession team shot goal; ambiguous and own-goal possession groups excluded.",
        "limitations": "Counts use observed final data and are a feasibility audit, not leakage-safe player features. Split overlap ignores chronology and is an optimistic upper bound. Repeated passes in a possession are not independent goals.",
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
