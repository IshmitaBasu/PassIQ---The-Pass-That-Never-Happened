"""Exploratory World Cup context baseline; not a deployable Phase 9 model."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from phase9_feasibility import possession_goal_indices, sha256
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ["origin_x", "origin_y", "minute", "second", "period"]
TRAIN_END = "2022-11-30"
VALIDATION_END = "2022-12-04"
SEED = 20261125


def split_for_date(date: str) -> str:
    if date <= TRAIN_END:
        return "train"
    if date <= VALIDATION_END:
        return "validation"
    return "test"


def rows_for_match(match_id: int, date: str, events: list[dict]) -> list[dict]:
    groups: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for event in events:
        period, possession = event.get("period"), event.get("possession")
        if isinstance(period, int) and 1 <= period <= 4 and possession is not None:
            groups[(period, possession)].append(event)
    rows = []
    for (period, possession), group in groups.items():
        valid, team, goals = possession_goal_indices(group)
        if not valid:
            continue
        for event in group:
            if event.get("type", {}).get("name") != "Pass" or event.get("team", {}).get("id") != team:
                continue
            location = event.get("location") or []
            rows.append({
                "match_id": match_id, "event_id": event["id"], "event_index": event["index"],
                "date": date, "split": split_for_date(date), "possession": possession,
                "period": period, "minute": event.get("minute"), "second": event.get("second"),
                "origin_x": location[0] if len(location) >= 2 else None,
                "origin_y": location[1] if len(location) >= 2 else None,
                "goal_before_possession_end": int(any(index > event["index"] for index in goals)),
            })
    return rows


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    return {"brier": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, p, labels=[0, 1]))}


def paired_bootstrap(frame: pd.DataFrame, y: np.ndarray, p: np.ndarray, base: np.ndarray) -> dict:
    rng = np.random.default_rng(SEED)
    matches = frame.match_id.unique()
    indices = {match: np.flatnonzero(frame.match_id.to_numpy() == match) for match in matches}
    differences = {"brier": [], "log_loss": []}
    for _ in range(1000):
        selected = np.concatenate([indices[match] for match in rng.choice(matches, len(matches), replace=True)])
        a, b = metrics(y[selected], p[selected]), metrics(y[selected], base[selected])
        for key, values in differences.items():
            values.append(a[key] - b[key])
    return {key: [float(x) for x in np.quantile(values, [0.025, 0.975])] for key, values in differences.items()}


def calibration_bins(y: np.ndarray, p: np.ndarray) -> list[dict]:
    frame = pd.DataFrame({"outcome": y, "probability": p})
    frame["bin"] = pd.qcut(frame.probability, 5, duplicates="drop")
    return [
        {"rows": len(group), "mean_prediction": float(group.probability.mean()), "observed_rate": float(group.outcome.mean())}
        for _, group in frame.groupby("bin", observed=True)
    ]


def build(output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a fresh directory: {output}")
    manifest_path = ROOT / "manifests/source_data.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    match_path = ROOT / "data/raw/matches/43/106.json"
    if sha256(match_path) != manifest["files"]["matches/43/106.json"]["sha256"]:
        raise ValueError("Match metadata checksum mismatch")
    matches = json.loads(match_path.read_text(encoding="utf-8"))
    if len(matches) != 64 or len({match["match_id"] for match in matches}) != 64:
        raise ValueError("Expected the complete 64-match World Cup release")
    rows = []
    for match in matches:
        match_id = int(match["match_id"])
        relative = f"events/{match_id}.json"
        path = ROOT / "data/raw" / relative
        if sha256(path) != manifest["files"][relative]["sha256"]:
            raise ValueError(f"Source checksum mismatch: {relative}")
        rows.extend(rows_for_match(match_id, match["match_date"], json.loads(path.read_text(encoding="utf-8"))))
    frame = pd.DataFrame(rows).sort_values(["match_id", "event_index"]).reset_index(drop=True)
    if frame.duplicated(["match_id", "event_id"]).any():
        raise ValueError("Duplicate pass event")
    subsets = {name: frame[frame.split.eq(name)].copy() for name in ("train", "validation", "test")}
    if any(part.goal_before_possession_end.nunique() != 2 for part in subsets.values()):
        raise ValueError("Each split needs positive and negative outcomes")
    train, validation, test = (subsets[name] for name in ("train", "validation", "test"))
    model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED))
    model.fit(train[FEATURES], train.goal_before_possession_end)
    val_score = model.decision_function(validation[FEATURES]).reshape(-1, 1)
    calibrator = LogisticRegression(C=1.0, max_iter=1000, random_state=SEED)
    calibrator.fit(val_score, validation.goal_before_possession_end)
    test_prob = calibrator.predict_proba(model.decision_function(test[FEATURES]).reshape(-1, 1))[:, 1]
    raw_prob = model.predict_proba(test[FEATURES])[:, 1]
    prevalence = float(train.goal_before_possession_end.mean())
    baseline = np.full(len(test), prevalence)
    y = test.goal_before_possession_end.to_numpy()
    split_summary = {}
    for name, part in subsets.items():
        positive = part[part.goal_before_possession_end.eq(1)]
        split_summary[name] = {
            "matches": int(part.match_id.nunique()), "rows": len(part), "positive_rows": len(positive),
            "possessions": int(part[["match_id", "period", "possession"]].drop_duplicates().shape[0]),
            "positive_possessions": int(positive[["match_id", "period", "possession"]].drop_duplicates().shape[0]),
            "min_date": str(part.date.min()), "max_date": str(part.date.max()),
        }
    report = {
        "status": "exploratory_not_for_deployment", "source_commit": manifest["source"]["commit"],
        "source_manifest_sha256": sha256(manifest_path), "split_rule": {"train_through": TRAIN_END, "validation_through": VALIDATION_END, "test_after": VALIDATION_END},
        "features": FEATURES, "target": "later same-possession team shot goal", "splits": split_summary,
        "train_positive_rate": prevalence, "test_positive_rate": float(y.mean()),
        "test_constant": metrics(y, baseline), "test_context_uncalibrated": metrics(y, raw_prob),
        "test_context_calibrated": metrics(y, test_prob), "test_calibration_quintiles": calibration_bins(y, test_prob),
        "paired_context_minus_constant_match_bootstrap_95pct": paired_bootstrap(test, y, test_prob, baseline),
        "bootstrap_resamples": 1000, "seed": SEED,
        "limitations": ["Tiny chronological test sample; bootstrap intervals may be unstable.", "Exploratory own-goal exclusions depend on later events and induce selection; not a deployable pre-event cohort.", "No candidate-specific, player-skill, or causal claims.", "Same-tournament chronological split does not establish transfer."],
    }
    output.mkdir(parents=True)
    frame.to_parquet(output / "decision_rows.parquet", index=False)
    joblib.dump({"model": model, "calibrator": calibrator, "features": FEATURES}, output / "context_model.joblib")
    predictions = test[["match_id", "event_id", "period", "possession", "goal_before_possession_end"]].copy()
    predictions["context_probability"] = test_prob
    predictions["constant_probability"] = baseline
    predictions.to_parquet(output / "test_predictions.parquet", index=False)
    report["output_sha256"] = {path.name: sha256(path) for path in sorted(output.iterdir()) if path.is_file()}
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / ".run/phase9-context-baseline")
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
