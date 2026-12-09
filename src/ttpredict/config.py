"""Run configuration: which tournaments, which split, where files go."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"

# A generic, non-personal client id; Chess.com asks API clients to identify themselves.
USER_AGENT = "ttpredict/0.1 (Titled Tuesday outcome-prediction take-home; low request rate)"

# Five consecutive Titled Tuesdays (blitz, 11-round Swiss). IDs from the Published Data API.
# Split by time: train on the first three, choose regularisation on the fourth, test once on the fifth.
TOURNAMENTS = [
    ("titled-tuesday-blitz-february-10-2026-6221327", "train"),
    ("titled-tuesday-blitz-february-17-2026-6221393", "train"),
    ("titled-tuesday-blitz-february-24-2026-6256793", "train"),
    ("titled-tuesday-blitz-march-03-2026-6262447", "val"),
    ("titled-tuesday-blitz-march-10-2026-6277141", "test"),
]


def split_ids(name: str) -> list[str]:
    return [tid for tid, split in TOURNAMENTS if split == name]


# Rolling-origin evaluation: every 2026 Titled Tuesday, found by `ttpredict discover`.
ROLLING_TOURNAMENTS = ROOT / "data" / "tournaments_2026.csv"
ROLLING_GAMES = PROCESSED_DIR / "games_2026.csv.gz"
ROLLING_MIN_TRAIN = 3  # tournaments in the first fold's training set (plus one for validation)
