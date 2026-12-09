"""Build the modelling table: one row per tournament game with point-in-time ratings."""

from __future__ import annotations

import pandas as pd

from concurrent.futures import ThreadPoolExecutor

from .api import Client
from .collect import fetch_archives, month_of, prev_month, tournament_games
from .ratings import pregame_ratings


def _queries(games: pd.DataFrame) -> pd.DataFrame:
    """One rating lookup per (game, side)."""
    parts = []
    for side in ("white", "black"):
        parts.append(
            pd.DataFrame(
                {"game": games.index, "side": side, "player": games[side], "start_time": games["start_time"], "url": games["url"]}
            )
        )
    return pd.concat(parts, ignore_index=True)


def _feed_history(games: pd.DataFrame) -> pd.DataFrame:
    """The tournament feed's own games as history rows (post-game ratings)."""
    parts = []
    for side in ("white", "black"):
        parts.append(
            pd.DataFrame(
                {
                    "player": games[side],
                    "end_time": games["end_time"],
                    "rating": games[f"{side}_post"],
                    "time_class": games["time_class"],
                    "rated": games["rated"].astype(bool),
                    "rules": games["rules"],
                    "url": games["url"],
                }
            )
        )
    return pd.concat(parts, ignore_index=True)


def build_games(client: Client, tournament_ids: list[str], workers: int = 1, log=print) -> pd.DataFrame:
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        parts = list(ex.map(lambda tid: tournament_games(client, tid), tournament_ids))
    games = pd.concat(parts, ignore_index=True)
    log(f"tournament games: {len(games)} across {games.tournament.nunique()} tournaments")
    n0 = len(games)
    games = games[(games.rated == True) & (games.rules == "chess") & (games.time_class == "blitz")]  # noqa: E712
    games = games.drop_duplicates("url").reset_index(drop=True)
    if len(games) != n0:
        log(f"dropped {n0 - len(games)} unrated, non-standard or duplicate games")
    missing_start = int(games["start_time"].isna().sum())
    # All games of a Swiss round start together, so a missing start time is the round's earliest one.
    # If the whole round lacks start times, the game gets no pre-game rating and is excluded.
    round_start = games.groupby(["tournament", "round"])["start_time"].transform("min")
    games["start_time"] = games["start_time"].fillna(round_start).astype("Int64")

    q = _queries(games)
    keys = {(p, *month_of(int(t))) for p, t in zip(q.player, q.start_time) if pd.notna(t)}
    log(f"player-month archives needed: {len(keys)}")
    hist = fetch_archives(client, list(keys), workers=workers)
    history = pd.concat([hist, _feed_history(games)], ignore_index=True)
    pre = pregame_ratings(history, q)

    # Players with no earlier game in the month: look in the previous month's archive too.
    miss = q[pre.isna()]
    keys2 = {(p, *prev_month(*month_of(int(t)))) for p, t in zip(miss.player, miss.start_time) if pd.notna(t)} - keys
    if keys2:
        log(f"previous-month archives needed: {len(keys2)}")
        hist2 = fetch_archives(client, list(keys2), workers=workers)
        hist = pd.concat([hist, hist2], ignore_index=True)
        history = pd.concat([hist, _feed_history(games)], ignore_index=True)
        pre = pregame_ratings(history, q)

    # For the audit: the archive's own copy of each tournament game's (post-game) rating.
    arch = hist.drop_duplicates(["player", "url"]).set_index(["player", "url"])["rating"]
    post_arch = pd.Series(
        [arch.get((p, u)) for p, u in zip(q.player, q.url)], index=q.index, dtype=float
    )

    for side in ("white", "black"):
        sel = (q.side == side).to_numpy()
        games[f"{side}_pre"] = pre[sel].to_numpy()
        games[f"{side}_post_archive"] = post_arch[sel].to_numpy()

    games.attrs["missing_start_time"] = int(missing_start)
    log(
        f"pre-game rating missing for {games.white_pre.isna().sum()} white and "
        f"{games.black_pre.isna().sum()} black players (network calls: {client.network_calls})"
    )
    return games
