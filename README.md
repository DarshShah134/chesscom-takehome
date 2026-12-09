# Predicting Titled Tuesday results from pre-game information

Chess.com Engineering Internship (AI/ML) take-home, **Option A**. The question: for a game in a Titled Tuesday, what are the probabilities that White wins, draws or loses, using only what is known when the game starts?

**Summary.**

1. **The ratings the API reports on each game are post-game.** Each one already contains that game's result. This pipeline rebuilds every player's pre-game rating from their previous game, and tests that no feature can see the result.
2. **On a held-out later tournament (2026-03-10, 2,013 games),** a multinomial logistic regression reaches a **log loss of 0.762**:
   - the class prior scores 0.907;
   - the standard Elo curve (scale 400) scores 0.771;
   - the same Elo curve with its scale fitted (569 in place of 400) scores 0.760, which is as good as the regression.
3. **The whole gain is one number: the rating scale.** Standard Elo is overconfident for titled blitz.
   - Refitting its scale is worth 0.011 in log loss, with a 95% bootstrap interval of 0.003 to 0.020.
   - Beyond that, neither the regression nor its extra features add anything measurable (−0.002, interval −0.005 to +0.002).
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.732. The leak is worth 0.030, nearly three times what refitting the scale is worth.

| Test, 2026-03-10 | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior / majority class | 0.907 | 0.566 | 0.474 |
| Elo, standard scale 400 | 0.771 | 0.448 | 0.695 |
| Elo, fitted scale (569) | 0.760 | 0.442 | 0.695 |
| **Logistic regression (pre-game features)** | **0.762** | **0.444** | **0.696** |
| *Leaky: same model on post-game ratings* | *0.732* | *0.422* | *0.697* |

The details:

- [`docs/DECISIONS.md`](docs/DECISIONS.md): decisions, trade-offs, an honest view of model quality, and what's next;
- [`reports/results.md`](reports/results.md): the full generated results, including calibration, a breakdown by round and the bootstrap.

## Run it

One command reproduces everything, from the API to the report:

```bash
uv run ttpredict all
```

`make` does the same. [uv](https://docs.astral.sh/uv/) installs the pinned dependencies from `uv.lock` on first use.

- **First run.** It downloads about 1,500 API responses (five tournaments, plus one monthly game archive per player per month). They are cached gzipped in `data/raw/` (about 300 MB), so later runs make no network calls. Requests are serial by default, as Chess.com asks of API clients, and the first run takes roughly 20 minutes. With `uv run ttpredict all --workers 2` it took 11 minutes (1,669 requests).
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
   - Elo expectation with a draw share, at the standard scale of 400 and with the scale fitted;
   - multinomial logistic regression;
   - a deliberately leaky copy of the regression, to measure what the rating trap is worth.
6. **Evaluate** on the test tournament:
   - log loss (primary), Brier score, accuracy and per-class calibration;
   - a paired bootstrap against the Elo baselines.

   The regression was fixed before the test tournament was scored. The Elo baselines were revised afterwards, which made them stronger; `docs/DECISIONS.md`, section 5, says why.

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
