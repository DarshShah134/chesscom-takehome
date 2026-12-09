"""Pre-game features. Each one is known before the game starts; tests/test_features.py checks that."""

from __future__ import annotations

import pandas as pd

from .labels import white_score

FEATURES = ["rating_diff", "abs_rating_diff", "rating_mean", "round", "points_diff"]


def points_before(games: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Each player's points from earlier rounds of the same tournament (games in the table only)."""
    w = games["outcome"].map(white_score)
    long = pd.concat(
        [
            pd.DataFrame({"tournament": games["tournament"], "round": games["round"], "player": games["white"], "score": w}),
            pd.DataFrame({"tournament": games["tournament"], "round": games["round"], "player": games["black"], "score": 1 - w}),
        ]
    )
    per_round = long.groupby(["tournament", "player", "round"], sort=True)["score"].sum()
    # Cumulative sum up to and including the round, minus the round itself = strictly earlier rounds.
    before = per_round.groupby(level=["tournament", "player"]).cumsum() - per_round

    def lookup(side: str) -> pd.Series:
        idx = pd.MultiIndex.from_arrays([games["tournament"], games[side], games["round"]])
        return pd.Series(before.reindex(idx).to_numpy(), index=games.index)

    return lookup("white"), lookup("black")


def build_features(games: pd.DataFrame) -> pd.DataFrame:
    """Feature matrix on games.index. Compute it on every game of a tournament before filtering rows,
    so that points from earlier rounds are complete."""
    X = pd.DataFrame(index=games.index)
    X["rating_diff"] = games["white_pre"] - games["black_pre"]
    X["abs_rating_diff"] = X["rating_diff"].abs()
    X["rating_mean"] = (games["white_pre"] + games["black_pre"]) / 2
    X["round"] = games["round"].astype(float)
    white_pts, black_pts = points_before(games)
    X["points_diff"] = white_pts - black_pts
    return X[FEATURES]
