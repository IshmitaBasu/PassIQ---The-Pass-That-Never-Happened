import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from phase9_player_history import (
    historical_actions,
    snapshots,
    summarize_finishing,
    summarize_passing,
)


def make_pass(player, index, complete=True):
    data = {"length": 10.0, "end_location": [30.0, 40.0]}
    if not complete:
        data["outcome"] = {"name": "Incomplete"}
    return {"index": index, "period": 1, "type": {"name": "Pass"}, "player": {"id": player}, "location": [20.0, 40.0], "pass": data}


def test_snapshot_excludes_same_date_and_validation_history():
    matches = [{"match_id": 1, "match_date": "2022-11-20"}, {"match_id": 2, "match_date": "2022-11-21"}, {"match_id": 3, "match_date": "2022-12-01"}, {"match_id": 4, "match_date": "2022-12-05"}]
    events = {1: [make_pass(1, 1), make_pass(2, 2, False)], 2: [make_pass(1, 1), make_pass(2, 2)], 3: [make_pass(1, 1, False), make_pass(2, 2)], 4: [make_pass(1, 1), make_pass(2, 2)]}
    table = snapshots(matches, events).set_index(["match_id", "player_id"])
    assert table.loc[(1, 1), "passing_status"] == "unavailable"
    assert table.loc[(2, 1), "passing_n"] == 1
    assert table.loc[(2, 1), "passing_history_through"] == "2022-11-20"
    assert table.loc[(4, 1), "passing_n"] == 2
    assert table.loc[(4, 1), "passing_history_through"] == "2022-11-21"
    assert table.loc[(4, 1), "receiving_status"] == "unavailable"


def test_reference_excludes_player_and_unseen_player_has_no_estimate():
    matches = [{"match_id": 1, "match_date": "2022-11-20"}]
    actions, _, _ = historical_actions(matches[0], [make_pass(1, 1), make_pass(2, 2, False)])
    result = summarize_passing(pd.DataFrame(actions))
    assert result[1]["completion_over_context"] > 0
    assert result[2]["completion_over_context"] < 0
    assert 3 not in result
    assert summarize_passing(pd.DataFrame(actions[:1])) == {}


def test_same_day_is_excluded_and_finishing_uses_historical_xg():
    matches = [{"match_id": 1, "match_date": "2022-11-20"}, {"match_id": 2, "match_date": "2022-11-20"}, {"match_id": 3, "match_date": "2022-11-21"}]
    shot = {"index": 3, "period": 1, "type": {"name": "Shot"}, "player": {"id": 1}, "shot": {"statsbomb_xg": 0.2, "outcome": {"name": "Goal"}}}
    events = {1: [make_pass(1, 1), make_pass(2, 2), shot], 2: [make_pass(1, 1), make_pass(2, 2)], 3: [make_pass(1, 1), make_pass(2, 2)]}
    table = snapshots(matches, events).set_index(["match_id", "player_id"])
    assert table.loc[(2, 1), "passing_status"] == "unavailable"
    assert table.loc[(2, 1), "finishing_status"] == "unavailable"
    assert table.loc[(3, 1), "finishing_n"] == 1
    assert table.loc[(3, 1), "finishing_goals_minus_xg_per_shot"] == 0.8 / 51
    assert table.loc[(3, 2), "finishing_status"] == "unavailable"
    assert summarize_finishing(pd.DataFrame()) == {}
