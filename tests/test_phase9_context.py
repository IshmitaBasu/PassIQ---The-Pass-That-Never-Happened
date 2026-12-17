import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from phase9_context_baseline import FEATURES, rows_for_match, split_for_date


def test_context_rows_exclude_future_information_and_respect_goal_order():
    base = {"period": 1, "possession": 1, "possession_team": {"id": 1}, "team": {"id": 1}}
    before = {**base, "id": "before", "index": 1, "type": {"name": "Pass"}, "location": [20, 30], "minute": 4, "second": 1, "pass": {"recipient": {"id": 123}, "end_location": [99, 99]}}
    goal = {**base, "id": "goal", "index": 2, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}}
    after = {**before, "id": "after", "index": 3}
    rows = rows_for_match(1, "2022-11-30", [before, goal, after])
    assert [row["goal_before_possession_end"] for row in rows] == [1, 0]
    assert set(FEATURES).isdisjoint({"event_id", "goal_before_possession_end", "recipient_id", "end_x"})
    assert split_for_date("2022-11-30") == "train"
    assert split_for_date("2022-12-01") == "validation"
    assert split_for_date("2022-12-05") == "test"


def test_context_rows_exclude_own_goals_and_wrong_possession_team():
    base = {"period": 1, "possession": 1, "possession_team": {"id": 1}, "team": {"id": 2}}
    wrong_team = {**base, "id": "p", "index": 1, "type": {"name": "Pass"}}
    assert rows_for_match(1, "2022-11-20", [wrong_team]) == []
    own_goal = {**base, "id": "g", "index": 2, "type": {"name": "Own Goal Against"}}
    valid_pass = {**wrong_team, "team": {"id": 1}}
    assert rows_for_match(1, "2022-11-20", [valid_pass, own_goal]) == []
