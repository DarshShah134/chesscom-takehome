import numpy as np
import pandas as pd
import pytest

from ttpredict.features import FEATURES, build_features


def _tournament(seed=0, n_players=8, n_rounds=4):
    """A small synthetic Swiss-like tournament with outcomes and post-game ratings."""
    rng = np.random.default_rng(seed)
    players = [f"p{i}" for i in range(n_players)]
    rows = []
    for r in range(1, n_rounds + 1):
        order = rng.permutation(players)
        for i in range(0, n_players, 2):
            w, b = order[i], order[i + 1]
            wp, bp = rng.integers(2300, 2900, size=2)
            outcome = rng.choice(["W", "D", "L"])
            rows.append(
                dict(
                    tournament="t1",
                    round=r,
                    white=w,
                    black=b,
                    white_pre=float(wp),
                    black_pre=float(bp),
                    white_post=float(wp + (8 if outcome == "W" else -8)),
                    black_post=float(bp + (8 if outcome == "L" else -8)),
                    outcome=outcome,
                )
            )
    return pd.DataFrame(rows)


def test_feature_list_has_no_post_game_or_outcome_columns():
    for f in FEATURES:
        assert "post" not in f
        assert "outcome" not in f
        assert "result" not in f


def test_feature_values():
    g = _tournament()
    X = build_features(g)
    assert list(X.columns) == FEATURES
    assert list(X.index) == list(g.index)
    np.testing.assert_allclose(X["rating_diff"], g["white_pre"] - g["black_pre"])
    np.testing.assert_allclose(X["abs_rating_diff"], (g["white_pre"] - g["black_pre"]).abs())
    np.testing.assert_allclose(X["rating_mean"], (g["white_pre"] + g["black_pre"]) / 2)
    assert (X.loc[g["round"] == 1, "points_diff"] == 0).all()


def test_points_diff_counts_only_earlier_rounds():
    g = pd.DataFrame(
        [
            dict(tournament="t", round=1, white="a", black="b", white_pre=1, black_pre=1, white_post=1, black_post=1, outcome="W"),
            dict(tournament="t", round=1, white="c", black="d", white_pre=1, black_pre=1, white_post=1, black_post=1, outcome="D"),
            dict(tournament="t", round=2, white="c", black="a", white_pre=1, black_pre=1, white_post=1, black_post=1, outcome="L"),
            dict(tournament="t", round=3, white="a", black="d", white_pre=1, black_pre=1, white_post=1, black_post=1, outcome="W"),
        ]
    )
    X = build_features(g)
    assert X.loc[2, "points_diff"] == 0.5 - 1.0  # c has 0.5, a has 1 before round 2
    assert X.loc[3, "points_diff"] == 2.0 - 0.5  # a has 2, d has 0.5 before round 3


@pytest.mark.parametrize("r", [1, 2, 3, 4])
def test_features_invariant_to_current_and_future_results(r):
    """Leakage test: rewrite everything known only after round r starts; features up to round r must not move."""
    g = _tournament(seed=r)
    base = build_features(g)

    future = g["round"] >= r
    flipped = g.copy()
    flipped.loc[future, "outcome"] = flipped.loc[future, "outcome"].map({"W": "L", "D": "W", "L": "D"})
    flipped.loc[future, "white_post"] += 500
    flipped.loc[future, "black_post"] -= 500
    after = build_features(flipped)

    known = g["round"] <= r
    pd.testing.assert_frame_equal(base[known], after[known])
