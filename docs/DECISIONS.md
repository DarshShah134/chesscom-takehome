# Decisions, trade-offs, and an honest view of the model

## 1. The main finding: the API's game ratings are post-game

The obvious feature for this task is the two players' ratings, and every game in the Published Data API carries them (`white.rating`, `black.rating`, and the `WhiteElo`/`BlackElo` PGN tags). They are the ratings **after** the game.

**How I found it.** Before building anything, I took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings. The change had the sign of their **round-2** result in 355 of 355 decisive cases, and was unrelated to their round-1 result. A rating that already includes the game's result tells the model the answer.

**The fix.** A player's rating going into a game equals the rating reported for their *previous* rated, standard blitz game: the latest one that ended at or before this game started. The pipeline fetches each player's monthly game archive and takes that game's rating. If the tournament game is the player's first blitz game of the month, it also fetches the previous month's archive.

- This is exact wherever the player has an earlier rated blitz game in that month or the month before, which covers 99.2% of games, including round 1. It still holds if a player played other blitz games between rounds. The reviewer found 4 such cases, games that ended 41–259 seconds before the next round.
- If a player's archive is no longer public (closed accounts), their earlier games in the same tournament still give their rating from round 2 onward.

**What the leak would have been worth.** The same logistic regression, trained and scored on the post-game ratings, reaches a test log loss of **0.732**, against **0.762** for the honest version. A post-game rating moves only about 6 points per game, yet that is worth 0.030 in log loss. The honest model's entire gain over the Elo baseline is 0.022. Accuracy hardly moves (0.697 against 0.696), which is one reason to judge on log loss: accuracy would have hidden both the leak and the real gain.

**Checks** (`tests/test_ratings.py`, `tests/test_data_audit.py`, and the audit section of `reports/results.md`):

- The archive's copy of each tournament game reports the same rating as the tournament feed.
- When a player plays consecutive rounds, the pre-game rating in round *r*+1 equals the post-game rating in round *r*.
- The reported rating minus our pre-game rating moves with the result in essentially every decisive game.

**Cost.** One archive per player per month: 1,669 requests in all, about 300 MB once cached gzipped. That is the expensive part of the pipeline, and I think it is worth it.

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

## 6. Honest view of model quality

Test tournament 2026-03-10: 2,013 games, scored once. The full tables are in `reports/results.md`.

| Model | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior (accuracy: always predict "White wins") | 0.907 | 0.566 | 0.474 |
| Elo expectation + draw rate | 0.784 | 0.449 | 0.695 |
| Logistic, `rating_diff` only | 0.763 | 0.444 | 0.696 |
| **Logistic, all features** | **0.762** | **0.444** | **0.696** |
| *Leaky: post-game ratings (not a model)* | *0.732* | *0.422* | *0.697* |

What I take from it:

- **The pre-game rating difference carries almost all of the signal.** The Elo formula alone gets most of the way from the class prior (0.907 → 0.784).
- **The logistic model beats Elo by 0.022 in log loss** (paired bootstrap 95% interval 0.009–0.035).
  - Nearly all of that comes from **refitting the rating curve**, not from the extra features.
  - Elo is overconfident here. When it gives White a 5% chance, White wins about 14% of the time (`reports/calibration.png`).
  - The fitted curve values a tenfold change in odds at about **536 rating points, against Elo's 400**. Among titled players in blitz, a rating gap is worth roughly a quarter less than the formula says.
  - Chess.com rates with Glicko, whose rating-deviation term also flattens the curve, so the direction is plausible.
- **The extra features add nothing measurable:** +0.001 log loss over `rating_diff` alone, with an interval of −0.002 to +0.004.
  - I kept them because they are cheap, pre-game and interpretable, and the regularisation chosen on validation keeps them small.
  - With a different validation result I would drop them.
- **Draws are essentially unpredictable** from this information. The base rate is 7.5–8.7%. In 98% of games the model's draw probability is between 3% and 14%, so a draw is never the most likely outcome.
  - In training, stronger games drew more often (`rating_mean` has the largest draw coefficient).
  - On the test tournament the observed draw rate was flat across rating quartiles (6.6–8.2%). That effect did not carry over.
- **Calibration is good for the logistic model** (per-class ECE of 0.016–0.027) and worse for Elo (up to 0.060). If these probabilities were shown to users, for example as a pre-game win-probability bar, calibration would matter more than accuracy.
- **Tournament-to-tournament variation is larger than the differences between models.** The same models scored 0.02–0.06 worse in log loss on the validation tournament (03-03) than on the test tournament (03-10). One test tournament is a small sample.

**Limitations:**

- The bootstrap resamples games independently, but each player appears in up to 11 games, so the intervals are somewhat too narrow.
- 81 of 9,827 games (0.8%), mostly in round 1, are excluded because a player had no visible blitz game in the previous two months, or because their archive has gone. This may under-represent closed accounts, some of which may have been closed for fair-play reasons.
- One time control and one event type, over five weeks.

## 7. What I would do next with more time

1. **Rolling-origin evaluation over many more Titled Tuesdays:** train on everything before week *t* and test on week *t*, for every week of 2026. Use a bootstrap clustered by player. That turns "one test tournament" into a distribution and gives honest intervals.
2. **Rating uncertainty, point in time.** Game records carry no Glicko rating deviation, but the archives allow proxies: days since the player's last blitz game, and games in the previous 30 days. These should tell the model when a rating is stale.
3. **Player-level tendencies, point in time.** A shrunk draw rate and recent form from each player's archive before the game. This is the most plausible route to predicting draws.
4. **A structured draw model** (Davidson or ordered logit), which builds in W > D > L with fewer parameters than a multinomial model.
5. **Production details.**
   - Fetch archives incrementally: only months not yet cached, with ETag/Last-Modified.
   - Cache the "rating as of time t" lookup.
   - Monitor calibration week by week.

