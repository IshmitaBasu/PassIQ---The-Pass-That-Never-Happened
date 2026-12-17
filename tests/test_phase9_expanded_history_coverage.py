import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from phase9_expanded_history_coverage import coverage


def test_coverage_counts_snapshots_and_pass_weights_separately():
    history = {1: Counter(passes=50, shots=10), 2: Counter(passes=9, shots=0)}
    result = coverage(history, Counter({1: 3, 2: 2, 3: 4}))
    assert result["player_match_snapshots"] == 3
    assert result["eligible_evaluation_passes"] == 9
    assert result["passes_at_least_1_player_matches"] == 2
    assert result["passes_at_least_1_evaluation_passes"] == 5
    assert result["passes_at_least_50_evaluation_passes"] == 3
    assert result["shots_at_least_10_evaluation_passes"] == 3
