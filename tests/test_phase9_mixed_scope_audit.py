import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from phase9_mixed_scope_audit import visible_counts


def test_visible_positive_possessions_require_a_teammate_and_later_goal():
    base = {"period": 1, "possession": 1, "possession_team": {"id": 1}, "team": {"id": 1}}
    first = {**base, "id": "pass", "index": 1, "type": {"name": "Pass"}}
    shot = {**base, "index": 2, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}}
    actor = {"teammate": True, "actor": True, "location": [1, 1]}
    teammate = {"teammate": True, "actor": False, "location": [2, 2]}
    result = visible_counts([first, shot], [{"event_uuid": "pass", "freeze_frame": [actor, teammate]}])
    assert result["goal_possessions_with_visible_teammate"] == 1
    assert result["positive_passes_with_visible_teammate"] == 1
    result = visible_counts([first, shot], [{"event_uuid": "pass", "freeze_frame": [actor]}])
    assert result.get("goal_possessions_with_visible_teammate", 0) == 0
