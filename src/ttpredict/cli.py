"""Command line: `ttpredict all` runs everything; `build` and `model` run the two halves."""

from __future__ import annotations

import argparse
import sys
import time

from . import config
from .api import Client


def cmd_build(args) -> None:
    from .dataset import build_games

    t0 = time.time()
    client = Client(offline=args.offline)
    ids = [tid for tid, _ in config.TOURNAMENTS]
    games = build_games(client, ids, workers=args.workers)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = config.PROCESSED_DIR / "games.csv"
    games.to_csv(out, index=False)
    print(f"wrote {out.relative_to(config.ROOT)} ({len(games)} games) in {time.time() - t0:.0f}s")


def cmd_discover(args) -> None:
    import pandas as pd

    from .collect import discover_tournaments

    client = Client(offline=args.offline)
    games = pd.read_csv(config.PROCESSED_DIR / "games.csv")
    seen = pd.concat([games[["tournament", "white"]].set_axis(["t", "p"], axis=1), games[["tournament", "black"]].set_axis(["t", "p"], axis=1)])
    counts = seen.drop_duplicates().groupby("p").size()
    seeds = ["hikaru"] + sorted(counts[counts == games.tournament.nunique()].index)
    df = discover_tournaments(client, seeds, 2026)
    df.to_csv(config.ROLLING_TOURNAMENTS, index=False)
    print(f"found {len(df)} tournaments from {len(seeds)} seed players -> {config.ROLLING_TOURNAMENTS.relative_to(config.ROOT)}")


def cmd_rolling(args) -> None:
    import pandas as pd

    from .dataset import build_games
    from .rolling import run as run_rolling

    if args.rebuild or not config.ROLLING_GAMES.exists():
        t0 = time.time()
        ids = pd.read_csv(config.ROLLING_TOURNAMENTS)["tournament"].tolist()
        games = build_games(Client(offline=args.offline), ids, workers=args.workers)
        games.to_csv(config.ROLLING_GAMES, index=False)
        print(f"wrote {config.ROLLING_GAMES.relative_to(config.ROOT)} ({len(games)} games) in {time.time() - t0:.0f}s")
    run_rolling()


def cmd_model(args) -> None:
    from .report import run

    run()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ttpredict", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("build", "all"):
        s = sub.add_parser(name, help="fetch (cached) and build data/processed/games.csv" + (", then model" if name == "all" else ""))
        s.add_argument("--workers", type=int, default=1, help="parallel API requests (default 1: serial, as Chess.com asks)")
        s.add_argument("--offline", action="store_true", help="use only the local cache in data/raw/")
    sub.add_parser("model", help="train, evaluate and write reports/ from data/processed/games.csv")
    s = sub.add_parser("discover", help="find every 2026 Titled Tuesday via regular players' tournament lists")
    s.add_argument("--offline", action="store_true")
    s = sub.add_parser("rolling", help="rolling-origin evaluation over every 2026 Titled Tuesday (large first download)")
    s.add_argument("--workers", type=int, default=1, help="parallel API requests (default 1)")
    s.add_argument("--offline", action="store_true", help="use only the local cache in data/raw/")
    s.add_argument("--rebuild", action="store_true", help="rebuild data/processed/games_2026.csv.gz even if it exists")
    args = p.parse_args(argv)

    if args.cmd in ("build", "all"):
        cmd_build(args)
    if args.cmd in ("model", "all"):
        cmd_model(args)
    if args.cmd == "discover":
        cmd_discover(args)
    if args.cmd == "rolling":
        cmd_rolling(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
