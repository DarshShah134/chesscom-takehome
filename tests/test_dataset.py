from datetime import datetime, timezone

import pandas as pd

from ttpredict.dataset import build_games


def _game(date, url, rating):
    start = datetime.fromisoformat(date).replace(tzinfo=timezone.utc)
    return {
        "pgn": start.strftime('[UTCDate "%Y.%m.%d"]\n[UTCTime "%H:%M:%S"]'),
        "end_time": int(start.timestamp()) + 300, "url": url,
        "rules": "chess", "rated": True, "time_class": "blitz",
        "white": {"username": "alice", "rating": rating, "result": "win"},
        "black": {"username": "bob", "rating": 4900 - rating, "result": "resigned"},
    }


class _Client:
    network_calls = 0

    def __init__(self, tournaments, archives):
        self.responses = {}
        for name, games in tournaments.items():
            self.responses[f"tournament/{name}"] = {"start_time": games[0]["end_time"] - 300, "rounds": [1]}
            self.responses[f"tournament/{name}/1"] = {"groups": [1]}
            self.responses[f"tournament/{name}/1/1"] = {"games": games}
        for month, games in archives.items():
            for player in ("alice", "bob"):
                self.responses[f"player/{player}/games/{month}"] = {"games": games}

    def get(self, path):
        return self.responses.get(path)


def test_adding_an_older_tournament_preserves_the_latest_archived_rating():
    warmup = _game("2026-01-10", "warmup", 2450)
    january = _game("2026-01-15", "january", 2460)
    february = _game("2026-02-22", "ordinary-blitz", 2500)
    march = _game("2026-03-10", "march", 2510)
    client = _Client({"jan": [january], "mar": [march]},
                     {"2026/01": [warmup, january], "2026/02": [february], "2026/03": [march]})

    for tournaments in (["mar"], ["jan", "mar"]):
        games = build_games(client, tournaments).set_index("url")
        assert games.loc["march", "white_pre"] == 2500
        assert games.loc["march", "black_pre"] == 2400


def test_private_archive_uses_only_completed_games_in_the_same_tournament():
    january = _game("2026-01-15", "january", 2460)
    first = _game("2026-03-10T12:00", "first-round", 2500)
    second = _game("2026-03-10T12:10", "second-round", 2510)
    client = _Client({"jan": [january], "mar": [first, second]}, {})

    for tournaments in (["mar"], ["jan", "mar"]):
        games = build_games(client, tournaments).set_index("url")
        assert pd.isna(games.loc["first-round", "white_pre"])
        assert games.loc["second-round", "white_pre"] == 2500
        assert games.loc["second-round", "white_pre_end_time"] == first["end_time"]


def test_archive_search_reaches_the_inclusive_cutoff_across_new_year():
    previous = _game("2025-11-30T12:00", "previous", 2500)
    boundary = _game("2026-01-29T12:05", "boundary", 2510)
    client = _Client({"target": [boundary]}, {"2025/11": [previous]})
    row = build_games(client, ["target"]).iloc[0]
    assert row.white_pre == 2500
    assert row.white_pre_end_time == previous["end_time"]
