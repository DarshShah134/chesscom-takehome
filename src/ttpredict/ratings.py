"""Point-in-time ratings from completed, rated, standard blitz games."""

from __future__ import annotations

import numpy as np
import pandas as pd

LOOKBACK_DAYS = 60
LOOKBACK_SECONDS = LOOKBACK_DAYS * 24 * 60 * 60


def pregame_matches(history: pd.DataFrame, queries: pd.DataFrame) -> pd.DataFrame:
    """Latest other game ending in [start - 60 days, start], per player.

    Return its post-game rating and end time on the query index. A missing start
    or no qualifying game leaves both fields missing. URL breaks same-second ties.
    """
    out = pd.DataFrame(np.nan, index=queries.index, columns=["rating", "end_time"])
    q = queries.loc[queries.start_time.notna(), ["player", "url", "start_time"]].copy()
    eligible = history.time_class.eq("blitz") & history.rated.eq(True) & history.rules.eq("chess")
    h = history.loc[eligible, ["player", "url", "end_time", "rating"]].copy()
    if q.empty or h.empty:
        return out
    q["start_time"] = q.start_time.astype("int64")
    h["end_time"] = h.end_time.astype("int64")
    h = h.sort_values(["end_time", "url"], kind="stable").drop_duplicates(["player", "url"])
    # A zero-duration game can match itself. Keep its predecessor and apply the
    # same cutoff to that predecessor after excluding the target.
    h[["previous_rating", "previous_end"]] = h.groupby("player")[["rating", "end_time"]].shift()
    q = q.sort_values("start_time", kind="stable")
    m = pd.merge_asof(q, h.rename(columns={"url": "source_url"}), by="player",
                      left_on="start_time", right_on="end_time", direction="backward",
                      tolerance=LOOKBACK_SECONDS)
    target = m.url == m.source_url
    end = m.end_time.where(~target, m.previous_end)
    rating = m.rating.where(~target, m.previous_rating)
    valid = end >= m.start_time - LOOKBACK_SECONDS
    out.loc[q.index, "rating"] = rating.where(valid).to_numpy()
    out.loc[q.index, "end_time"] = end.where(valid).to_numpy()
    return out


def pregame_ratings(history: pd.DataFrame, queries: pd.DataFrame) -> pd.Series:
    """Rating only, on the original query index."""
    return pregame_matches(history, queries)["rating"].rename(None)
