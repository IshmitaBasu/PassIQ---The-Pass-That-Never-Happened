import importlib.util
from pathlib import Path


def load_audit():
    path = Path(__file__).parents[1] / "scripts" / "phase9_feasibility.py"
    spec = importlib.util.spec_from_file_location("phase9_audit", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_goal_labels_respect_team_and_exclude_ambiguous_possessions():
    audit = load_audit()
    event = {"index": 1, "possession_team": {"id": 1}, "team": {"id": 1}, "type": {"name": "Pass"}}
    goal = {"index": 2, "possession_team": {"id": 1}, "team": {"id": 1}, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}}
    assert audit.possession_goal_indices([event, goal]) == (True, 1, [2])
    other_goal = {**goal, "team": {"id": 2}}
    assert audit.possession_goal_indices([event, other_goal]) == (True, 1, [])
    own_goal = {**event, "type": {"name": "Own Goal Against"}}
    assert audit.possession_goal_indices([event, own_goal]) == (False, None, [])
    mismatch = {**event, "possession_team": {"id": 2}}
    assert audit.possession_goal_indices([event, mismatch]) == (False, None, [])
