# Predicting Titled Tuesday results from pre-game information

Chess.com Engineering Internship (AI/ML) take-home, **Option A**. The question: for a game in a Titled Tuesday, what are the probabilities that White wins, draws or loses, using only what is known when the game starts?

**Summary.**

1. **The ratings the API reports on each game are post-game.** Each one already contains that game's result. This pipeline rebuilds every player's pre-game rating from their previous game, and tests that no feature can see the result.
2. **On a held-out later tournament (2026-03-10, 2,024 games),** a multinomial logistic regression reaches a **log loss of 0.761**:
   - the class prior scores 0.906;
   - the standard Elo curve (scale 400) scores 0.770;
   - the same Elo curve with its scale fitted (568 in place of 400) scores 0.759, which is as good as the regression.
3. **Most of the gain is one number: the rating scale.** Standard Elo is overconfident for titled blitz.
   - Refitting its scale is worth 0.011 in log loss on the test week, with a 95% bootstrap interval of 0.003 to 0.020.
   - On that one week, neither the regression nor its extra features add anything measurable beyond the refitted scale (−0.002, interval −0.005 to +0.002). Point 5 revises this.
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.731. The leak is worth 0.030, nearly three times what refitting the scale is worth.
5. **A full year of walk-forward tests confirms the scale and revises the rest.** This covers every 2026 Titled Tuesday: 45 test weeks and 88,064 games. Each week is predicted only from earlier weeks.
   - Refitting the scale gains **0.022**. The interval from resampling whole weeks is 0.021 to 0.024, and the gain is positive in all 45 weeks. The fitted scale settles near 590.
   - The regression adds a further **0.003** (interval 0.0025 to 0.0037), positive in 42 of 45 weeks. It learns two things Elo cannot express:
     - White's first-move edge: White wins 48.5% of games and Black 43.0%;
     - draws rising with the strength of the game, from 6.7% to 11.2% across rating quintiles.
   - 03-10 was one of the three weeks in which the regression did not help.
   - Results on the 40 weeks outside the main analysis's window, which played no part in any design choice, are the same.
   - The leak is worth 0.027, and it shows up in every week. The full report is in [`reports/rolling.md`](reports/rolling.md).

| Test, 2026-03-10 | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior / majority class | 0.906 | 0.566 | 0.473 |
| Elo, standard scale 400 | 0.770 | 0.448 | 0.696 |
| Elo, fitted scale (568) | 0.759 | 0.442 | 0.696 |
| **Logistic regression (pre-game features)** | **0.761** | **0.443** | **0.697** |
| *Leaky: same model on post-game ratings* | *0.731* | *0.421* | *0.698* |

| Walk-forward, 45 weeks of 2026 (88,064 games) | Pooled log loss |
|---|---|
| Class prior | 0.924 |
| Elo, standard scale 400 | 0.819 |
| Elo, fitted scale | 0.797 |
| **Logistic regression (pre-game features)** | **0.793** |
| *Leaky: same model on post-game ratings* | *0.766* |

The details:

- [`docs/DECISIONS.md`](docs/DECISIONS.md): decisions, trade-offs, an honest view of model quality, and what's next;
- [`reports/results.md`](reports/results.md): the full generated results, including calibration, a breakdown by round and the bootstrap.

## How I worked with AI

Claude Code built the original pipeline. The original build and review transcripts are in [`docs/transcripts/`](docs/transcripts/README.md). My part was setting up how the agents work and making the calls. Two of those calls changed the result.

**The setup.** I run agents through my own setup. Every agent follows its rules:

- spec and failing tests before code, with leakage tests as acceptance checks;
- each change reviewed read-only by a separate agent;
- the strongest model kept for design decisions;
- nothing external, such as pushing or publishing, without my approval;
- time logged from timestamps, never estimated afterwards ([`docs/TIME.md`](docs/TIME.md)).

**Two decisions that changed the result** (they ran at the same time on 2026-12-09):

1. **A design review by a stronger model.** The first version reported that the regression beat Elo by 0.022 in log loss.
   - I asked for the modelling decisions to be reviewed by a stronger model (Claude Fable).
   - It found the Elo baseline handicapped: a fixed draw share floored the underdog's chances, which inflated the gain.
   - Against a fair Elo with its scale refitted, the regression's edge on the test week disappeared (commit d3ae907).
2. **A full-year test before submitting.** The build agent proposed a walk-forward test over every 2026 Titled Tuesday. I chose to run it before submitting rather than leave it as future work, and it ran alongside the design review.
   - The review's single-week headline said the regression adds nothing over the refitted Elo.
   - Over 45 weeks it does add a small, consistent gain: 0.003, positive in 42 of 45 weeks. The test week was one of the three where it didn't.

For the rating fix, I specified a regression test for adding an unrelated game, proposed a 60-day lookback, and asked for both datasets to be rebuilt. The rebuilt datasets agree on all 19,654 player ratings in the games they share.

## My take

My answers to four questions about the results. I wrote them on 2026-12-10, after the analysis, and the agent committed them. The figures below were updated after the 60-day coverage fix. Figures that are not in `reports/` come from [`scripts/my_take_figures.py`](scripts/my_take_figures.py). In that script, a "rating anomaly" is a post-game rating that moved against the result, measured from the reconstructed pre-game rating.

