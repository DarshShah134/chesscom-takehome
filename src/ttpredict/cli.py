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
    args = p.parse_args(argv)

    if args.cmd in ("build", "all"):
        cmd_build(args)
    if args.cmd in ("model", "all"):
        cmd_model(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
