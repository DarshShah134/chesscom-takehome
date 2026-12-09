import pandas as pd
import pytest

from ttpredict.split import check_temporal, split_by_tournament


def _games():
    return pd.DataFrame(
        {
            "tournament": ["a", "a", "b", "c", "c"],
            "start_time": [100, 150, 300, 500, 520],
            "end_time": [140, 190, 340, 540, 560],
        }
    )


def test_split_is_disjoint_and_complete():
    parts = split_by_tournament(_games(), train=["a"], val=["b"], test=["c"])
    assert set(parts) == {"train", "val", "test"}
    assert sum(len(p) for p in parts.values()) == 5
    seen = [set(p["tournament"]) for p in parts.values()]
    assert seen[0].isdisjoint(seen[1]) and seen[0].isdisjoint(seen[2]) and seen[1].isdisjoint(seen[2])


def test_tournament_in_two_splits_raises():
    with pytest.raises(ValueError):
        split_by_tournament(_games(), train=["a", "b"], val=["b"], test=["c"])


def test_unknown_tournament_raises():
    with pytest.raises(ValueError):
        split_by_tournament(_games(), train=["a"], val=["b"], test=["zzz"])


def test_temporal_order_enforced():
    g = _games()
    check_temporal(g[g.tournament == "a"], g[g.tournament == "c"])  # fine
    with pytest.raises(AssertionError):
        check_temporal(g[g.tournament == "c"], g[g.tournament == "a"])
