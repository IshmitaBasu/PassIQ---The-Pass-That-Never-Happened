import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from phase9_expanded_audit import count_test_goals, git_blob


def test_counts_grouped_goals_and_excludes_own_goals_and_shootouts():
    base = {"period": 1, "possession": 1, "possession_team": {"id": 1}, "team": {"id": 1}}
    pass_event = {**base, "index": 1, "type": {"name": "Pass"}}
    goal = {**base, "index": 2, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}}
    own_goal = {**base, "possession": 2, "index": 3, "type": {"name": "Own Goal Against"}}
    shootout = {**goal, "period": 5, "possession": 3}
    result = count_test_goals([pass_event, goal, own_goal, shootout])
    assert result["goal_possessions"] == 1
    assert result["positive_pass_rows"] == 1
    assert result["excluded_ambiguous_or_own_goal_groups"] == 1
    assert git_blob(b"test\n") == "9daeafb9864cf43055ae93beb0afd6c7d144bfa4"
