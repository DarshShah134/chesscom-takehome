# Predicting Titled Tuesday results from pre-game information

Chess.com Engineering Internship (AI/ML) take-home, **Option A**. The question: for a game in a Titled Tuesday, what are the probabilities that White wins, draws or loses, using only what is known when the game starts?

<!-- RESULTS -->

## Run it

One command reproduces everything, from the API to the report:

```bash
uv run ttpredict all
```

`make` does the same. [uv](https://docs.astral.sh/uv/) installs the pinned dependencies from `uv.lock` on first use.

- **First run.** It downloads about 1,500 API responses (five tournaments, plus one monthly game archive per player per month). They are cached gzipped in `data/raw/`, so later runs make no network calls. Requests are serial by default, as Chess.com asks of API clients, and the first run takes about 20–30 minutes. `--workers 2` roughly halves that.
- **Quick path (seconds).** `uv run ttpredict model` rebuilds `reports/` from the committed snapshot `data/processed/games.csv`.
- **Tests.** Run `uv run pytest`. The unit tests always run. The data audits run once `data/processed/games.csv` exists.
- **Without uv:**

  ```bash
  python -m venv .venv && . .venv/bin/activate && pip install -e . pytest && ttpredict all
  ```

## How it works

```
Published Data API ──► data/raw/ (cached JSON)
  tournament/{id}/{round}/{group}      games, results, ratings (post-game!)
  player/{u}/games/{yyyy}/{mm}         each player's full game history
        │
        ▼  dataset.py + ratings.py
data/processed/games.csv   one row per game, with point-in-time pre-game ratings
        │
        ▼  features.py → split.py → models.py → evaluate.py → report.py
reports/results.md, metrics.json, calibration.png
```

1. **Collect** five consecutive Titled Tuesdays: 2026-02-10 through 2026-03-10, the assignment's two example dates and the three in between. That is about 9,800 games.
2. **Fix the ratings.** The `rating` that the API reports on a game is the player's rating *after* that game, so it contains the result. The pipeline rebuilds each player's rating *going into* the game from their previous rated blitz game, taken from their monthly archive.
3. **Features** known at the start of the game: rating difference, its absolute value, mean rating, round, and the difference in points scored in earlier rounds.
4. **Split by time and tournament:**
   - train: 02-10, 02-17, 02-24;
   - validation: 03-03;
   - test: 03-10.
5. **Models:**
   - class prior;
   - Elo expectation with a constant draw rate;
   - multinomial logistic regression;
   - a deliberately leaky copy of the regression, to measure what the rating trap is worth.
6. **Evaluate** on the test tournament once:
   - log loss (primary), Brier score, accuracy and per-class calibration;
   - a paired bootstrap against the Elo baseline.

## Repository

| Path | What |
|---|---|
| `src/ttpredict/` | the pipeline (`cli.py` is the entry point) |
| `tests/` | unit tests, including the leakage tests, and real-data audits |
| `docs/SPEC.md` | the spec, written before the code |
| `docs/DECISIONS.md` | main decisions, trade-offs, an honest view of model quality, and next steps |
| `docs/TIME.md` | time spent, by phase, from logged timestamps |
| `docs/transcripts/` | the AI agent transcript |
| `reports/` | generated results |
