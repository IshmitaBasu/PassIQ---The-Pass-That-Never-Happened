"""Chronological exploratory comparison of context and recorded-passer history."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from phase9_context_baseline import FEATURES, SEED, calibration_bins, metrics, paired_bootstrap, rows_for_match
from phase9_expanded_audit import git_blob
from phase9_mixed_scope_audit import SCOPES
from phase9_player_history import historical_actions, summarize_passing
from phase9_scope_catalog import COMMIT, SOURCE, TREE_URL, digest, get_bytes

ROOT = Path(__file__).resolve().parents[1]
SKILL = ["completion_over_context", "completed_x_displacement_over_context", "passing_n_log"]


def build_rows(matches, actions):
    """Use only training matches on strictly earlier dates, including for training rows."""
    rows = []
    cache = {}
    for date in sorted({m["match_date"] for m in matches}):
        prior_matches = tuple(m["match_id"] for m in matches if m["split"] == "train" and m["match_date"] < date)
        if prior_matches not in cache:
            prior = [p for mid in prior_matches for p in actions[mid][0]]
            cache[prior_matches] = summarize_passing(pd.DataFrame(prior)) if prior else {}
        estimates = cache[prior_matches]
        for match in (m for m in matches if m["match_date"] == date):
            mid = match["match_id"]
            for row in actions[mid][2]:
                player = row.pop("player_id", None)
                history = estimates.get(player)
                row.update(split=match["split"], competition=match["competition"], has_history=int(history is not None))
                row["completion_over_context"] = history["completion_over_context"] if history else 0.0
                row["completed_x_displacement_over_context"] = history["completed_x_displacement_over_context"] if history else 0.0
                row["passing_n_log"] = float(np.log1p(history["passing_n"])) if history else 0.0
                rows.append(row)
    return pd.DataFrame(rows)


def model():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED))


def build(inventory: Path, output: Path, evidence: Path) -> dict:
    if output.exists() or evidence.exists():
        raise FileExistsError("Choose fresh model and evidence directories")
    catalog = json.loads((inventory / "scope_inventory.json").read_text(encoding="utf-8"))
    if catalog["source_commit"] != COMMIT:
        raise ValueError("Source revision mismatch")
    tree_bytes = get_bytes(TREE_URL)
    tree = json.loads(tree_bytes)
    if tree.get("truncated"):
        raise ValueError("Source tree truncated")
    blobs = {x["path"]: x["sha"] for x in tree["tree"] if x.get("type") == "blob"}
    expected = {x["path"]: x["sha256"] for x in catalog["source_files"]}
    matches, sources = [], []
    for (competition, season), (split, name) in SCOPES.items():
        path = f"data/matches/{competition}/{season}.json"
        raw = (inventory / path).read_bytes()
        if digest(raw) != expected[path] or git_blob(raw) != blobs.get(path):
            raise ValueError(f"Metadata mismatch: {path}")
        sources.append({"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]})
        for match in json.loads(raw):
            if name == "bundesliga_2024" and match["match_date"] < "2024-01-01":
                continue
            matches.append({"match_id": match["match_id"], "match_date": match["match_date"], "split": split, "competition": name})
    ids = [m["match_id"] for m in matches]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate matches")
    dates = {s: [m["match_date"] for m in matches if m["split"] == s] for s in ("train", "validation", "feasibility")}
    if not max(dates["train"]) < min(dates["validation"]) <= max(dates["validation"]) < min(dates["feasibility"]):
        raise ValueError("Splits are not strictly chronological")
    def fetch(match):
        path = f"data/events/{match['match_id']}.json"
        raw = get_bytes(f"{SOURCE}/{path}")
        if git_blob(raw) != blobs.get(path):
            raise ValueError(f"Blob mismatch: {path}")
        events = json.loads(raw)
        passes, _, _ = historical_actions(match, events)
        rows = rows_for_match(match["match_id"], match["match_date"], events)
        players = {e["id"]: e.get("player", {}).get("id") for e in events if e.get("type", {}).get("name") == "Pass"}
        for row in rows:
            row["player_id"] = players.get(row["event_id"])
        return match["match_id"], (passes, None, rows), {"path": path, "sha256": digest(raw), "git_blob_sha1": blobs[path]}
    actions = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        for mid, value, entry in executor.map(fetch, matches):
            actions[mid] = value
            sources.append(entry)
    frame = build_rows(matches, actions)
    if frame.duplicated(["match_id", "event_id"]).any():
        raise ValueError("Duplicate decision rows")
    train, validation, test = (frame[frame.split.eq(s)].copy() for s in ("train", "validation", "feasibility"))
    if any(part.goal_before_possession_end.nunique() != 2 for part in (train, validation, test)):
        raise ValueError("Each split needs both outcomes")
    available = train[train.has_history.eq(1)]
    if available.goal_before_possession_end.nunique() != 2:
        raise ValueError("History-available training rows need both outcomes")
    context, adjusted, matched_context = model(), model(), model()
    context.fit(train[FEATURES], train.goal_before_possession_end)
    adjusted.fit(available[FEATURES + SKILL], available.goal_before_possession_end)
    matched_context.fit(available[FEATURES], available.goal_before_possession_end)
    def predict(part):
        base = context.predict_proba(part[FEATURES])[:, 1]
        combined = base.copy()
        mask = part.has_history.to_numpy(dtype=bool)
        if mask.any():
            combined[mask] = adjusted.predict_proba(part.loc[mask, FEATURES + SKILL])[:, 1]
        return base, combined
    result = {}
    for name, part in (("validation", validation), ("feasibility", test)):
        base, adjusted_prob = predict(part)
        y = part.goal_before_possession_end.to_numpy()
        segments = {}
        for segment, mask in [("history_available", part.has_history.eq(1).to_numpy()), ("no_history", part.has_history.eq(0).to_numpy())] + [(c, part.competition.eq(c).to_numpy()) for c in sorted(part.competition.unique())]:
            if not mask.any():
                continue
            segments[segment] = {"rows": int(mask.sum()), "positive_rows": int(y[mask].sum()), "context": metrics(y[mask], base[mask]), "skill_with_fallback": metrics(y[mask], adjusted_prob[mask])}
        result[name] = {"matches": int(part.match_id.nunique()), "rows": len(part), "positive_rows": int(y.sum()), "positive_possessions": int(part.loc[part.goal_before_possession_end.eq(1), ["match_id", "period", "possession"]].drop_duplicates().shape[0]), "context": metrics(y, base), "skill_with_fallback": metrics(y, adjusted_prob), "constant": metrics(y, np.full(len(part), train.goal_before_possession_end.mean())), "skill_minus_context_match_bootstrap_95pct": paired_bootstrap(part, y, adjusted_prob, base), "context_calibration_quintiles": calibration_bins(y, base), "skill_calibration_quintiles": calibration_bins(y, adjusted_prob), "segments": segments}
        matched = part[part.has_history.eq(1)].copy()
        matched_y = matched.goal_before_possession_end.to_numpy()
        context_p = matched_context.predict_proba(matched[FEATURES])[:, 1]
        skill_p = adjusted.predict_proba(matched[FEATURES + SKILL])[:, 1]
        matched_segments = {}
        for competition in sorted(matched.competition.unique()):
            mask = matched.competition.eq(competition).to_numpy()
            matched_segments[competition] = {"matches": int(matched.loc[mask, "match_id"].nunique()), "rows": int(mask.sum()), "positive_rows": int(matched_y[mask].sum()), "context": metrics(matched_y[mask], context_p[mask]), "skill": metrics(matched_y[mask], skill_p[mask])}
        result[name]["matched_ablation"] = {"matches": int(matched.match_id.nunique()), "rows": len(matched), "positive_rows": int(matched_y.sum()), "positive_possessions": int(matched.loc[matched.goal_before_possession_end.eq(1), ["match_id", "period", "possession"]].drop_duplicates().shape[0]), "context": metrics(matched_y, context_p), "skill": metrics(matched_y, skill_p), "skill_minus_context_match_bootstrap_95pct": paired_bootstrap(matched, matched_y, skill_p, context_p), "context_calibration_quintiles": calibration_bins(matched_y, context_p), "skill_calibration_quintiles": calibration_bins(matched_y, skill_p), "competition_segments": matched_segments}
    output.mkdir(parents=True)
    joblib.dump({"context": context, "matched_context": matched_context, "history_available_model": adjusted, "context_features": FEATURES, "history_features": SKILL}, output / "exploratory_models.joblib")
    report = {"status": "exploratory_not_for_deployment", "source_commit": COMMIT, "tree_sha256": digest(tree_bytes), "builder_sha256": digest(Path(__file__).read_bytes()), "dependencies_sha256": {name: digest((ROOT / "scripts" / name).read_bytes()) for name in ("phase9_context_baseline.py", "phase9_feasibility.py", "phase9_player_history.py", "phase9_mixed_scope_audit.py")}, "source_files": sorted(sources, key=lambda x: x["path"]), "model_sha256": digest((output / "exploratory_models.joblib").read_bytes()), "training": {"matches": int(train.match_id.nunique()), "rows": len(train), "history_available_rows": len(available), "positive_rows": int(train.goal_before_possession_end.sum()), "history_available_positive_rows": int(available.goal_before_possession_end.sum())}, "results": result, "features": {"context": FEATURES, "history": SKILL}, "design": "Context model trained on all train rows; separate history model on available-history training rows; exact context fallback otherwise. Historical features use strictly earlier training match dates only. No post-hoc calibration.", "limitations": ["Exploratory: feasibility outcomes previously inspected, not an untouched final test.", "Both predictions are observational, not causal or candidate-specific.", "History model is trained on a selected subgroup; differences can reflect selection, not skill.", "Own-goal/ambiguous possession exclusion depends on future events; cohort is not deployable as-is.", "Rows in a scoring possession are correlated; match bootstrap is descriptive and may be unstable.", "360 candidate identities are unavailable; no receiver-specific estimates.", "Different competitions are pooled for exploratory fitting; segment transfer is unproven."]}
    evidence.mkdir(parents=True)
    (evidence / "skill_prototype_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return {k: v for k, v in report.items() if k != "source_files"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, default=ROOT / ".run/phase9-scope-inventory-v2")
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-skill-prototype")
    parser.add_argument("--evidence", type=Path, default=ROOT / "docs/phase9_skill_prototype_evidence")
    args = parser.parse_args()
    print(json.dumps(build(args.inventory, args.output, args.evidence), indent=2))
