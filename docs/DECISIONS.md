# Decisions, trade-offs, and an honest view of the model

## 1. The main finding: the API's game ratings are post-game

The obvious feature for this task is the two players' ratings, and every game in the Published Data API carries them (`white.rating`, `black.rating`, and the `WhiteElo`/`BlackElo` PGN tags). They are the ratings **after** the game.

**How it was found.** The AI coding agent that built this pipeline found it while probing the API, before any code was written ([`TIME.md`](TIME.md) says who did what). It took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings. The change had the sign of their **round-2** result in 355 of 355 decisive cases, and was unrelated to their round-1 result. A rating that already includes the game's result tells the model the answer.

**The fix.** A player's rating going into a game equals the rating reported for their *previous* rated, standard blitz game: the latest one that ended at or before this game started. The pipeline fetches each player's monthly game archive and takes that game's rating. If the tournament game is the player's first blitz game of the month, it also fetches the previous month's archive.

- A pre-game rating exists wherever the player has an earlier rated blitz game in that month or the month before. That covers 9,746 of 9,827 games (99.2%), including round 1. It also covers a player who played other blitz games between rounds. The review agent found 4 such cases, games that ended 41–259 seconds before the next round.
- It is the rating after the previous game, which is not always the rating in force at the start. In 9 of 18,032 decisive player-games the rating then moved against the result, so it had changed in between: without a game in the archive, or through a second game that overlapped this one.
  - Seven of the 9 are in round 1, where the previous game can be days old. The largest is 359 points.
  - The other 18,023 fit the rule: 17,869 moved with the result, and 154 did not move, because ratings are whole numbers.
- If a player's archive is no longer public (closed accounts), their earlier games in the same tournament still give their rating from round 2 onward.

**What the leak would have been worth.** The same logistic regression, trained and scored on the post-game ratings, reaches a test log loss of **0.732**, against **0.762** for the honest version. A post-game rating moves only about 6 points per game, yet that is worth 0.030 in log loss. Refitting the Elo scale, the only real gain over standard Elo (section 6), is worth 0.011. Accuracy hardly moves (0.697 against 0.696), which is one reason to judge on log loss: accuracy would have hidden both the leak and the real gain.

**Checks** (`tests/test_ratings.py`, `tests/test_data_audit.py`, and the audit section of `reports/results.md`):

- The archive's copy of each tournament game reports the same rating as the tournament feed.
- When a player plays consecutive rounds, the pre-game rating in round *r*+1 equals the post-game rating in round *r*.
- The reported rating minus our pre-game rating moves with the result in 17,869 of 18,032 decisive player-games, and against it in 9 (above).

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

Validation is used for one decision only: the L2 strength C of each logistic model. The final models are then refit on train plus validation and scored on the test tournament. The logistic models were fixed before that scoring and have not changed since. The Elo baselines have (section 5).

## 5. Models

1. **Class prior.** Training frequencies of W, D and L. This is the floor for log loss.
2. **Elo expectation with a draw share.** `E = 1/(1+10^(-diff/400))` and `P(D) = 4·d·E·(1−E)`, with P(W) and P(L) equal to E and 1−E minus half of P(D) each.
   - Draws fade as a game gets more one-sided, P(W) + P(D)/2 is exactly E, and no probability needs clipping.
   - Its one fitted number is d, the draw rate between equally rated players. It is set so that the mean predicted draw probability equals the training draw rate.
   - It answers the question "does a model add anything beyond the rating formula?"
3. **The same Elo curve with a fitted scale.** One more number: the scale that minimises training log loss, in place of 400.
   - It has no hyperparameter. It is fit on train for the validation table, and refit on train plus validation for the test.
   - It answers the question "is anything needed beyond a rescaled rating formula?"
4. **Multinomial logistic regression** on the standardised features. It is simple, well calibrated by construction, and easy to inspect. I also fit a version on `rating_diff` alone, to separate "a fitted rating curve" from "the extra features".
5. **A leaky copy of model 4,** trained and scored on the post-game ratings. It measures the leak and is not a model to use.

**The Elo baseline was revised after the first results.** The first version gave draws the same share at every rating gap.

- Beyond a gap of about 550 points that makes the underdog's win probability negative, so it needed an arbitrary floor of 0.1%. It also cut the underdog's chances well before that.
- A later design review, also by an AI agent, showed that this cost the baseline 0.012 in log loss on the test tournament (0.784 against 0.771). It had made the regression's margin over Elo look like 0.022.
- The revision makes the baselines stronger and leaves the regression untouched. It was still made after the test tournament had been scored, so for the baselines the test set was not used only once.

