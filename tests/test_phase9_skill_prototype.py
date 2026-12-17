import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import phase9_skill_prototype as prototype


def test_training_history_excludes_same_day_and_all_evaluation_matches(monkeypatch):
    seen = []

    def fake_summary(frame):
        seen.append(set(frame.match_id))
        return {1: {"completion_over_context": 0.1, "completed_x_displacement_over_context": 0.2, "passing_n": len(frame)}}

    monkeypatch.setattr(prototype, "summarize_passing", fake_summary)
    matches = [{"match_id": i, "match_date": date, "split": split, "competition": "sample"} for i, date, split in [(1, "2020-01-01", "train"), (2, "2020-01-01", "train"), (3, "2020-01-02", "validation"), (4, "2020-01-03", "feasibility")]]
    actions = {i: ([{"player_id": 1, "match_id": i}], None, [{"event_id": str(i), "player_id": 1}]) for i in range(1, 5)}
    rows = prototype.build_rows(matches, actions)
    assert rows.has_history.tolist() == [0, 0, 1, 1]
    assert seen == [{1, 2}]
