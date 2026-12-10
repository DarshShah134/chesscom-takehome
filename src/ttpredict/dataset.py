"""Build the modelling table: one row per tournament game with point-in-time ratings."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .api import Client
from .collect import fetch_archives, tournament_games
from .ratings import LOOKBACK_SECONDS, pregame_matches


def _queries(games: pd.DataFrame) -> pd.DataFrame:
    """One rating lookup per (game, side)."""
    parts = []
    for side in ("white", "black"):
        parts.append(
            pd.DataFrame(
                {
                    "game": games.index, "side": side, "player": games[side], "url": games["url"],
                    "tournament": games["tournament"], "start_time": games["start_time"], "end_time": games["end_time"],
                }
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


def _lookup_ratings(client, games, q, workers, log):
    # The event being predicted is always available. A different event's feed
    # must never affect this lookup, even for a player with a private archive.
    matches = pd.concat([
        pregame_matches(_feed_history(games.loc[queries["game"].unique()]), queries)
        for _, queries in q.groupby("tournament")
    ]).reindex(q.index)
    post_archive = pd.Series(float("nan"), index=q.index)

    cutoff = q.start_time - LOOKBACK_SECONDS
    first = int(pd.concat([cutoff.dropna(), q.end_time]).min())
    last = int(pd.concat([q.start_time.dropna(), q.end_time]).max())
    months = pd.period_range(pd.Timestamp(first, unit="s"), pd.Timestamp(last, unit="s"), freq="M")
    for month in reversed(months):
        begin = int(month.start_time.tz_localize("UTC").timestamp())
        after = int((month + 1).start_time.tz_localize("UTC").timestamp())
        # Search newest month first. Skip older archives only when an observed
        # game already dominates every possible match from that month.
        overlaps = (q.start_time >= begin) & (cutoff < after)
        needed = overlaps & (matches.end_time.isna() | (matches.end_time < after))
        audit = (q.end_time >= begin) & (q.end_time < after)
        players = q.loc[needed | audit, "player"].unique()
        if not len(players):
            continue
        keys = [(p, month.year, month.month) for p in players]
        log(f"{month}: checking {len(keys)} player archives")
        hist = fetch_archives(client, keys, workers=workers)
        candidate = pregame_matches(hist, q.loc[needed])
        current = matches.loc[candidate.index, "end_time"]
        use = candidate.end_time.notna() & (current.isna() | (candidate.end_time >= current))
        matches.loc[use.index[use]] = candidate.loc[use]

        # Independently verify post-game ratings against the archive copy.
        archive = hist.drop_duplicates(["player", "url"]).set_index(["player", "url"])["rating"]
        ids = pd.MultiIndex.from_frame(q.loc[audit, ["player", "url"]])
        post_archive.loc[audit] = archive.reindex(ids).to_numpy(dtype=float)
    return matches, post_archive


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
    matches, post_arch = _lookup_ratings(client, games, q, workers, log)
    for side in ("white", "black"):
        sel = q.side == side
        games[f"{side}_pre"] = matches.loc[sel, "rating"].to_numpy()
        games[f"{side}_pre_end_time"] = pd.array(matches.loc[sel, "end_time"], dtype="Int64")
        games[f"{side}_post_archive"] = post_arch.loc[sel].to_numpy()

    games.attrs["missing_start_time"] = int(missing_start)
    log(
        f"pre-game rating missing for {games.white_pre.isna().sum()} white and "
        f"{games.black_pre.isna().sum()} black players (network calls: {client.network_calls})"
    )
    return games
