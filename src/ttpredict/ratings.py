"""Point-in-time ratings.

The Chess.com API reports each player's rating *after* a game. A player's rating going into game g
is therefore the rating reported for their previous rated, standard blitz game: the latest one that
ended at or before g started.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def pregame_ratings(history: pd.DataFrame, queries: pd.DataFrame) -> pd.Series:
    """Rating of `queries.player` going into the game `queries.url` that started at `queries.start_time`.

    history: one row per (player, game) with columns player, end_time, rating (post-game),
             time_class, rated, rules, url.
    Returns a float Series on queries.index; NaN where the player has no earlier qualifying game,
    or where the start time is unknown.
    """
    out = pd.Series(np.nan, index=queries.index, dtype=float)
    known = queries["start_time"].notna()
    if not known.any():
        return out
    queries = queries[known]
    ok = (history["time_class"] == "blitz") & history["rated"].astype(bool) & (history["rules"] == "chess")
    h = history.loc[ok, ["player", "end_time", "rating", "url"]].copy()
    h["end_time"] = h["end_time"].astype("int64")
    h = h.sort_values(["player", "end_time"], kind="stable").drop_duplicates(["player", "url"], keep="first")
    # Guard: if the as-of match is the target game itself (only possible if a start time were later
    # than the game's own end), use the game before it.
    h["prev_rating"] = h.groupby("player")["rating"].shift(1)
    h = h.rename(columns={"url": "matched_url"}).sort_values("end_time", kind="stable")

    q = pd.DataFrame(
        {
            "player": queries["player"].to_numpy(),
            "start_time": queries["start_time"].astype("int64").to_numpy(),
            "url": queries["url"].to_numpy(),
            "_pos": np.arange(len(queries)),
        }
    ).sort_values("start_time", kind="stable")

    m = pd.merge_asof(q, h, left_on="start_time", right_on="end_time", by="player", direction="backward")
    value = np.where(m["matched_url"].to_numpy() == m["url"].to_numpy(), m["prev_rating"], m["rating"])
    found = np.full(len(queries), np.nan)
    found[m["_pos"].to_numpy()] = value.astype(float)
    out.loc[queries.index] = found
    return out