I did not try gradient boosting or larger models. With five weak features and about 8,000 training games, the brief's "simple, well-reasoned" request and the risk of overfitting both point the same way.

## 6. Honest view of model quality

Test tournament 2026-03-10: 2,013 games. The full tables are in `reports/results.md`.

| Model | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior (accuracy: always predict "White wins") | 0.907 | 0.566 | 0.474 |
| Elo, standard scale 400 | 0.771 | 0.448 | 0.695 |
| Elo, fitted scale (569) | 0.760 | 0.442 | 0.695 |
| Logistic, `rating_diff` only | 0.763 | 0.444 | 0.696 |
| **Logistic, all features** | **0.762** | **0.444** | **0.696** |
| *Leaky: post-game ratings (not a model)* | *0.732* | *0.422* | *0.697* |

What I take from it:

- **The pre-game rating difference carries almost all of the signal.** The standard Elo curve alone gets most of the way from the class prior (0.907 → 0.771).
- **One number explains the rest: the rating scale.** Refitting the Elo scale gains 0.011 in log loss over the standard curve (paired bootstrap 95% interval 0.003–0.020).
  - Standard Elo is overconfident here. In the tenth of test games where it rates White's chances lowest, it gives White 7% on average, and White wins 14% (`reports/calibration.png`).
  - The fitted scale is **569 rating points for a tenfold change in odds, against Elo's 400**. Fitted on the three training tournaments alone it is 554. Among titled players in blitz, a rating gap is worth roughly 30% less than the formula says.
  - Chess.com rates with Glicko, whose rating-deviation term also flattens the curve, so the direction is plausible.
- **On this test week, the regression adds nothing beyond the rescaled curve.** Over the full year it adds a small, consistent gain (section 7).
  - Against Elo with a fitted scale its gain is −0.002, with an interval of −0.005 to +0.002. Two numbers do as well as twelve coefficients.
  - Against standard Elo its gain is 0.009, with an interval of −0.000 to +0.020.
- **On this test week, the extra features add nothing measurable:** +0.001 log loss over `rating_diff` alone, with an interval of −0.002 to +0.004. Over the full year they add 0.002 (section 7).
  - I kept them because they are cheap, pre-game and interpretable, and the regularisation chosen on validation keeps them small.
  - With a different validation result I would drop them.
- **Draws are essentially unpredictable** from this information. The base rate is 7.5–8.7%. In 98% of games the model's draw probability is between 3% and 14%, so a draw is never the most likely outcome.
  - In training, stronger games drew more often (`rating_mean` has the largest draw coefficient).
  - On the test tournament the observed draw rate was flat across rating quartiles (6.6–8.2%). Over the full year the effect is clear: draws rise from 6.7% to 11.2% across rating quintiles (section 7). The single week was noise.
- **Calibration is good for the logistic model** (per-class ECE of 0.016–0.027) and for Elo with a fitted scale (0.017–0.018). It is worse for standard Elo (up to 0.060). If these probabilities were shown to users, for example as a pre-game win-probability bar, calibration would matter more than accuracy.
- **Tournament-to-tournament variation is larger than the differences between models.** The same models scored 0.02–0.07 worse in log loss on the validation tournament (03-03) than on the test tournament (03-10). One test tournament is a small sample.

**Limitations:**

- The bootstrap resamples games independently, but each player appears in up to 11 games, so the intervals are somewhat too narrow.
- 81 of 9,827 games (0.8%), 58 of them in round 1, are excluded because a player had no pre-game rating. That is 85 players, each in their first game of a tournament.
  - 84 of the 85 had no earlier rated blitz game in the tournament's calendar month or the one before. That lookback is 30 to 54 days, depending on the tournament's date.
  - 1 has an archive that is no longer public.
  - So the excluded games under-represent players with no recent blitz games. Closed accounts are barely affected.
- The Elo baselines were revised after the test tournament was first scored (section 5).
- **Known issue (found in review, not yet fixed): a game's pre-game rating can depend on which other games are in the build.**
  - The lookup sees every archive month fetched for that player, not a fixed window. So a rating can come from further back than the stated 30–54-day lookback, when another game of the same player caused an older month to be fetched.
  - The five-tournament and full-year builds share 9,827 games, and they disagree on 28 of those 19,654 player-games: 14 are rated in only one build, and 14 have different ratings.
  - The fix is a fixed window applied inside the lookup, such as the 60 days before the game starts.
  - The "rating anomaly" figures in the README's "My take" come from the local archive cache, so they inherit this issue.
