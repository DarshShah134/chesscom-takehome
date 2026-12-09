# Decisions, trade-offs, and an honest view of the model

## 1. The main finding: the API's game ratings are post-game

The obvious feature for this task is the two players' ratings, and every game in the Published Data API carries them (`white.rating`, `black.rating`, and the `WhiteElo`/`BlackElo` PGN tags). They are the ratings **after** the game.

**How I found it.** Before building anything, I took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings. The change had the sign of their **round-2** result in 355 of 355 decisive cases, and was unrelated to their round-1 result. A rating that already includes the game's result tells the model the answer.

**The fix.** A player's rating going into a game equals the rating reported for their *previous* rated, standard blitz game: the latest one that ended at or before this game started. The pipeline fetches each player's monthly game archive and takes that game's rating. If the tournament game is the player's first blitz game of the month, it also fetches the previous month's archive.

- This is exact for every game, including round 1, and it still holds if a player played other blitz games between rounds.
- If a player's archive is no longer public (closed accounts), their earlier games in the same tournament still give their rating from round 2 onward.

**What the leak would have been worth.** <!-- LEAK -->

**Checks** (`tests/test_ratings.py`, `tests/test_data_audit.py`, and the audit section of `reports/results.md`):

- The archive's copy of each tournament game reports the same rating as the tournament feed.
- When a player plays consecutive rounds, the pre-game rating in round *r*+1 equals the post-game rating in round *r*.
- The reported rating minus our pre-game rating moves with the result in essentially every decisive game.

**Cost.** One archive per player per month, about 1,500 requests and roughly a gigabyte, cached gzipped. That is the expensive part of the pipeline, and I think it is worth it.

## 2. Data

- **Tournaments.** Five consecutive Titled Tuesdays, 2026-02-10 to 2026-03-10: the two example dates from the brief and the three Tuesdays between them. In 2026 there is one 11-round blitz event per Tuesday, so this gives about 9,800 games among 990 players. Two tournaments would satisfy the brief, but five give enough training data plus a separate validation tournament, so the test tournament is only used once.
- **Collection.** Tournament → rounds → groups → games, through the API with no scraping. Every response is cached as raw gzipped JSON, so a result can be traced back to the exact bytes it came from.
- **Requests.** Serial by default (Chess.com's guidance), with backoff on rate limits and a generic User-Agent.
- **Label.** White's result as W, D or L, mapped from Chess.com's result codes. Unknown codes raise an error rather than being guessed.

## 3. Features: what is in, and what is out on purpose

| Feature | Why |
|---|---|
| `rating_diff` (pre-game) | the main signal; Elo/Glicko is built on it |
| `abs_rating_diff` | draws are likelier between evenly matched players, and a linear term cannot express that |
| `rating_mean` | stronger games draw more often |
| `round` | late rounds pair players with similar scores and different incentives |
| `points_diff` (earlier rounds only) | the Swiss state of the tournament going into the game |

**Left out because it is not known at game time:**

- the `/player/{u}/stats` endpoint: current rating, best rating and record, as of today rather than the game date;
- the profile endpoint: the title is today's title, which might differ from the title on the game date;
- anything from the game itself: moves, opening, length, termination, clocks.

**Leakage test.** `tests/test_features.py::test_features_invariant_to_current_and_future_results` rewrites the outcomes and post-game ratings of round *r* and every later round. It then checks that the features of rounds ≤ *r* do not change. Any feature that peeks at the current game or the future fails this test.

**Known simplification.** Points from earlier rounds count games only, not byes or missed rounds. This is a slight undercount for a few players, and it is still pre-game information.

## 4. Split

By tournament and in time order:

- train: 02-10, 02-17 and 02-24;
- validation: 03-03;
- test: 03-10.

Why not a random split?

- Games within one tournament share players, pairings and conditions on the day, so a random split puts near-duplicate information on both sides.
- The real use is predicting next week's event from past ones.

The code checks that every validation game starts after the last training game ends, and every test game after the last validation game.

Validation is used for one decision only: the L2 strength C of each logistic model. The final models are then refit on train plus validation and scored once on the test tournament.

## 5. Models

1. **Class prior.** Training frequencies of W, D and L. This is the floor for log loss.
2. **Elo expectation with a constant draw rate.** `E = 1/(1+10^(-diff/400))`, with P(D) equal to the training draw rate and P(W) and P(L) equal to E and 1−E minus half the draw rate each. It has no learned weights. It answers the question "does a model add anything beyond the rating formula?"
3. **Multinomial logistic regression** on the standardised features. It is simple, well calibrated by construction, and easy to inspect. I also fit a version on `rating_diff` alone, to separate "a fitted rating curve" from "the extra features".
4. **A leaky copy of model 3,** trained and scored on the post-game ratings. It measures the leak and is not a model to use.

I did not try gradient boosting or larger models. With five weak features and about 8,000 training games, the brief's "simple, well-reasoned" request and the risk of overfitting both point the same way.

<!-- QUALITY -->
