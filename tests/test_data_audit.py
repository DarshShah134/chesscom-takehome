"""Checks on the real, cached data. Skipped until `ttpredict build` has written data/processed/games.csv."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GAMES = Path(__file__).resolve().parents[1] / "data" / "processed" / "games.csv"

pytestmark = pytest.mark.skipif(not GAMES.exists(), reason="run `ttpredict build` first")


@pytest.fixture(scope="module")
def games():
    return pd.read_csv(GAMES)


def test_archive_rating_matches_tournament_feed(games):
    # The archive copy of each tournament game must report the same (post-game) rating as the tournament feed.
    for side in ("white", "black"):
        got = games[f"{side}_post_archive"].dropna()
        want = games.loc[got.index, f"{side}_post"]
        assert (got == want).mean() > 0.99, side


def test_pre_rating_is_previous_rounds_post_rating(games):
    # When a player plays rounds r and r+1, their pre-game rating in r+1 equals their post-game rating in r.
    long = pd.concat(
        [
            games[["tournament", "round", side, f"{side}_pre", f"{side}_post"]].set_axis(
                ["tournament", "round", "player", "pre", "post"], axis=1
            )
            for side in ("white", "black")
        ]
    ).sort_values(["tournament", "player", "round"])
    prev = long.groupby(["tournament", "player"]).shift(1)
    consecutive = (long["round"] - prev["round"] == 1) & long["pre"].notna()
    match = (long.loc[consecutive, "pre"] == prev.loc[consecutive, "post"]).mean()
    assert match > 0.98, match


def test_pre_rating_differs_from_post_rating(games):
    # If pre and post were the same column we would be leaking the result.
    ok = games["white_pre"].notna()
    assert (games.loc[ok, "white_pre"] != games.loc[ok, "white_post"]).mean() > 0.9


def test_no_game_in_two_tournaments(games):
    assert games["url"].is_unique
    assert set(np.unique(games["outcome"])) <= {"W", "D", "L"}


def test_overlapping_builds_agree_on_rating_and_source_time(games):
    rolling_path = GAMES.with_name("games_2026.csv.gz")
    if not rolling_path.exists():
        pytest.skip("requires the rolling snapshot")
    year = pd.read_csv(rolling_path).set_index("url")
    main = games.set_index("url")
    assert main.index.is_unique and year.index.is_unique
    for side in ("white", "black"):
        columns = [f"{side}_pre", f"{side}_pre_end_time"]
        pd.testing.assert_frame_equal(main[columns], year.loc[main.index, columns], check_dtype=False)
        rating, end = (year[column] for column in columns)
        assert rating.notna().equals(end.notna())
        age = (year.start_time - end).dropna()
        assert age.between(0, 60 * 24 * 60 * 60).all()
