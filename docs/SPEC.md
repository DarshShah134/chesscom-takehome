# Spec: Titled Tuesday outcome prediction (Option A)

Written before the code. The tests in `tests/` encode the acceptance checks below.

## Question
Given only what is known when a Titled Tuesday game starts, what are the probabilities that White wins, draws or loses?

## Data
- Source: Chess.com Published Data API (public, keyless). Every response is cached raw (gzipped JSON) under `data/raw/`, so a rerun makes no network calls.
- Tournaments: five consecutive Titled Tuesdays, 2026-02-10 through 2026-03-10 (the assignment's two example dates and the three Tuesdays between them).
- Unit: one rated blitz game between two players in a tournament round.
- Label: the result from White's perspective, one of `W`, `D` or `L`.

## The rating trap (found while probing the API, 2026-12-09)
The `rating` fields on a game, and the `WhiteElo`/`BlackElo` PGN tags, hold each player's rating **after** that game.
Evidence: take each player who played rounds 1 and 2 of 2026-02-10. Their change from the round-1 rating to the round-2 rating had the sign of their **round-2** result in 355 of 355 cases where that game was decisive. It was unrelated to the round-1 result (186 up, 178 down after a round-1 win or loss). Using these fields as features leaks the label.

**Pre-game rating rule (updated after the coverage review).** For each player, use the post-game rating from their most recent other rated, standard-rules blitz game ending between 60 days before the target starts and the start itself, inclusive. Search the player's public monthly archives and the target tournament's own completed games. A missing start or no qualifying observation gives a missing rating. Each snapshot records the matched game's end time alongside its rating.

## Features (all known at game start)
| Feature | Definition |
|---|---|
| `rating_diff` | White pre-game rating minus Black pre-game rating |
| `abs_rating_diff` | absolute value of `rating_diff` (draws cluster near zero) |
| `rating_mean` | mean of the two pre-game ratings (stronger games draw more) |
| `round` | tournament round, 1–11 |
| `points_diff` | White's points minus Black's points from games in **earlier rounds** of the same tournament |

Excluded on purpose: post-game ratings, anything from `/player/{u}/stats` or the profile endpoint (they describe the player today, not on the game date), and anything from the game itself (moves, opening, length, termination).

## Split
By tournament and by time, never at random:
- train: 02-10, 02-17, 02-24;
- validation: 03-03 (used once to pick regularisation);
- test: 03-10. It is touched once, after the final model is refit on train plus validation. (The Elo baselines were revised after that first scoring; see `DECISIONS.md`, section 5.)

Every test game starts after every training game ends.

## Models
1. Class prior: the training W/D/L frequencies for every game. Majority-class accuracy is reported too.
2. Elo expectation: `E = 1 / (1 + 10^(-rating_diff/400))`. P(D) = 4·d·E·(1 − E), P(W) = E − P(D)/2 and P(L) = 1 − E − P(D)/2, so nothing is clipped. Its only fitted number is d, the draw rate between equally rated players, set so that the mean predicted draw probability equals the training draw rate. A second row also fits the scale, in place of 400, by training log loss. (Revised after the design review: the first version used a constant P(D), which needed a floor on the underdog's win probability.)
3. Multinomial logistic regression on the standardised features above. The L2 strength is chosen on the validation tournament.
4. Leakage demo (not a real model): the same regression trained on post-game ratings, to measure how much the leak would have flattered the results.

## Metrics (on the test tournament)
- Primary: multiclass log loss.
- Also: multiclass Brier score, accuracy, and per-class calibration (a reliability table, expected calibration error, and a plot).
- A paired bootstrap of each model's log-loss gain over the Elo baselines, with a 95% interval. It resamples games, which ignores that a player appears in several games, so the interval is approximate.

## Acceptance checks (tests)
1. Labels: every Chess.com result code maps to W, D or L from White's side, and unknown codes raise.
2. Pre-game rating:
   - uses only earlier-ending rated blitz games;
   - ignores other time classes, unrated games and the game itself;
   - includes a game ending exactly 60 days before the start and excludes one a second older;
   - returns missing when there is no qualifying history or no start time;
   - preserves a game’s rating and matched timestamp when unrelated tournaments are added;
   - does not change when the ratings of the game itself or any later game change. This last check was added after the independent review.
3. Leakage invariance: changing the outcomes and post-game ratings of round *r* and every later round leaves the features of rounds ≤ *r* unchanged.
4. Feature list: contains no post-game or outcome-derived column.
5. Split: no tournament is in two splits, and every test game starts after the last training game ends.
6. Elo baselines: probabilities are positive and sum to 1 with no floor on the underdog, P(W) + P(D)/2 = E at every rating gap, P(W) = P(L) when the ratings are equal, P(W) rises with `rating_diff`, and each fit uses only the rows passed to it.
7. Data audit, on real data once it is cached: the archive's rating for each tournament game equals the tournament feed's rating, and the pre-game rating for round *r*+1 equals the post-game rating for round *r* when a player plays consecutive rounds.

## Rolling-origin evaluation (added 2026-12-09, after the main analysis)
The main analysis has one test tournament, and its Elo baselines were revised after that tournament had been scored. The rolling evaluation checks both on weeks that played no part in those choices.

- **Data.** Every 2026 Titled Tuesday, from 01-06 to 12-08: 49 events. They are found with `ttpredict discover`. The API has no tournament search, so the index is the tournament lists of the regular players from the main analysis. The data goes through the same pipeline and the same pre-game rating rule.
- **Folds.** For each tournament *t* from the fifth onward, in start-time order:
  - test on *t*;
  - choose C on *t*−1;
  - train on every tournament before *t*−1 (an expanding window).

  The final models are refit on train plus validation. They are the same five models as the main analysis, plus the leaky demonstration.
- **Metrics.**
  - Log loss pooled over every test game, and per week.
  - The gain of one model over another, with a 95% interval from a bootstrap that resamples whole weeks, and the share of weeks in which the gain is positive.
  - The same summary for the test weeks outside the main analysis's window (02-10 to 03-10).
- **Checks** (`tests/test_rolling.py`):
  - folds walk forward, and training never includes the validation or test tournament;
  - a fold's test predictions do not change when the outcomes of the test week or later weeks change;
  - the bootstrap resamples whole weeks.

## One command
`uv run ttpredict all` (or `make`): fetch with caching, build the dataset, check for leakage, train, evaluate, and write `reports/`. The rolling evaluation is a separate command, `uv run ttpredict rolling`, because its first run downloads much more data.
