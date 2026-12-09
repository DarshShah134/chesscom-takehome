import math

import pandas as pd

from ttpredict.ratings import pregame_ratings


def _history():
    # One player's games; ratings are post-game, as in the Chess.com API.
    rows = [
        # player, end_time, rating, time_class, rated, rules, url
        ("alice", 100, 2500, "blitz", True, "chess", "g1"),
        ("alice", 200, 2600, "bullet", True, "chess", "g2"),  # other time class: ignore
        ("alice", 300, 2510, "blitz", False, "chess", "g3"),  # unrated: ignore
        ("alice", 400, 2505, "blitz", True, "chess960", "g4"),  # other rules: ignore
        ("alice", 500, 2490, "blitz", True, "chess", "g5"),  # the target game itself
        ("alice", 700, 2480, "blitz", True, "chess", "g6"),  # later game: ignore
        ("bob", 50, 2400, "blitz", True, "chess", "b1"),
    ]
    return pd.DataFrame(rows, columns=["player", "end_time", "rating", "time_class", "rated", "rules", "url"])


def test_uses_last_earlier_rated_blitz_game():
    q = pd.DataFrame({"player": ["alice"], "start_time": [450], "url": ["g5"]})
    assert pregame_ratings(_history(), q).iloc[0] == 2500


def test_game_ending_exactly_at_start_counts():
    q = pd.DataFrame({"player": ["alice"], "start_time": [100], "url": ["gx"]})
    assert pregame_ratings(_history(), q).iloc[0] == 2500


def test_never_uses_the_target_game_or_later_games():
    # Even if the target's start time were (wrongly) after its own end, the game itself is excluded.
    q = pd.DataFrame({"player": ["alice"], "start_time": [600], "url": ["g5"]})
    assert pregame_ratings(_history(), q).iloc[0] == 2500


def test_missing_history_is_nan():
    q = pd.DataFrame({"player": ["alice", "carol"], "start_time": [90, 1000], "url": ["x", "y"]})
    out = pregame_ratings(_history(), q)
    assert math.isnan(out.iloc[0])
    assert math.isnan(out.iloc[1])


def test_players_do_not_mix_and_index_is_kept():
    q = pd.DataFrame({"player": ["bob", "alice"], "start_time": [800, 800], "url": ["x", "y"]}, index=[10, 11])
    out = pregame_ratings(_history(), q)
    assert list(out.index) == [10, 11]
    assert out.loc[10] == 2400
    assert out.loc[11] == 2480


def test_invariant_to_the_game_itself_and_later_games():
    """Leakage test for the lookup: rewriting the ratings of every game that ends after the
    target game starts (including the target game) must not change the pre-game rating."""
    h = _history()
    q = pd.DataFrame({"player": ["alice", "alice", "bob"], "start_time": [450, 650, 60], "url": ["g5", "g6", "b2"]})
    base = pregame_ratings(h, q)
    for i, start in enumerate(q["start_time"]):
        player = q["player"].iloc[i]
        later = (h["player"] == player) & (h["end_time"] > start)
        changed = h.copy()
        changed.loc[later, "rating"] = changed.loc[later, "rating"] + 1000
        assert pregame_ratings(changed, q).iloc[i] == base.iloc[i]


def test_missing_start_time_gives_no_rating():
    q = pd.DataFrame({"player": ["alice", "alice"], "start_time": [None, 450], "url": ["g5", "g5"]})
    out = pregame_ratings(_history(), q)
    assert math.isnan(out.iloc[0])
    assert out.iloc[1] == 2500
