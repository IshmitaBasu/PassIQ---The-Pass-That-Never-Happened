from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import imageio_ffmpeg
import joblib
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import animation
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from mplsoccer import Pitch
from sklearn.metrics import brier_score_loss, log_loss

from passiq.models.training import FEATURES
from passiq.paths import project_root
from passiq.visuals.animations import render_decision_clip
from passiq.visuals.decisions import scene_for_event

FLAGSHIP_EVENT = "cc31d4b4-80a2-4914-9dc4-bc618f6efc66"
FPS = 12
DURATION_SECONDS = 12
COLORS = {
    "background": "#0D2F2A",
    "pitch": "#173F35",
    "line": "#EAF2EF",
    "observed": "#FFFFFF",
    "modeled": "#F5B700",
    "teammate": "#43AA8B",
    "opponent": "#E76F51",
    "actor": "#5DADE2",
    "muted": "#A9BBB5",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _wilson_interval(numerator: int, denominator: int, z: float = 1.96) -> list[float]:
    probability = numerator / denominator
    denominator_adjustment = 1 + z**2 / denominator
    center = (probability + z**2 / (2 * denominator)) / denominator_adjustment
    margin = z * np.sqrt(probability * (1 - probability) / denominator + z**2 / (4 * denominator**2)) / denominator_adjustment
    return [float(center - margin), float(center + margin)]


def _save_figure(figure: plt.Figure, base: Path) -> list[Path]:
    outputs = []
    for extension in ("png", "svg"):
        path = base.with_suffix(f".{extension}")
        figure.savefig(path, dpi=100, facecolor=figure.get_facecolor())
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
        outputs.append(path)
    plt.close(figure)
    return outputs


def _flagship_figure(root: Path, output_dir: Path) -> list[Path]:
    scene = scene_for_event(FLAGSHIP_EVENT, root)
    candidates = sorted(scene.candidates, key=lambda row: row["rank_high_threat"])
    figure = plt.figure(figsize=(16, 9), facecolor=COLORS["background"])
    grid = figure.add_gridspec(1, 2, width_ratios=(3.35, 1.15), left=0.035, right=0.975, top=0.88, bottom=0.11, wspace=0.035)
    axis = figure.add_subplot(grid[0, 0])
    panel = figure.add_subplot(grid[0, 1])
    pitch = Pitch(half=True, pitch_type="statsbomb", pitch_color=COLORS["pitch"], line_color=COLORS["line"])
    pitch.draw(ax=axis)
    vertices = list(zip(scene.visible_area[::2], scene.visible_area[1::2], strict=True))
    pitch.polygon([vertices], ax=axis, color="#6FCF97", alpha=0.13)
    actors = pd.DataFrame(scene.actors)
    pitch.scatter(actors.loc[~actors.teammate, "x"], actors.loc[~actors.teammate, "y"], ax=axis, s=90, color=COLORS["opponent"], edgecolors="white", zorder=4)
    pitch.scatter(actors.loc[actors.teammate & ~actors.actor, "x"], actors.loc[actors.teammate & ~actors.actor, "y"], ax=axis, s=90, color=COLORS["teammate"], edgecolors="white", zorder=4)
    pitch.scatter(actors.loc[actors.actor, "x"], actors.loc[actors.actor, "y"], ax=axis, s=145, color=COLORS["actor"], edgecolors="white", zorder=5)
    pitch.arrows(*scene.origin, *scene.actual_end, ax=axis, color=COLORS["observed"], width=3, headwidth=6, headlength=6, zorder=6)
    for candidate in candidates:
        rank = int(candidate["rank_high_threat"])
        color = COLORS["modeled"] if candidate["model_estimated_frontier"] else COLORS["muted"]
        pitch.arrows(*scene.origin, candidate["destination_x"], candidate["destination_y"], ax=axis, color=color, alpha=0.9, width=1.5, headwidth=4, headlength=4, linestyle="--", zorder=5)
        axis.annotate(str(rank), (candidate["destination_x"], candidate["destination_y"]), xytext=(7, -7), textcoords="offset points", color=COLORS["background"], fontsize=10, weight="bold", ha="center", va="center", bbox={"boxstyle": "circle,pad=0.25", "facecolor": color, "edgecolor": "white"}, zorder=7)
    axis.text(61.5, 77.5, "Observed 360 freeze frame · attacking half", color=COLORS["muted"], fontsize=10, va="top")

    panel.set_facecolor(COLORS["background"])
    panel.axis("off")
    panel.text(0, 0.98, "MODEL-ESTIMATED OPTIONS", color=COLORS["muted"], fontsize=10, weight="bold", va="top")
    panel.text(0, 0.91, "High-threat ranking", color="white", fontsize=18, weight="bold", va="top")
    panel.text(0, 0.855, "utility = completion probability × positive ΔxT", color=COLORS["muted"], fontsize=9, va="top")
    y = 0.75
    for candidate in candidates:
        rank = int(candidate["rank_high_threat"])
        is_recorded = bool(candidate["selected_pass_association_confident"])
        label = "Recorded pass → Wilson" if is_recorded else "Anonymous visible teammate"
        color = COLORS["observed"] if is_recorded else (COLORS["modeled"] if candidate["model_estimated_frontier"] else COLORS["muted"])
        panel.text(0, y, f"#{rank}", color=color, fontsize=18, weight="bold", va="top")
        panel.text(0.13, y, label, color="white", fontsize=10, weight="bold" if is_recorded else "normal", va="top")
        panel.text(0.13, y - 0.055, f"p={candidate['p_success']:.1%}   ΔxT={candidate['xt_delta']:.3f}", color=COLORS["muted"], fontsize=10, va="top")
        panel.text(0.13, y - 0.1, f"expected positive threat={candidate['expected_positive_threat']:.3f}", color=COLORS["muted"], fontsize=9, va="top")
        y -= 0.205
    panel.text(0, 0.08, "Stable under the prespecified sensitivity test", color=COLORS["teammate"], fontsize=10, weight="bold", va="top")
    panel.text(0, 0.025, "Anonymous alternatives are locations, not identified players.", color=COLORS["muted"], fontsize=8.5, va="top")

    figure.suptitle("Grealish found Wilson — but the model ranked another visible lane first", x=0.035, y=0.965, ha="left", color="white", fontsize=24, weight="bold")
    figure.text(0.035, 0.915, "Wales 0–3 England · 93:19 · completed recorded pass · event cc31d4b4…", color=COLORS["muted"], fontsize=11)
    figure.text(0.5, 0.035, "Solid white: recorded pass · dashed: model estimates · StatsBomb Open Data · data-based tactical illustration, not match footage", ha="center", color=COLORS["muted"], fontsize=9)
    return _save_figure(figure, output_dir / "flagship_decision")


def _xt_figure(root: Path, output_dir: Path) -> list[Path]:
    archive = np.load(root / "models" / "xt_grid.npz")
    values = archive["grid"]
    figure, axis = plt.subplots(figsize=(16, 9), facecolor=COLORS["background"])
    pitch = Pitch(pitch_type="statsbomb", pitch_color=COLORS["pitch"], line_color=COLORS["line"])
    pitch.draw(ax=axis)
    statistic = pitch.bin_statistic([0.0], [0.0], statistic="count", bins=(values.shape[1], values.shape[0]))
    statistic["statistic"] = values
    heatmap = pitch.heatmap(statistic, ax=axis, cmap="magma", edgecolors=COLORS["line"], alpha=0.82)
    labels = pitch.label_heatmap(statistic, ax=axis, color="white", fontsize=8, str_format="{:.3f}")
    for label in labels:
        label.set_path_effects([])
    colorbar = figure.colorbar(heatmap, ax=axis, shrink=0.72, pad=0.02)
    colorbar.set_label("Expected threat (xT)", color="white")
    colorbar.ax.tick_params(colors="white")
    axis.set_title("Training-only expected-threat surface", color="white", fontsize=22, weight="bold", pad=18)
    figure.text(0.5, 0.045, "12×8 grid · attacking direction normalized left-to-right · fitted on training matches only · model version 67758888b57e", ha="center", color=COLORS["muted"], fontsize=10)
    return _save_figure(figure, output_dir / "xt_heatmap")


def _lineage_figure(output_dir: Path) -> list[Path]:
    figure, axis = plt.subplots(figsize=(16, 9), facecolor="#F5F7F6")
    axis.set_xlim(0, 16)
    axis.set_ylim(0, 9)
    axis.axis("off")
    columns = [
        (1.3, "SOURCE", ["StatsBomb Open Data", "Pinned commit + SHA-256"]),
        (4.4, "DATA", ["Raw JSON", "Silver Parquet", "dbt / DuckDB marts"]),
        (7.5, "MODELS", ["Calibrated xPass", "Training-only xT", "Sensitivity ranking"]),
        (10.6, "PRODUCT", ["Decision Room", "PNG / SVG", "MP4 / GIF"]),
        (13.7, "EVIDENCE", ["Artifact checksums", "Clean-copy gate", "Docker + CI"]),
    ]
    for index, (x, heading, items) in enumerate(columns):
        box = FancyBboxPatch((x - 1.1, 2.45), 2.2, 4.1, boxstyle="round,pad=0.12,rounding_size=0.12", facecolor=COLORS["pitch"], edgecolor="none")
        axis.add_patch(box)
        axis.text(x, 6.05, heading, ha="center", color=COLORS["modeled"], fontsize=11, weight="bold")
        for row, item in enumerate(items):
            axis.text(x, 5.25 - row * 1.05, item, ha="center", va="center", color="white", fontsize=10, wrap=True)
        if index < len(columns) - 1:
            axis.add_patch(FancyArrowPatch((x + 1.12, 4.5), (columns[index + 1][0] - 1.12, 4.5), arrowstyle="-|>", mutation_scale=18, linewidth=2, color=COLORS["teammate"]))
    axis.text(0.2, 8.25, "PassIQ architecture and evidence lineage", fontsize=24, weight="bold", color="#173F35")
    axis.text(0.2, 7.72, "Every public decision output traces back to pinned source, model, and verification artifacts.", fontsize=12, color="#49635C")
    axis.text(8, 1.35, "Anonymous 360 actors remain anonymous throughout the pipeline", ha="center", fontsize=11, weight="bold", color="#B44B35")
    axis.text(8, 0.88, "Observed actions are facts; completion, xT, and alternative rankings are model estimates.", ha="center", fontsize=10, color="#49635C")
    return _save_figure(figure, output_dir / "architecture_lineage")


def _save_animation(clip: animation.FuncAnimation, base: Path) -> list[Path]:
    mp4_path = base.with_suffix(".mp4")
    gif_path = base.with_suffix(".gif")
    mpl.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
    clip.save(mp4_path, writer=animation.FFMpegWriter(fps=FPS, codec="libx264", bitrate=2200, extra_args=["-pix_fmt", "yuv420p"]))
    clip.save(gif_path, writer=animation.PillowWriter(fps=FPS))
    plt.close(clip._fig)
    return [mp4_path, gif_path]


def _observed_sequence_video(root: Path, output_dir: Path) -> list[Path]:
    events = pd.read_parquet(root / "data" / "silver" / "events.parquet")
    passes = pd.read_parquet(root / "data" / "silver" / "passes.parquet")
    target = events.loc[events.event_id.eq(FLAGSHIP_EVENT)].iloc[0]
    event_keys = events.loc[(events.match_id.eq(target.match_id)) & (events.possession.eq(target.possession)), ["event_id", "event_index"]]
    sequence = passes.merge(event_keys, on=["event_id", "event_index"], how="inner").sort_values("event_index")
    sequence = sequence.loc[sequence.event_index.le(target.event_index)].tail(6).reset_index(drop=True)
    figure, axis = plt.subplots(figsize=(12.8, 7.2), facecolor=COLORS["background"])
    pitch = Pitch(pitch_type="statsbomb", pitch_color=COLORS["pitch"], line_color=COLORS["line"])
    pitch.draw(ax=axis)
    title = axis.text(60, -4.5, "", ha="center", color="white", fontsize=16, weight="bold")
    caption = axis.text(60, 85.5, "", ha="center", color=COLORS["muted"], fontsize=9)
    artists: list[object] = []

    def update(frame: int) -> list[object]:
        nonlocal artists
        for artist in artists:
            artist.remove()
        artists = []
        revealed = min(len(sequence), 1 + frame * len(sequence) // (FPS * DURATION_SECONDS))
        title.set_text("Recorded possession sequence ending with Grealish → Wilson")
        caption.set_text("Distinct observed pass events · arrows are not interpolated tracking · StatsBomb Open Data")
        for index, row in sequence.iloc[:revealed].iterrows():
            final = row.event_id == FLAGSHIP_EVENT
            color = COLORS["modeled"] if final else COLORS["observed"]
            artists.append(pitch.arrows(row.origin_x, row.origin_y, row.end_x, row.end_y, ax=axis, color=color, alpha=1 if final else 0.55, width=2.8 if final else 1.5, headwidth=5, headlength=5))
            artists.append(axis.annotate(str(index + 1), (row.end_x, row.end_y), color=COLORS["background"], fontsize=8, weight="bold", ha="center", va="center", bbox={"boxstyle": "circle,pad=0.22", "facecolor": color, "edgecolor": "white"}))
        return [title, caption, *artists]

    clip = animation.FuncAnimation(figure, update, frames=FPS * DURATION_SECONDS, interval=1000 / FPS, blit=False)
    base = output_dir / "observed_possession_sequence"
    outputs = _save_animation(clip, base)
    source_manifest = json.loads((root / "manifests" / "source_data.json").read_text())
    sidecar = base.with_suffix(".render_manifest.json")
    sidecar.write_text(json.dumps({
        "template": "observed_possession_sequence",
        "renderer_version": "phase8-v1",
        "source_commit": source_manifest["source"]["commit"],
        "match_id": int(target.match_id),
        "possession": int(target.possession),
        "flagship_event": FLAGSHIP_EVENT,
        "event_ids": sequence.event_id.tolist(),
        "fps": FPS,
        "duration_seconds": DURATION_SECONDS,
        "notice": "Distinct recorded events; arrows are not interpolated tracking or match footage.",
        "outputs": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": _sha256(path)} for path in outputs],
    }, indent=2) + "\n")
    return [*outputs, sidecar]


def _team_comparison_video(root: Path, output_dir: Path) -> list[Path]:
    passes = pd.read_parquet(root / "data" / "silver" / "passes.parquet")
    summary = passes.groupby("team", as_index=False).agg(attempts=("event_id", "size"), completed=("is_complete", "sum"))
    summary["completion_rate"] = summary.completed / summary.attempts
    summary = summary.nlargest(12, "attempts").sort_values("completion_rate").reset_index(drop=True)
    figure, axis = plt.subplots(figsize=(12.8, 7.2), facecolor=COLORS["background"])

    def update(frame: int) -> list[object]:
        axis.clear()
        axis.set_facecolor(COLORS["background"])
        revealed = min(len(summary), 1 + frame * len(summary) // (FPS * DURATION_SECONDS))
        visible = summary.iloc[:revealed]
        bars = axis.barh(visible.team, visible.completion_rate, color=COLORS["teammate"])
        axis.set_xlim(0.65, 1.0)
        axis.set_xlabel("Observed pass completion rate", color="white")
        axis.set_title("Recorded team comparison — 12 highest-volume teams", color="white", fontsize=16, weight="bold", pad=14)
        axis.tick_params(colors="white")
        for spine in axis.spines.values():
            spine.set_visible(False)
        axis.grid(axis="x", color="white", alpha=0.15)
        for bar, row in zip(bars, visible.itertuples(index=False), strict=True):
            axis.text(row.completion_rate + 0.003, bar.get_y() + bar.get_height() / 2, f"{row.completion_rate:.1%} · n={row.attempts:,}", va="center", color="white", fontsize=9)
        axis.text(0.5, -0.12, "Descriptive recorded-event aggregate; not a player-skill or causal ranking · StatsBomb Open Data", transform=axis.transAxes, ha="center", color=COLORS["muted"], fontsize=9)
        return [*bars]

    clip = animation.FuncAnimation(figure, update, frames=FPS * DURATION_SECONDS, interval=1000 / FPS, blit=False)
    base = output_dir / "observed_team_comparison"
    outputs = _save_animation(clip, base)
    source_manifest = json.loads((root / "manifests" / "source_data.json").read_text())
    sidecar = base.with_suffix(".render_manifest.json")
    sidecar.write_text(json.dumps({
        "template": "observed_team_comparison",
        "renderer_version": "phase8-v1",
        "source_commit": source_manifest["source"]["commit"],
        "selection": "12 teams with the most recorded pass attempts",
        "teams": summary.to_dict("records"),
        "fps": FPS,
        "duration_seconds": DURATION_SECONDS,
        "notice": "Descriptive recorded-event aggregate; not a player-skill or causal ranking.",
        "outputs": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": _sha256(path)} for path in outputs],
    }, indent=2) + "\n")
    return [*outputs, sidecar]


def _model_evidence(root: Path) -> dict:
    splits = json.loads((root / "manifests" / "splits.json").read_text())
    connection = duckdb.connect(str(root / "data" / "gold" / "passiq.duckdb"), read_only=True)
    passes = connection.execute("select * from fct_pass").df()
    candidates = connection.execute("select * from fct_candidate_pass").df()
    connection.close()
    selected = candidates.loc[candidates.selected_pass_association_confident].drop_duplicates(["match_id", "event_id"])
    observed = passes.merge(selected[["match_id", "event_id", "closest_visible_defender_distance", "defenders_in_2_5m_corridor", "visible_teammate_count", "actor_count"]], on=["match_id", "event_id"], how="left")
    observed = observed.loc[(~observed.set_piece) & observed.origin_x.notna() & observed.end_x.notna()].copy()
    observed["destination_x"], observed["destination_y"] = observed.end_x, observed.end_y
    observed["pass_distance"] = np.hypot(observed.destination_x - observed.origin_x, observed.destination_y - observed.origin_y)
    observed["pass_angle"] = np.arctan2(observed.destination_y - observed.origin_y, observed.destination_x - observed.origin_x)
    observed["progression_x"] = observed.destination_x - observed.origin_x
    train = observed.loc[observed.match_id.isin(splits["train"])]
    test = observed.loc[observed.match_id.isin(splits["test"])].copy()
    artifact = joblib.load(root / "models" / "xpass_logistic.joblib")
    probabilities = artifact["calibrator"].transform(artifact["model"].predict_proba(test[FEATURES])[:, 1])
    test["p_success"] = probabilities
    target = test.is_complete.astype(int)
    baseline_probability = float(train.is_complete.mean())

    def segments(column: str) -> dict:
        result = {}
        for value, frame in test.groupby(column, observed=True):
            truth = frame.is_complete.astype(int)
            prediction = frame.p_success
            result[str(value)] = {"rows": len(frame), "completion_rate": float(truth.mean()), "brier": float(brier_score_loss(truth, prediction)), "log_loss": float(log_loss(truth, prediction, labels=[0, 1]))}
        return result

    test["distance_band"] = pd.cut(test.pass_distance, bins=[-np.inf, 15, 30, np.inf], labels=["short_under_15", "medium_15_to_30", "long_30_plus"])
    return {
        "constant_rate_baseline": {"training_completion_rate": baseline_probability, "test_brier": float(brier_score_loss(target, np.full(len(test), baseline_probability))), "test_log_loss": float(log_loss(target, np.full(len(test), baseline_probability), labels=[0, 1]))},
        "by_game_state": segments("game_state"),
        "by_distance_band": segments("distance_band"),
    }


def _findings(root: Path) -> dict:
    rankings = pd.read_parquet(root / "data" / "gold" / "decision_rankings.parquet")
    passes = pd.read_parquet(root / "data" / "silver" / "passes.parquet")
    metrics = json.loads((root / "reports" / "evaluation" / "metrics.json").read_text())
    events = rankings.drop_duplicates("event_id")
    reliable = rankings.loc[rankings.selected_pass_association_confident].drop_duplicates("event_id")
    candidate_counts = rankings.groupby("event_id").size()
    total_events = len(events)
    stable = int(events.recommendation_stable.sum())
    top_recorded = int(reliable.rank_high_threat.eq(1).sum())
    return {
        "scope": {"matches": int(pd.read_parquet(root / "data" / "silver" / "matches.parquet").match_id.nunique()), "recorded_passes": len(passes), "ranked_events": total_events, "candidate_options": len(rankings)},
        "coverage": {"numerator_ranked_events": total_events, "denominator_recorded_passes": len(passes), "rate": total_events / len(passes), "wilson_95pct": _wilson_interval(total_events, len(passes))},
        "reliable_recorded_association": {"numerator": len(reliable), "denominator": total_events, "rate": len(reliable) / total_events, "wilson_95pct": _wilson_interval(len(reliable), total_events)},
        "sensitivity_stability": {"stable": stable, "inconclusive": total_events - stable, "denominator": total_events, "stable_rate": stable / total_events, "wilson_95pct": _wilson_interval(stable, total_events)},
        "recorded_pass_ranked_first": {"numerator": top_recorded, "denominator_reliably_matched": len(reliable), "rate": top_recorded / len(reliable), "wilson_95pct": _wilson_interval(top_recorded, len(reliable))},
        "candidate_options_per_event": {"median": float(candidate_counts.median()), "q1": float(candidate_counts.quantile(0.25)), "q3": float(candidate_counts.quantile(0.75))},
        "held_out_xpass": metrics,
        "model_evidence": _model_evidence(root),
    }


def build_phase8_package(root: Path | None = None) -> dict:
    root = root or project_root()
    output_dir = root / "reports" / "phase8"
    media_dir = output_dir / "media"
    output_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    findings = _findings(root)
    (output_dir / "findings.json").write_text(json.dumps(findings, indent=2) + "\n")
    generated: list[Path] = [output_dir / "findings.json"]
    generated += _flagship_figure(root, output_dir)
    generated += _xt_figure(root, output_dir)
    generated += _lineage_figure(output_dir)
    for source, target in (
        (root / "reports" / "phase2" / "observed_network.png", output_dir / "observed_network.png"),
        (root / "reports" / "evaluation" / "xpass_calibration.png", output_dir / "xpass_calibration.png"),
    ):
        shutil.copy2(source, target)
        generated.append(target)
    decision = render_decision_clip(FLAGSHIP_EVENT, media_dir, root)
    generated += [Path(decision["mp4"]), Path(decision["gif"]), Path(decision["manifest"])]
    generated += _observed_sequence_video(root, media_dir)
    generated += _team_comparison_video(root, media_dir)
    source_manifest = json.loads((root / "manifests" / "source_data.json").read_text())
    manifest = {
        "package": "phase8-reviewer-evidence",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "flagship_event": FLAGSHIP_EVENT,
        "source_commit": source_manifest["source"]["commit"],
        "model_version": findings["held_out_xpass"]["model_version"],
        "notice": "Data-based tactical illustrations, not match footage. Model estimates are not causal claims.",
        "input_artifacts": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": _sha256(path), "bytes": path.stat().st_size} for path in (
            root / "manifests" / "source_data.json",
            root / "manifests" / "splits.json",
            root / "manifests" / "model_release.json",
            root / "models" / "xpass_logistic.joblib",
            root / "models" / "xt_grid.npz",
            root / "data" / "gold" / "candidate_scores.parquet",
            root / "data" / "gold" / "decision_rankings.parquet",
            root / "data" / "gold" / "decision_sensitivity.parquet",
            root / "reports" / "evaluation" / "metrics.json",
        )],
        "artifacts": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": _sha256(path), "bytes": path.stat().st_size} for path in generated],
    }
    manifest_path = output_dir / "release_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return {"output_dir": str(output_dir), "artifacts": len(generated), "manifest": str(manifest_path), "findings": findings}


def verify_phase8_package(root: Path | None = None, require_inputs: bool = True) -> dict:
    root = root or project_root()
    manifest_path = root / "reports" / "phase8" / "release_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    groups = ["artifacts"]
    if require_inputs:
        groups.append("input_artifacts")
    verified = 0
    for group in groups:
        for artifact in manifest[group]:
            path = root / artifact["path"]
            if not path.is_file():
                raise FileNotFoundError(f"Phase 8 artifact is missing: {artifact['path']}")
            actual = _sha256(path)
            if actual != artifact["sha256"]:
                raise ValueError(f"Phase 8 checksum mismatch: {artifact['path']}")
            verified += 1
    return {"status": "phase8-verified", "verified_files": verified, "inputs_verified": require_inputs, "manifest_sha256": _sha256(manifest_path), "model_version": manifest["model_version"], "source_commit": manifest["source_commit"]}
