import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from phase9_scope_catalog import inventory


def test_inventory_counts_files_and_missing_dates():
    competition = {"competition_id": 1, "season_id": 2, "competition_name": "Test", "season_name": "2023", "competition_gender": "male"}
    matches = [{"match_id": 7, "match_date": "2023-02-01"}, {"match_id": 8}]
    result = inventory(competition, matches, {"data/events/7.json", "data/events/8.json", "data/three-sixty/7.json"})
    assert result["file_coverage"] == {"events": 2, "lineups": 0, "three-sixty": 1}
    assert result["missing_match_dates"] == 1
    with pytest.raises(ValueError, match="Duplicate"):
        inventory(competition, [matches[0], matches[0]], set())
