"""Build exploratory as-of-match player-history snapshots; never deploy these estimates."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd
from phase9_context_baseline import TRAIN_END, split_for_date
from phase9_feasibility import sha256

ROOT = Path(__file__).resolve().parents[1]
PRIOR_ACTIONS = 50
CONTEXT_PRIOR = 20
SET_PIECES = {"Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off"}


def historical_actions(match: dict, events: list[dict]) -> tuple[list[dict], list[dict], set[int]]:
    passes, shots, observed_passers = [], [], set()
    for event in events:
        if event.get("period", 0) not in (1, 2, 3, 4):
            continue
        player = event.get("player", {}).get("id")
        if player is None:
            continue
        kind = event.get("type", {}).get("name")
        if kind == "Pass":
            observed_passers.add(player)
            action = event.get("pass", {})
            if action.get("type", {}).get("name") in SET_PIECES:
                continue
            origin, end = event.get("location") or [], action.get("end_location") or []
            length = action.get("length")
            if len(origin) < 2 or len(end) < 2 or length is None:
                continue
            completed = action.get("outcome") is None
            # Retrospective action difficulty uses the recorded endpoint and is never a pre-pass feature.
            context = ("short" if length < 15 else "medium" if length < 30 else "long", int(bool(event.get("under_pressure"))))
            passes.append({"player_id": player, "match_id": match["match_id"], "date": match["match_date"], "context": context, "completed": int(completed), "progress": float(end[0] - origin[0]) if completed else 0.0})
        elif kind == "Shot":
            shot = event.get("shot", {})
            xg = shot.get("statsbomb_xg")
            if isinstance(xg, (int, float)) and 0 <= xg <= 1:
                shots.append({"player_id": player, "match_id": match["match_id"], "date": match["match_date"], "xg": float(xg), "goal": int(shot.get("outcome", {}).get("name") == "Goal")})
    return passes, shots, observed_passers


def summarize_passing(history: pd.DataFrame) -> dict[int, dict]:
    """Leave the evaluated player's own actions out of every contextual reference."""
    if history.empty:
        return {}
    grouped = {key: group for key, group in history.groupby("context")}
    overall = history[["completed", "progress"]].agg(["count", "sum"])
    player_total = history.groupby("player_id")[["completed", "progress"]].agg(["count", "sum"])
    results = {}
    for player, actions in history.groupby("player_id"):
        others_n = int(overall.loc["count", "completed"] - player_total.loc[player, ("completed", "count")])
        if not others_n:
            continue
        global_completion = (overall.loc["sum", "completed"] - player_total.loc[player, ("completed", "sum")]) / others_n
        global_progress = (overall.loc["sum", "progress"] - player_total.loc[player, ("progress", "sum")]) / others_n
        residual_completion, residual_progress = [], []
        for context, player_actions in actions.groupby("context"):
            reference = grouped[context]
            count = len(reference) - len(player_actions)
            expected_completion = (reference.completed.sum() - player_actions.completed.sum() + CONTEXT_PRIOR * global_completion) / (count + CONTEXT_PRIOR)
            expected_progress = (reference.progress.sum() - player_actions.progress.sum() + CONTEXT_PRIOR * global_progress) / (count + CONTEXT_PRIOR)
            residual_completion.extend(player_actions.completed - expected_completion)
            residual_progress.extend(player_actions.progress - expected_progress)
        n = len(actions)
        result = {"passing_n": n, "passing_matches": int(actions.match_id.nunique()), "passing_history_from": actions.date.min(), "passing_history_through": actions.date.max()}
        for name, residual in (("completion_over_context", residual_completion), ("completed_x_displacement_over_context", residual_progress)):
            series = pd.Series(residual, dtype=float)
            estimate = float(series.sum() / (n + PRIOR_ACTIONS))
            # Conditional normal approximation; no uncertainty in the reference or selection adjustment.
            se = float(series.std(ddof=1) * math.sqrt(n) / (n + PRIOR_ACTIONS)) if n >= 2 else None
            result[name] = estimate
            result[name + "_interval_low"] = estimate - 1.96 * se if se is not None else None
            result[name + "_interval_high"] = estimate + 1.96 * se if se is not None else None
        results[int(player)] = result
    return results