- One time control and one event type. The main analysis covers five weeks, and section 7 covers all of 2026.

## 7. Walk-forward over every 2026 Titled Tuesday

The main analysis rests on one test week, and its Elo baselines were revised after that week had been scored. So I tested every week of 2026 the same way (`uv run ttpredict rolling`, `reports/rolling.md`).

**Setup:**

- 49 tournaments, 01-06 to 12-08: 96,398 games, 0.5% without a pre-game rating. They were found through the API, from the tournament lists of the main analysis's regular players.
- For each week from the fifth on: train on every earlier week except the last, choose C on that last week, refit on both, and score the week.
- That gives 45 test weeks and 88,233 test games.
- Intervals come from resampling whole weeks. Players recur across weeks, so they are slightly optimistic, but far less than intervals from resampling games.

**Checks:**

- Run on the five main-analysis tournaments, the walk-forward code produces exactly one fold. It reproduces the main analysis's test log losses for all six models to six decimals.
- A fold's predictions do not change when the outcomes of the test week or later weeks change (`tests/test_rolling.py`).

| Over 45 test weeks | Pooled log-loss gain | 95% interval | Weeks positive |
|---|---|---|---|
| Elo (scale 400) over the class prior | 0.105 | 0.100–0.110 | 45 of 45 |
| Elo with fitted scale over Elo (scale 400) | 0.022 | 0.021–0.024 | 45 of 45 |
| Logistic (all features) over Elo with fitted scale | 0.003 | 0.0025–0.0037 | 42 of 45 |
| Logistic (all features) over logistic (`rating_diff` only) | 0.002 | 0.0015–0.0023 | 42 of 45 |
| *Leak: post-game over pre-game ratings* | *0.027* | *0.027–0.028* | *45 of 45* |

**What this changes:**

- **The rating scale is confirmed, and the effect is twice as large.** The scale fitted on all earlier weeks runs from 554–571 in February to 589 in December, and never comes close to 400.
- **The regression earns its place after all, but only just.** Its extra 0.003 is about a seventh of the scale's gain. It comes from what symmetric Elo cannot express:
  - **White's first-move edge.** White wins 48.4% of test games and Black 43.0%. P(W) + P(D)/2 = E(gap) gives White no edge at all.
  - **Draws that rise with the strength of the game.** From 6.7% in the weakest quintile to 11.2% in the strongest. The regression tracks this (6.6% to 11.3%), while Elo predicts about 8.5% everywhere.
  - In the last fold's coefficients, `rating_mean` has the largest draw coefficient (+0.13 per standard deviation). `round` and `points_diff` stay close to zero.
- **The single test week was unlucky for the regression.** 03-10 is one of the 3 weeks in 45 where it trailed fitted Elo. A one-week test could not see a 0.003 effect. This is why the walk-forward matters more than any single held-out tournament.
- **The 40 test weeks outside the main analysis's window show the same gains** (0.023, 0.003 and 0.002). They played no part in any choice, so the post-hoc revision of the baselines did not flatter them.
- **The leak would add 0.027 in every one of the 45 weeks.** That is more than everything the honest models gain over standard Elo combined.

## 8. What I would do next with more time

1. **Elo with a first-move term and a strength-dependent draw rate.** Section 7 shows those are exactly what the regression adds, so a four-parameter rating model might match it. That would be simpler to explain and to ship. Separately, a bootstrap clustered by player as well as by week would give tighter honest intervals.
2. **Rating uncertainty, point in time.** Game records carry no Glicko rating deviation, but the archives allow proxies: days since the player's last blitz game, and games in the previous 30 days. These should tell the model when a rating is stale.
3. **Player-level tendencies, point in time.** A shrunk draw rate and recent form from each player's archive before the game. This is the most plausible route to predicting draws.
4. **A fuller structured draw model** (Davidson or ordered logit), which builds in W > D > L with fewer parameters than a multinomial model. The two-number Elo curve is a first step that way, and it already matches the regression.
5. **Production details.**
   - Fetch archives incrementally: only months not yet cached, with ETag/Last-Modified.
   - Cache the "rating as of time t" lookup.
   - Monitor calibration week by week.

