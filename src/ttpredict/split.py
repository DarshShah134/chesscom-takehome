"""Split by tournament, in time order. Never at random: games in one tournament share players and pairings."""

from __future__ import annotations

import pandas as pd


def split_by_tournament(games: pd.DataFrame, train, val, test) -> dict[str, pd.DataFrame]:
    sets = {"train": list(train), "val": list(val), "test": list(test)}
    ids = [t for v in sets.values() for t in v]
    if len(ids) != len(set(ids)):
        raise ValueError("a tournament is assigned to more than one split")
    unknown = set(ids) - set(games["tournament"])
    if unknown:
        raise ValueError(f"tournaments not in the data: {sorted(unknown)}")
    return {name: games[games["tournament"].isin(v)] for name, v in sets.items()}


def check_temporal(earlier: pd.DataFrame, later: pd.DataFrame) -> None:
    """Every game in `later` must start after every game in `earlier` has ended."""
    if not earlier["end_time"].max() < later["start_time"].min():
        raise AssertionError(
            f"time overlap: earlier split ends {earlier['end_time'].max()}, later split starts {later['start_time'].min()}"
        )