**If Chess.com showed these win/draw/loss probabilities to players before a game, what would I worry about or change first?**

My first worry is reflexivity: showing pre-game odds changes how people play. Telling an underdog in round 1 they have a 12% win chance invites tilt or reckless play, and surfacing elevated draw odds in late rounds between top seeds (where draws reach 11.5–12.8% in rounds 9–10 between top-quintile pairings, and 11.2% in the top rating quintile) can nudge quick agreed draws to lock up prize spots. Once players react to the numbers, calibration learned on past games breaks. I would ship this to spectators and broadcasts first, not players. On the model side, I would fix stale ratings before showing users anything: the pipeline drops 0.5–0.7% of games with no recent blitz history and treats a 40-day-old rating identically to one from five minutes ago, even though rating-anomaly rates jump about 53x past a week (0.012% at one hour or less vs. 0.646% over seven days; 70% of wrong-sign moves across the year happen in round 1). Inside Chess.com, I would use live pre-game Glicko rating deviation (RD) to widen the displayed uncertainty—or hide the bar when a rating is stale.

**Which result here do I trust least, and why?**

The logistic regression's +0.0031 pooled log-loss edge over fitted-scale Elo (0.7934 vs. 0.7966 across 45 weeks, interval 0.0025–0.0037) and the week-by-week regularization tuning behind it. First, it is not a fair test of "ML vs. rating formula": fitted-scale Elo is forced to be color-symmetric (P(W) = P(L) at equal ratings) even though White wins 48.5% of games vs. Black's 43.0%, and it holds draw probabilities flat across strength quintiles. Almost all of that +0.0031 comes from giving the regression an intercept for White and a slope on rating_mean, not from tournament-state features (round and points_diff stay near zero, and points_diff undercounts byes and missed rounds anyway). Second, choosing L2 strength C on a single validation tournament (t-1) is noisy—in reports/rolling.md, C whipsaws between 0.001 and 10.0 from week to week—and the week-resampled bootstrap interval is still optimistic because the same titled regulars recur every Tuesday and expanding-window folds share nearly identical training sets.

**What would I build next, and why that over the other options?**

I would add point-in-time rating uncertainty (days since a player's last rated blitz game and 30-day game volume as proxies for Glicko RD) interacting with rating_diff, inside a compact four-parameter rating model that includes White's first-move edge and a strength-dependent draw rate. The entire project points to one dominant source of error: standard Elo's 400 scale is overconfident (pushing White-win ECE to 0.060 vs. 0.017 once rescaled) and flattens to ~568–590 here, worth 0.0224 in pooled log loss—over seven times everything else combined. Applying one global scale to every matchup treats two active regulars the same as someone returning from a month off, and this directly targets the biggest signal in the data while recovering the 0.5–0.7% of excluded games. I would prioritize it over gradient boosting (more model capacity will not invent signal that is not in five weak features), over per-player draw tendencies (heavy shrinkage chasing a noisy 8.5% base-rate class where predicted draw odds stay within 3–14%), and over productionizing the archive scraper (internally, Chess.com already has point-in-time ratings and RD in its database).

**Next time, what would I not let an agent decide on its own?**

Three things: the baseline definition, the evaluation stopping bar, and post-hoc revisions after touching the test set. In the first build, the agent chose a constant-draw Elo baseline that floored underdogs at 0.1% beyond a ~549-point gap; that artifact cost the baseline 0.0124 in log loss (0.7838 vs. 0.7714) and inflated the regression's apparent edge from 0.0094 to 0.0218, and the first read-only code review missed it because it audited for bugs and leakage rather than strawman baselines. Then the design review's revision, which fixed the baseline, stopped on one test week (2026-03-10) and declared the regression useless—leaving multi-week testing as future work, while the walk-forward I had approved was already running—when 03-10 happened to be one of only three weeks in 45 (alongside 11-24 and 12-01) where it trailed. Next time I would lock down the exact fair baseline math and require a multi-week walk-forward upfront, before anything touches a test set, rather than letting an agent decide when a result looks finished.

## Run it

One command reproduces everything, from the API to the report:

```bash
uv run ttpredict all
```

`make` does the same. [uv](https://docs.astral.sh/uv/) installs the pinned dependencies from `uv.lock` on first use.

- **First run.** The five-tournament build fetches tournament feeds and the monthly player archives needed to cover the 60-day lookup. Responses are cached under `data/raw/`. The default request mode is serial. Use `uv run ttpredict all --offline` to rebuild once the cache is populated.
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
2. **Fix the ratings.** The `rating` that the API reports on a game is the player's rating *after* that game, so it contains the result. The pipeline rebuilds each player's rating *going into* the game from their latest other rated, standard-rules blitz game ending in the 60 days up to game start, inclusive. It checks the player’s monthly archives and completed games in the same tournament. Both the rating and its source game's end time are saved.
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
| `scripts/my_take_figures.py` | reproduces the figures in "My take" that are not in `reports/` |
| `docs/transcripts/` | the five original agent transcripts: build, code review, design-review side chat, Fable review, second review |
| `reports/` | generated results: `results.md` for the main analysis, `rolling.md` for the walk-forward year |
