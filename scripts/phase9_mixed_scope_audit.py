"""Feasibility audit of a mixed-competition sample; not a final test set."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase9_expanded_audit import count_test_goals, git_blob
from phase9_feasibility import possession_goal_indices
from phase9_scope_catalog import COMMIT, SOURCE, TREE_URL, digest, get_bytes

ROOT = Path(__file__).resolve().parents[1]
SCOPES = {
    (43, 3): ("train", "world_cup_2018"),
    (55, 43): ("train", "euro_2020"),
    (43, 106): ("validation", "world_cup_2022"),
    (1267, 107): ("feasibility", "afcon_2023"),
    (223, 282): ("feasibility", "copa_2024"),
    (9, 281): ("feasibility", "bundesliga_2024"),
}


def visible_counts(events: list[dict], frames: list[dict]) -> dict:
    by_id = {frame.get("event_uuid"): frame for frame in frames}
    groups = defaultdict(list)
    for event in events:
        if isinstance(event.get("period"), int) and 1 <= event["period"] <= 4 and event.get("possession") is not None:
            groups[(event["period"], event["possession"])].append(event)
    counts = Counter()
    for group in groups.values():
        valid, team, goals = possession_goal_indices(group)
        if not valid:
            continue
        positive_visible = False
        for event in group:
            if event.get("type", {}).get("name") != "Pass" or event.get("team", {}).get("id") != team:
                continue
            frame = by_id.get(event.get("id"))
            if frame is None:
                continue
            counts["eligible_passes_with_frame"] += 1
            candidates = [p for p in frame.get("freeze_frame", []) if p.get("teammate") is True and not p.get("actor") and len(p.get("location") or []) == 2]
            if candidates:
                counts["passes_with_visible_teammate"] += 1
                if any(index > event["index"] for index in goals):
                    counts["positive_passes_with_visible_teammate"] += 1
                    positive_visible = True
        if positive_visible:
            counts["goal_possessions_with_visible_teammate"] += 1
    return dict(counts)


def build(inventory: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Choose a fresh output directory: {output}")
    catalog = json.loads((inventory / "scope_inventory.json").read_text(encoding="utf-8"))
    if catalog["source_commit"] != COMMIT:
        raise ValueError("Source revision mismatch")
    tree_bytes = get_bytes(TREE_URL)
    tree = json.loads(tree_bytes)
    if tree.get("truncated"):
        raise ValueError("Source tree truncated")
    blobs = {x["path"]: x["sha"] for x in tree["tree"] if x.get("type") == "blob"}
    expected = {x["path"]: x["sha256"] for x in catalog["source_files"]}
    matches = {}
    manifest = []
    for (competition, season), (split, name) in SCOPES.items():
        path = f"data/matches/{competition}/{season}.json"
        raw = (inventory / path).read_bytes()
        if digest(raw) != expected[path] or git_blob(raw) != blobs.get(path):
            raise ValueError(f"Metadata mismatch: {path}")
        manifest.append({"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]})
        for match in json.loads(raw):
            if name == "bundesliga_2024" and match["match_date"] < "2024-01-01":
                continue
            mid = int(match["match_id"])
            if mid in matches:
                raise ValueError("Duplicate match")
            matches[mid] = {"split": split, "competition": name, "date": match["match_date"], "score_goals": match["home_score"] + match["away_score"]}
    dates = {s: [m["date"] for m in matches.values() if m["split"] == s] for s in ("train", "validation", "feasibility")}
    if not (max(dates["train"]) < min(dates["validation"]) and max(dates["validation"]) < min(dates["feasibility"])):
        raise ValueError("Candidate dates are not chronological")
    paths = []
    for mid, meta in matches.items():
        if meta["split"] in ("train", "feasibility"):
            paths.append(f"data/lineups/{mid}.json")
        if meta["split"] == "feasibility":
            paths.append(f"data/events/{mid}.json")
            frame_path = f"data/three-sixty/{mid}.json"
            if frame_path in blobs:
                paths.append(frame_path)
    if any(path not in blobs for path in paths):
        raise ValueError("Required source file missing")
    def fetch(path):
        raw = get_bytes(f"{SOURCE}/{path}")
        if git_blob(raw) != blobs[path]:
            raise ValueError(f"Blob mismatch: {path}")
        return path, raw
    with ThreadPoolExecutor(max_workers=8) as executor:
        downloaded = dict(executor.map(fetch, sorted(paths)))
    players = defaultdict(set)
    summaries = defaultdict(Counter)
    outcomes = defaultdict(Counter)
    visible = defaultdict(Counter)
    for mid, meta in matches.items():
        name, split = meta["competition"], meta["split"]
        summaries[name]["matches"] += 1
        summaries[name]["match_score_goals"] += meta["score_goals"]
        lineup_path = f"data/lineups/{mid}.json"
        if lineup_path in downloaded:
            for team in json.loads(downloaded[lineup_path]):
                for player in team.get("lineup", []):
                    if player.get("player_id") is not None and player.get("positions"):
                        players[name].add(player["player_id"])
        if split == "feasibility":
            events = json.loads(downloaded[f"data/events/{mid}.json"])
            outcomes[name].update(count_test_goals(events))
            frame_path = f"data/three-sixty/{mid}.json"
            if frame_path in downloaded:
                summaries[name]["matches_with_360_file"] += 1
                visible[name].update(visible_counts(events, json.loads(downloaded[frame_path])))
    training_players = players["world_cup_2018"] | players["euro_2020"]
    for name in ("afcon_2023", "copa_2024", "bundesliga_2024"):
        summaries[name]["active_lineup_players"] = len(players[name])
        summaries[name]["active_lineup_players_seen_in_train"] = len(players[name] & training_players)
    manifest += [{"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]} for path, raw in sorted(downloaded.items())]
    report = {"status": "exploratory_feasibility_only", "source_commit": COMMIT, "tree_sha256": digest(tree_bytes), "builder_sha256": digest(Path(__file__).read_bytes()), "competition_summary": {k: dict(v) for k, v in summaries.items()}, "feasibility_outcomes": {k: dict(v) for k, v in outcomes.items()}, "feasibility_360": {k: dict(v) for k, v in visible.items()}, "source_files": manifest, "limitations": ["Outcomes were inspected: this sample is not an untouched final test.", "Lineup overlap is an optimistic identity upper bound, not proof of sufficient historical player events or minutes.", "Mixed national-team and club populations need separate evaluation; pooled counts do not demonstrate generalization.", "Visible teammates are anonymous and frame presence is not validated pipeline eligibility or player identity.", "Only shot-goal possessions under the existing exploratory rule are counted; own-goal and ambiguous groups are excluded."]}
    output.mkdir(parents=True)
    (output / "mixed_scope_audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {k: v for k, v in report.items() if k != "source_files"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, default=ROOT / ".run/phase9-scope-inventory-v2")
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-mixed-scope-audit")
    args = parser.parse_args()
    print(json.dumps(build(args.inventory, args.output), indent=2))
