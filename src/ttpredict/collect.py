"""Collect Titled Tuesday games and the players' game histories from the Published Data API."""

from __future__ import annotations

import re
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pandas as pd

from .api import Client
from .labels import white_outcome

_TAG = re.compile(r'^\[(\w+) "([^"]*)"\]', re.M)


def pgn_start_time(pgn: str) -> int | None:
    """Game start as a Unix time, from the PGN's UTCDate and UTCTime tags."""
    tags = dict(_TAG.findall(pgn or ""))
    if "UTCDate" not in tags or "UTCTime" not in tags:
        return None
    dt = datetime.strptime(f'{tags["UTCDate"]} {tags["UTCTime"]}', "%Y.%m.%d %H:%M:%S")
    return timegm(dt.timetuple())


def tournament_games(client: Client, tid: str) -> pd.DataFrame:
    """One row per game in the tournament, with the post-game ratings the API reports."""
    t = client.get(f"tournament/{tid}")
    rows = []
    for round_no, _ in enumerate(t["rounds"], start=1):
        rnd = client.get(f"tournament/{tid}/{round_no}")
        for group_no, _ in enumerate(rnd["groups"], start=1):
            grp = client.get(f"tournament/{tid}/{round_no}/{group_no}")
            for g in grp["games"]:
                rows.append(
                    dict(
                        tournament=tid,
                        tournament_start=t["start_time"],
                        round=round_no,
                        url=g["url"],
                        start_time=pgn_start_time(g.get("pgn", "")),
                        end_time=g["end_time"],
                        rated=g.get("rated"),
                        time_class=g.get("time_class"),
                        rules=g.get("rules"),
                        white=g["white"]["username"].lower(),
                        black=g["black"]["username"].lower(),
                        white_post=g["white"]["rating"],
                        black_post=g["black"]["rating"],
                        white_result=g["white"]["result"],
                        black_result=g["black"]["result"],
                    )
                )
    df = pd.DataFrame(rows)
    df["outcome"] = [white_outcome(w, b) for w, b in zip(df.white_result, df.black_result)]
    return df


_TT_ID = re.compile(r"^titled-tuesday-blitz-[a-z]+-\d{2}-(\d{4})-\d+$")


def discover_tournaments(client: Client, seed_players: list[str], year: int) -> pd.DataFrame:
    """All finished Titled Tuesday blitz events of `year` that appear in any seed player's tournament list.

    The API has no tournament search, so regular participants' histories are the index. Each
    candidate is then fetched to confirm its start time, status and number of rounds.
    """
    ids = set()
    for p in seed_players:
        data = client.get(f"player/{p}/tournaments") or {}
        for t in data.get("finished", []):
            tid = t["@id"].rstrip("/").rsplit("/", 1)[-1]
            m = _TT_ID.match(tid)
            if m and int(m.group(1)) == year:
                ids.add(tid)
    rows = []
    for tid in sorted(ids):
        t = client.get(f"tournament/{tid}")
        if not t or t.get("status") != "finished":
            continue
        rows.append(
            dict(
                tournament=tid,
                start_time=t["start_time"],
                date=datetime.fromtimestamp(t["start_time"], tz=timezone.utc).strftime("%Y-%m-%d"),
                rounds=len(t.get("rounds", [])),
                players=t.get("settings", {}).get("registered_user_count"),
            )
        )
    return pd.DataFrame(rows).sort_values("start_time").reset_index(drop=True)


def month_of(ts: int) -> tuple[int, int]:
    d = datetime.fromtimestamp(ts, tz=timezone.utc)
    return d.year, d.month


def prev_month(y: int, m: int) -> tuple[int, int]:
    return (y - 1, 12) if m == 1 else (y, m - 1)


def archive_history(client: Client, player: str, year: int, month: int) -> pd.DataFrame:
    """The player's games in one monthly archive, as (end_time, post-game rating, ...) rows."""
    data = client.get(f"player/{player}/games/{year}/{month:02d}")
    rows = []
    for g in (data or {}).get("games", []):
        for side in ("white", "black"):
            if g[side]["username"].lower() == player:
                rows.append(
                    dict(
                        player=player,
                        end_time=g["end_time"],
                        rating=g[side]["rating"],
                        time_class=g.get("time_class"),
                        rated=bool(g.get("rated")),
                        rules=g.get("rules"),
                        url=g.get("url"),
                    )
                )
    return pd.DataFrame(rows, columns=["player", "end_time", "rating", "time_class", "rated", "rules", "url"])


def fetch_archives(client: Client, keys: list[tuple[str, int, int]], workers: int = 1) -> pd.DataFrame:
    """Fetch (player, year, month) archives; already-cached ones cost nothing."""
    keys = sorted(set(keys))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        parts = list(ex.map(lambda k: archive_history(client, *k), keys))
    parts = [p for p in parts if len(p)]
    if not parts:
        return pd.DataFrame(columns=["player", "end_time", "rating", "time_class", "rated", "rules", "url"])
    return pd.concat(parts, ignore_index=True)
