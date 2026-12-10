# Predicting Titled Tuesday results from pre-game information

Chess.com Engineering Internship (AI/ML) take-home, **Option A**. The question: for a game in a Titled Tuesday, what are the probabilities that White wins, draws or loses, using only what is known when the game starts?

**Summary.**

1. **The ratings the API reports on each game are post-game.** Each one already contains that game's result. This pipeline rebuilds every player's pre-game rating from their previous game, and tests that no feature can see the result.
2. **On a held-out later tournament (2026-03-10, 2,013 games),** a multinomial logistic regression reaches a **log loss of 0.762**:
   - the class prior scores 0.907;
   - the standard Elo curve (scale 400) scores 0.771;
   - the same Elo curve with its scale fitted (569 in place of 400) scores 0.760, which is as good as the regression.
3. **Most of the gain is one number: the rating scale.** Standard Elo is overconfident for titled blitz.
   - Refitting its scale is worth 0.011 in log loss on the test week, with a 95% bootstrap interval of 0.003 to 0.020.
   - On that one week, neither the regression nor its extra features add anything measurable beyond the refitted scale (−0.002, interval −0.005 to +0.002). Point 5 revises this.
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.732. The leak is worth 0.030, nearly three times what refitting the scale is worth.
5. **A full year of walk-forward tests confirms the scale and revises the rest.** This covers every 2026 Titled Tuesday: 45 test weeks and 88,233 games. Each week is predicted only from earlier weeks.
   - Refitting the scale gains **0.022**. The interval from resampling whole weeks is 0.021 to 0.024, and the gain is positive in all 45 weeks. The fitted scale settles near 590.
   - The regression adds a further **0.003** (interval 0.0025 to 0.0037), positive in 42 of 45 weeks. It learns two things Elo cannot express:
     - White's first-move edge: White wins 48.4% of games and Black 43.0%;
     - draws rising with the strength of the game, from 6.7% to 11.2% across rating quintiles.
   - 03-10 was one of the three weeks in which the regression did not help.
   - Results on the 40 weeks outside the main analysis's window, which played no part in any design choice, are the same.
   - The leak is worth 0.027, and it shows up in every week. The full report is in [`reports/rolling.md`](reports/rolling.md).

| Test, 2026-03-10 | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior / majority class | 0.907 | 0.566 | 0.474 |
| Elo, standard scale 400 | 0.771 | 0.448 | 0.695 |
| Elo, fitted scale (569) | 0.760 | 0.442 | 0.695 |
| **Logistic regression (pre-game features)** | **0.762** | **0.444** | **0.696** |
| *Leaky: same model on post-game ratings* | *0.732* | *0.422* | *0.697* |

| Walk-forward, 45 weeks of 2026 (88,233 games) | Pooled log loss |
|---|---|
| Class prior | 0.924 |
| Elo, standard scale 400 | 0.819 |
| Elo, fitted scale | 0.796 |
| **Logistic regression (pre-game features)** | **0.793** |
| *Leaky: same model on post-game ratings* | *0.766* |

The details:

- [`docs/DECISIONS.md`](docs/DECISIONS.md): decisions, trade-offs, an honest view of model quality, and what's next;
- [`reports/results.md`](reports/results.md): the full generated results, including calibration, a breakdown by round and the bootstrap.

## How I worked with AI

AI agents (Claude Code) wrote the code and these documents. The assignment allows that, and every transcript is in [`docs/transcripts/`](docs/transcripts/README.md). My part was:

- setting up how the agents work;
- making the calls;
- not accepting the first answer, twice.

**The setup.** I run agents through my own setup. Every agent follows its rules:

- spec and failing tests before code, with leakage tests as acceptance checks;
- each change reviewed read-only by a separate agent;
- the strongest model kept for design decisions;
- nothing external, such as pushing or publishing, without my approval;
- time logged from timestamps, never estimated afterwards ([`docs/TIME.md`](docs/TIME.md)).

**Where the agents were wrong, and what caught it:**

1. **The first version overstated the model.** It reported that the regression beat Elo by 0.022 in log loss.
   - I asked for the modelling decisions to be reviewed by a stronger model (Claude Fable).
   - It found the Elo baseline handicapped: a fixed draw share floored the underdog's chances, which inflated the gain.
   - Against a fair Elo with its scale refitted, the regression's edge on the test week disappeared (commit d3ae907).
2. **The revised headline then said the regression adds nothing.** The agents had listed a multi-week evaluation as future work.
   - I had it run over every 2026 Titled Tuesday before submitting.
   - Over 45 weeks the regression does add a small, consistent gain: 0.003, positive in 42 of 45 weeks. The single test week was one of the three where it didn't.

Both times, the first answer looked finished. Neither would have survived a second look.

## Run it

One command reproduces everything, from the API to the report:

```bash
uv run ttpredict all
```

`make` does the same. [uv](https://docs.astral.sh/uv/) installs the pinned dependencies from `uv.lock` on first use.

- **First run.** It downloads about 1,500 API responses (five tournaments, plus one monthly game archive per player per month). They are cached gzipped in `data/raw/` (about 300 MB), so later runs make no network calls. Requests are serial by default, as Chess.com asks of API clients, and the first run takes roughly 20 minutes. With `uv run ttpredict all --workers 2` it took 11 minutes (1,669 requests).
- **Quick path (seconds).** `uv run ttpredict model` rebuilds `reports/` from the committed snapshot `data/processed/games.csv`.
- **Rolling evaluation over all of 2026 (optional).** `uv run ttpredict rolling` runs a walk-forward test over all 49 Titled Tuesdays of 2026 and writes `reports/rolling.md`.
  - With the committed snapshot `data/processed/games_2026.csv.gz`, it runs offline in a few minutes.
  - Delete the snapshot, or pass `--rebuild`, to fetch everything from the API again. That is a much larger download, so use `--workers 3`.
  - `uv run ttpredict discover` rebuilds the tournament list, `data/tournaments_2026.csv`.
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
| `docs/TIME.md` | time spent: mine, and the agents' by part, from logged timestamps |
| `docs/transcripts/` | all five agent transcripts: build, code review, design-review side chat, Fable review, second review |
| `reports/` | generated results: `results.md` for the main analysis, `rolling.md` for the walk-forward year |