def summarize_finishing(history: pd.DataFrame) -> dict[int, dict]:
    if history.empty:
        return {}
    result = {}
    for player, shots in history.groupby("player_id"):
        n = len(shots)
        estimate = float((shots.goal - shots.xg).sum() / (n + PRIOR_ACTIONS))
        variance = float((shots.xg * (1 - shots.xg)).sum())
        se = math.sqrt(variance) / (n + PRIOR_ACTIONS)
        result[int(player)] = {"finishing_n": n, "finishing_matches": int(shots.match_id.nunique()), "finishing_history_from": shots.date.min(), "finishing_history_through": shots.date.max(), "finishing_goals_minus_xg_per_shot": estimate, "finishing_interval_low": estimate - 1.96 * se, "finishing_interval_high": estimate + 1.96 * se}
    return result


def snapshots(matches: list[dict], events_by_match: dict[int, list[dict]]) -> pd.DataFrame:
    actions = {match["match_id"]: historical_actions(match, events_by_match[match["match_id"]]) for match in matches}
    passes = [action for match in matches if match["match_date"] <= TRAIN_END for action in actions[match["match_id"]][0]]
    shots = [action for match in matches if match["match_date"] <= TRAIN_END for action in actions[match["match_id"]][1]]
    rows = []
    for date in sorted({match["match_date"] for match in matches}):
        pass_history = pd.DataFrame([action for action in passes if action["date"] < date])
        shot_history = pd.DataFrame([action for action in shots if action["date"] < date])
        passing, finishing = summarize_passing(pass_history), summarize_finishing(shot_history)
        reference_last = max((action["date"] for action in passes if action["date"] < date), default=None)
        for match in sorted((item for item in matches if item["match_date"] == date), key=lambda item: item["match_id"]):
            for player in sorted(actions[match["match_id"]][2]):
                row = {"match_id": match["match_id"], "match_date": date, "split": split_for_date(date), "player_id": player, "history_latest_date": reference_last, "history_scope": "strictly_earlier_training_match_dates", "passing_status": "player_history" if player in passing else "unavailable", "finishing_status": "player_history" if player in finishing else "unavailable", "receiving_status": "unavailable", "prior_fallback": "context_only", "reference_period_start": min((action["date"] for action in passes if action["date"] < date), default=None)}
                row.update(passing.get(player, {}))
                row.update(finishing.get(player, {}))
                rows.append(row)
    return pd.DataFrame(rows)


def build(output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a fresh directory: {output}")
    manifest_path = ROOT / "manifests/source_data.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    matches_path = ROOT / "data/raw/matches/43/106.json"
    if sha256(matches_path) != manifest["files"]["matches/43/106.json"]["sha256"]:
        raise ValueError("Match metadata checksum mismatch")
    matches = json.loads(matches_path.read_text(encoding="utf-8"))
    if len(matches) != 64 or len({match["match_id"] for match in matches}) != 64:
        raise ValueError("Expected the complete 64-match World Cup release")
    events_by_match = {}
    for match in matches:
        relative = f"events/{match['match_id']}.json"
        path = ROOT / "data/raw" / relative
        if sha256(path) != manifest["files"][relative]["sha256"]:
            raise ValueError(f"Event checksum mismatch: {relative}")
        events_by_match[match["match_id"]] = json.loads(path.read_text(encoding="utf-8"))
    table = snapshots(matches, events_by_match)
    if table.duplicated(["match_id", "player_id"]).any():
        raise ValueError("Duplicate player/match snapshot")
    output.mkdir(parents=True)
    table.to_parquet(output / "player_history.parquet", index=False)
    coverage = {}
    for split, group in table.groupby("split"):
        coverage[split] = {"snapshots": len(group), "passing_available": int(group.passing_status.eq("player_history").sum()), "finishing_available": int(group.finishing_status.eq("player_history").sum()), "context_only_fallback": int(group.passing_status.eq("unavailable").sum())}
    report = {"status": "exploratory_not_for_deployment", "version": "phase9-player-history-v1", "source_commit": manifest["source"]["commit"], "source_manifest_sha256": sha256(manifest_path), "builder_sha256": sha256(Path(__file__)), "split_definition_sha256": sha256(ROOT / "scripts/phase9_context_baseline.py"), "train_through": TRAIN_END, "prior_actions": PRIOR_ACTIONS, "context_prior_actions": CONTEXT_PRIOR, "coverage": coverage, "output_sha256": {"player_history.parquet": sha256(output / "player_history.parquet")}, "limitations": ["Normal intervals are conditional approximations, not calibrated posterior or causal effects.", "Finishing samples are sparse; estimates are not validated.", "Receiving is unavailable: retention and role semantics have not been validated.", "Anonymous hypothetical receivers cannot be named or assigned individual estimates.", "Context adjustment uses only pass length and pressure; unmeasured difficulty remains.", "All histories use only strictly earlier dates from training matches; same-day history is excluded."]}
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-player-history")
    print(json.dumps(build(parser.parse_args().output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
