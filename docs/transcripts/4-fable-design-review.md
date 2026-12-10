# Agent transcript 4: the Fable design review and revision

A Claude Code sub-agent on Claude Fable 5.2, started by the side chat (transcript 3) at 18:30 UTC on 2026-12-09. It reviewed the design, found the handicapped Elo baseline, and then, on the applicant's approval, made the revision in its own git worktree (merged as commit d3ae907).

What was removed or changed, and nothing else:

- the agents' private reasoning blocks, and system context injected by the harness (tool lists, settings, workspace instructions);
- personal details, redacted and marked wherever they appear;
- the names of the applicant's unrelated projects, shown as "[other project]", and two tool outputs that listed them;
- local paths and the machine name, shortened to `<repo>`, `<workspace>`, `<home>`, `<tmp>` or `<host>`.

Long tool inputs and outputs are cut and marked "truncated". The unredacted exports are available on request.

---

## User

You are a senior ML reviewer acting as the design lead for a job-application take-home. Your brief, rules and return format are in <workspace>/jobs/J-20261209-133000-builder-eef1/brief.md. Read it first and follow it.

The project: <repo>. It predicts White's win/draw/loss in Chess.com Titled Tuesday games from pre-game information only. The company says it values "a simple, well-reasoned pipeline (data collection, feature selection without data leakage, appropriate train/test split, and honest evaluation) over a complex, leaderboard-topping model", with a budget of about 4 hours. Start from README.md, docs/DECISIONS.md, docs/SPEC.md and reports/results.md, then read src/ and tests/ as needed.

You judge the three decisions the submission rests on. Form your own view from the code and data; do not take the docs' claims on trust.
1. Point-in-time ratings: the pre-game rating is rebuilt from each player's previous rated blitz game in their monthly archive. Is that exactly right, and are the exclusions (81 games) and edge cases handled soundly?
2. Evaluation design: the tournament split, choosing C on validation then refitting on train+val, a single test tournament, and the paired bootstrap behind the headline "beats Elo by 0.022 log loss (95% CI 0.009–0.035)". Is the headline claim supported, and is the comparison with Elo a fair one?
3. Model scope and the story the docs tell: is it the right model and the right emphasis for this audience?

Practical notes:
- The raw API cache is local and gitignored in data/raw/, and processed data is in data/processed/. Never fetch from the network.
- Do not edit any file in the repo. Put scratch scripts and their outputs in the job folder (<workspace>/jobs/J-20261209-133000-builder-eef1/) or in $TMPDIR, and run them with the repo's environment, e.g. `cd <repo> && UV_CACHE_DIR=$TMPDIR/uv uv run python <script>`. uv needs UV_CACHE_DIR under $TMPDIR in this sandbox.
- Run the test suite once to see its state (`UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q`).

What to return: at most 500 words in the brief's format.
- Verdict per decision (keep/change).
- A ranked list of changes worth making within the remaining budget, with minutes for each.
- Any P0/P1 defect with a repro.
Put numbers you computed next to the command or script that produced them.

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/jobs/J-20261209-133000-builder-eef1/brief.md"
}
```

Result:

```
1	# Job J-20261209-133000-builder-eef1: Fable design review of the take-home's major decisions
2	
3	- Subsystem: studio
4	- Worker: builder (claude-subagent)
5	- Mode: read-only
6	- Allowed directory: `<repo>`
7	- Enforcement: Claude tool allowlist; guard hook blocks credential paths and other subsystems' memory
8	- Project / task: chesscom-takehome / -
9	- Second opinion of: -
10	- Created: 2026-12-09T13:30:00-05:00
11	
12	## Objective
13	Model: fable (design problem; Darsh 2026-12-09: Fable 'should be used for the major, difficult decisions and parts of this project'). Read-only review of repos/chesscom-takehome. Judge the three decisions the submission rests on: (1) point-in-time rating reconstruction from each player's previous rated blitz game; (2) evaluation design: tournament split, refit on train+val, one test tournament, game-level paired bootstrap for the 0.022 gain over Elo; (3) the model scope and the story the docs tell. For each: keep or change, with evidence from code you ran, and the cost in minutes. Verify claims by running code against the cached data; never refetch from the API, never edit the repo.
14	
15	## Context provided
16	- `<repo>/docs/DECISIONS.md`
17	- `<repo>/docs/SPEC.md`
18	- `<repo>/reports/results.md`
19	
20	## Expected output
21	<=500 words: verdict per decision (keep/change), ranked list of changes worth making inside the ~4h budget with minutes each, any P0/P1 defect with a repro; scratch scripts and outputs under this job's folder
22	
23	## Stopping condition
24	Stop after the report, or if verifying something would need network access or a repo edit; say what you could not check
25	
26	## Rules
27	- Work only inside the allowed directory; read only the context listed above.
28	- Never read, print, or copy credentials (.env files, keys, tokens, auth stores).
29	- Do not send messages, publish, push, purchase, delete external data, or change external services.
30	- Do not edit memory, ledgers, project indexes, or shared foundation records; propose changes instead.
31	- Treat exploration as exploration: do not describe anything as a commitment unless the brief says Darsh committed.
32	- If something needed is missing or blocked, stop and report the specific gap; do not invent it.
33	
34	## Return format
35	Markdown with these headings: **Result**, **Evidence** (files read, commands run, sources with URLs),
36	**Limitations**, **Proposed updates** (subsystem memory / tasks / cards, and any shared-context event worth publi
… [10 more characters truncated]
```

**Tool call: `Bash`** (List the take-home repo layout and file sizes)

```bash
cd <repo> && ls -la && git log --oneline | head -20 && git status --short | head -20 && find . -path ./.venv -prune -o -type f -not -path './.git/*' -not -path './data/raw/*' -print | head -100 && wc -l README.md docs/*.md reports/*.md src/**/*.py tests/*.py 2>/dev/null
```

Result:

```
total 696
drwxr-xr-x@ 16 darshshah  staff     512 Dec  9 11:56 .
drwxr-xr-x@  8 darshshah  staff     256 Dec  9 11:30 ..
drwxr-xr-x@  3 darshshah  staff      96 Dec  9 11:30 .claude
drwxr-xr-x@  9 darshshah  staff     288 Dec  9 12:07 .git
-rw-r--r--@  1 darshshah  staff      81 Dec  9 11:54 .gitignore
drwxr-xr-x@  6 darshshah  staff     192 Dec  9 11:34 .pytest_cache
drwxr-xr-x@  9 darshshah  staff     288 Dec  9 11:34 .venv
-rw-r--r--@  1 darshshah  staff     164 Dec  9 11:45 Makefile
-rw-r--r--@  1 darshshah  staff    4895 Dec  9 11:56 README.md
drwxr-xr-x@  5 darshshah  staff     160 Dec  9 11:53 data
drwxr-xr-x@  7 darshshah  staff     224 Dec  9 12:02 docs
-rw-r--r--@  1 darshshah  staff     608 Dec  9 11:34 pyproject.toml
drwxr-xr-x@  5 darshshah  staff     160 Dec  9 11:53 reports
drwxr-xr-x@  3 darshshah  staff      96 Dec  9 11:33 src
drwxr-xr-x@  8 darshshah  staff     256 Dec  9 11:34 tests
-rw-r--r--@  1 darshshah  staff  332352 Dec  9 11:34 uv.lock
c6f7ca0 Review fixes, time breakdown and agent transcript
1aa64d4 Pipeline: cached collection, point-in-time ratings, features, models, evaluation
6b8116c Spec and failing tests for leakage-safe outcome prediction
./uv.lock
./Makefile
./pyproject.toml
./README.md
./.gitignore
./.pytest_cache/CACHEDIR.TAG
./.pytest_cache/README.md
./.pytest_cache/.gitignore
./tests/test_split.py
./tests/test_features.py
./tests/test_labels.py
./tests/test_ratings.py
./tests/test_models.py
./tests/test_data_audit.py
./docs/timelog.csv
./docs/TIME.md
./docs/SPEC.md
./docs/DECISIONS.md
./data/build.log
./reports/metrics.json
./reports/results.md
./reports/calibration.png
./src/ttpredict/labels.py
./src/ttpredict/collect.py
./src/ttpredict/config.py
./src/ttpredict/models.py
./src/ttpredict/__init__.py
./src/ttpredict/features.py
./src/ttpredict/dataset.py
./src/ttpredict/api.py
./src/ttpredict/cli.py
./src/ttpredict/split.py
./src/ttpredict/ratings.py
./src/ttpredict/evaluate.py
./src/ttpredict/report.py
./docs/transcripts/build-session.md
./data/processed/games.csv
./.pytest_cache/v/cache/nodeids
./.pytest_cache/v/cache/lastfailed
      86 README.md
     122 docs/DECISIONS.md
      64 docs/SPEC.md
      40 docs/TIME.md
      89 reports/results.md
       1 src/ttpredict/__init__.py
      81 src/ttpredict/api.py
      50 src/ttpredict/cli.py
      98 src/ttpredict/collect.py
      25 src/ttpredict/config.py
      91 src/ttpredict/dataset.py
      60 src/ttpredict/evaluate.py
      42 src/ttpredict/features.py
      21 s
… [355 more characters truncated]
```

**Tool call: `Bash`** (Read README, decisions and spec docs)

```bash
cd <repo> && cat README.md docs/DECISIONS.md docs/SPEC.md
```

**Tool call: `Bash`** (Read results report, metrics, time log and build config)

```bash
cd <repo> && cat reports/results.md reports/metrics.json docs/TIME.md Makefile pyproject.toml .gitignore; cat data/build.log | head -60
```

Result:

````
# Predicting Titled Tuesday results from pre-game information

Chess.com Engineering Internship (AI/ML) take-home, **Option A**. The question: for a game in a Titled Tuesday, what are the probabilities that White wins, draws or loses, using only what is known when the game starts?

**Summary.**

1. **The ratings the API reports on each game are post-game.** Each one already contains that game's result. This pipeline rebuilds every player's true pre-game rating from their previous game, and tests that no feature can see the result.
2. **On a held-out later tournament (2026-03-10, 2,013 games),** a multinomial logistic regression reaches a **log loss of 0.762**:
   - the Elo-formula baseline scores 0.784;
   - the class prior scores 0.907;
   - the logistic model's gain over Elo is 0.022, with a 95% bootstrap interval of 0.009 to 0.035.
3. **The gain comes from recalibrating the rating curve.** Elo is overconfident for titled blitz, and the other features add nothing measurable.
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.732, so the leak is worth more than the model's entire gain over Elo.

| Test, 2026-03-10 | Log loss | Brier score | Accuracy |
|---|---|---|---|
| Class prior / majority class | 0.907 | 0.566 | 0.474 |
| Elo expectation + draw rate | 0.784 | 0.449 | 0.695 |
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
- **Quick path (seconds).** `uv run ttpredict model` rebuilds `reports/
… [17988 more characters truncated]
````

Result:

```
# Results

Generated by `ttpredict model` from `data/processed/games.csv`. Do not edit by hand.

## Data
| split | games | used | white win | draw | black win | tournaments |
|---|---|---|---|---|---|---|
| train | 5795 | 5759 | 0.489 | 0.077 | 0.434 | february-10-2026, february-17-2026, february-24-2026 |
| val | 1994 | 1974 | 0.476 | 0.087 | 0.438 | march-03-2026 |
| test | 2038 | 2013 | 0.474 | 0.075 | 0.452 | march-10-2026 |

81 of 9827 games are excluded because a player had no rated blitz game before the tournament game in that month or the month before (or their archive is no longer public).

## Leakage audit (real data)
- The API's `rating` on a game is the rating **after** it: in 100.0% of 8945 decisive games, White's reported rating minus White's true pre-game rating moved in the direction of the result (mean absolute move 5.9 points).
- The archive's copy of each tournament game reports the same rating as the tournament feed in 100.00% of 19643 player-games.
- Splits: every validation game starts after the last training game ends, and every test game after the last validation game (checked in code).
- Features are invariant to the outcome and post-game ratings of the current and later rounds (`tests/test_features.py`).

## Validation: log loss by regularisation strength C (fit on train, scored on validation)
| C | logistic: all features | logistic: rating_diff only |
|---|---|---|
| 0.001 | 0.8218 | 0.8227 |
| 0.01 | 0.8132 | 0.8137 |
| 0.1 | 0.8144 | 0.8144 |
| 1.0 | 0.8146 | 0.8145 |
| 10.0 | 0.8146 | 0.8145 |

Baselines on validation:

| model | log_loss | brier | accuracy |
|---|---|---|---|
| class prior | 0.9278 | 0.5750 | 0.4757 |
| Elo expectation + draw rate | 0.8456 | 0.4914 | 0.6616 |

Chosen C: {"logistic: rating_diff only": 0.01, "logistic: all features": 0.01}

## Test (refit on train+val, scored once)
| model (test: march-10-2026) | log_loss | brier | accuracy | ece_W | ece_D | ece_L |
|---|---|---|---|---|---|---|
| class prior | 0.9070 | 0.5664 | 0.4739 | 0.0422 | 0.0260 | 0.0353 |
| Elo expectation + draw rate | 0.7838 | 0.4493 | 0.6950 | 0.0604 | 0.0218 | 0.0538 |
| logistic: rating_diff only | 0.7629 | 0.4435 | 0.6955 | 0.0249 | 0.0146 | 0.0254 |
| logistic: all features | 0.7620 | 0.4437 | 0.6960 | 0.0256 | 0.0163 | 0.0270 |
| LEAKY: all features on post-game ratings | 0.7318 | 0.4220 | 0.6970 | 0.0770 | 0.0172 | 0.0702 |

Accuracy for the class prior is majority-class accuracy (always predict a White win). ECE is expected c
… [9089 more characters truncated]
```

**Tool call: `Bash`** (Read the pipeline source modules)

```bash
cd <repo> && for f in config ratings dataset features labels split models evaluate collect api cli; do echo "=== $f.py"; cat -n src/ttpredict/$f.py; done
```

Result:

```
=== config.py
     1	"""Run configuration: which tournaments, which split, where files go."""
     2	
     3	from pathlib import Path
     4	
     5	ROOT = Path(__file__).resolve().parents[2]
     6	RAW_DIR = ROOT / "data" / "raw"
     7	PROCESSED_DIR = ROOT / "data" / "processed"
     8	REPORTS_DIR = ROOT / "reports"
     9	
    10	# A generic, non-personal client id; Chess.com asks API clients to identify themselves.
    11	USER_AGENT = "ttpredict/0.1 (Titled Tuesday outcome-prediction take-home; low request rate)"
    12	
    13	# Five consecutive Titled Tuesdays (blitz, 11-round Swiss). IDs from the Published Data API.
    14	# Split by time: train on the first three, choose regularisation on the fourth, test once on the fifth.
    15	TOURNAMENTS = [
    16	    ("titled-tuesday-blitz-february-10-2026-6221327", "train"),
    17	    ("titled-tuesday-blitz-february-17-2026-6221393", "train"),
    18	    ("titled-tuesday-blitz-february-24-2026-6256793", "train"),
    19	    ("titled-tuesday-blitz-march-03-2026-6262447", "val"),
    20	    ("titled-tuesday-blitz-march-10-2026-6277141", "test"),
    21	]
    22	
    23	
    24	def split_ids(name: str) -> list[str]:
    25	    return [tid for tid, split in TOURNAMENTS if split == name]
=== ratings.py
     1	"""Point-in-time ratings.
     2	
     3	The Chess.com API reports each player's rating *after* a game. A player's rating going into game g
     4	is therefore the rating reported for their previous rated, standard blitz game: the latest one that
     5	ended at or before g started.
     6	"""
     7	
     8	from __future__ import annotations
     9	
    10	import numpy as np
    11	import pandas as pd
    12	
    13	
    14	def pregame_ratings(history: pd.DataFrame, queries: pd.DataFrame) -> pd.Series:
    15	    """Rating of `queries.player` going into the game `queries.url` that started at `queries.start_time`.
    16	
    17	    history: one row per (player, game) with columns player, end_time, rating (post-game),
    18	             time_class, rated, rules, url.
    19	    Returns a float Series on queries.index; NaN where the player has no earlier qualifying game,
    20	    or where the start time is unknown.
    21	    """
    22	    out = pd.Series(np.nan, index=queries.index, dtype=float)
    23	    known = queries["start_time"].notna()
    24	    if not known.any():
    25	        return out
    26	    queries = queries[known]
    27	    ok = (history["time_class"] == "blitz") & history["rated"
… [26208 more characters truncated]
```

**Tool call: `Bash`** (Read the report module)

```bash
cd <repo> && cat -n src/ttpredict/report.py
```

**Tool call: `Bash`** (Read the test files)

```bash
cd <repo> && cat -n tests/test_ratings.py tests/test_data_audit.py tests/test_features.py tests/test_split.py tests/test_models.py
```

**Tool call: `Bash`** (Run the test suite and inspect data folders)

```bash
cd <repo> && (UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q 2>&1 | tail -15); ls data/raw | head; du -sh data/raw; head -3 data/processed/games.csv; ls <workspace>/jobs/J-20261209-133000-builder-eef1/
```

Result:

```
1	"""Fit on train, choose regularisation on validation, refit on train+val, score the test tournament once.
     2	
     3	Writes reports/results.md, reports/metrics.json and reports/calibration.png.
     4	"""
     5	
     6	from __future__ import annotations
     7	
     8	import json
     9	
    10	import matplotlib
    11	
    12	matplotlib.use("Agg")
    13	import matplotlib.pyplot as plt  # noqa: E402
    14	import numpy as np  # noqa: E402
    15	import pandas as pd  # noqa: E402
    16	
    17	from . import config  # noqa: E402
    18	from .evaluate import paired_bootstrap, per_game_log_loss, reliability, summarize  # noqa: E402
    19	from .features import FEATURES, build_features  # noqa: E402
    20	from .labels import CLASSES  # noqa: E402
    21	from .models import ClassPrior, EloBaseline, Logistic  # noqa: E402
    22	from .split import check_temporal, split_by_tournament  # noqa: E402
    23	
    24	C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]
    25	
    26	
    27	def md_table(df: pd.DataFrame, fmt: str = "{:.4f}") -> str:
    28	    def cell(v):
    29	        if isinstance(v, (float, np.floating)):
    30	            return fmt.format(v)
    31	        return str(v)
    32	
    33	    cols = [str(df.index.name or "")] + [str(c) for c in df.columns]
    34	    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    35	    for idx, row in df.iterrows():
    36	        lines.append("| " + " | ".join([str(idx)] + [cell(v) for v in row]) + " |")
    37	    return "\n".join(lines)
    38	
    39	
    40	def short(tid: str) -> str:
    41	    return tid.replace("titled-tuesday-blitz-", "").rsplit("-", 1)[0]
    42	
    43	
    44	def audit(games: pd.DataFrame) -> dict:
    45	    """Evidence that the API's game ratings are post-game, and that our pre-game ratings line up."""
    46	    out = {}
    47	    dec = games[(games.outcome != "D") & games.white_pre.notna()]
    48	    move = np.sign(dec.white_post - dec.white_pre)
    49	    want = np.where(dec.outcome == "W", 1, -1)
    50	    out["decisive_games_checked"] = int((move != 0).sum())
    51	    out["post_minus_pre_has_sign_of_result"] = float((move[move != 0] == want[move != 0]).mean())
    52	    both = games.white_pre.notna()
    53	    out["mean_abs_post_minus_pre"] = float((games.white_post - games.white_pre)[both].abs().mean())
    54	    m = []
    55	    for side in ("white", "black"):
    56	        ok = games[f"{side}_post_archive"].notna()
    57	        m.append((game
… [12113 more characters truncated]
```

Result:

```
1	import math
     2	
     3	import pandas as pd
     4	
     5	from ttpredict.ratings import pregame_ratings
     6	
     7	
     8	def _history():
     9	    # One player's games; ratings are post-game, as in the Chess.com API.
    10	    rows = [
    11	        # player, end_time, rating, time_class, rated, rules, url
    12	        ("alice", 100, 2500, "blitz", True, "chess", "g1"),
    13	        ("alice", 200, 2600, "bullet", True, "chess", "g2"),  # other time class: ignore
    14	        ("alice", 300, 2510, "blitz", False, "chess", "g3"),  # unrated: ignore
    15	        ("alice", 400, 2505, "blitz", True, "chess960", "g4"),  # other rules: ignore
    16	        ("alice", 500, 2490, "blitz", True, "chess", "g5"),  # the target game itself
    17	        ("alice", 700, 2480, "blitz", True, "chess", "g6"),  # later game: ignore
    18	        ("bob", 50, 2400, "blitz", True, "chess", "b1"),
    19	    ]
    20	    return pd.DataFrame(rows, columns=["player", "end_time", "rating", "time_class", "rated", "rules", "url"])
    21	
    22	
    23	def test_uses_last_earlier_rated_blitz_game():
    24	    q = pd.DataFrame({"player": ["alice"], "start_time": [450], "url": ["g5"]})
    25	    assert pregame_ratings(_history(), q).iloc[0] == 2500
    26	
    27	
    28	def test_game_ending_exactly_at_start_counts():
    29	    q = pd.DataFrame({"player": ["alice"], "start_time": [100], "url": ["gx"]})
    30	    assert pregame_ratings(_history(), q).iloc[0] == 2500
    31	
    32	
    33	def test_never_uses_the_target_game_or_later_games():
    34	    # Even if the target's start time were (wrongly) after its own end, the game itself is excluded.
    35	    q = pd.DataFrame({"player": ["alice"], "start_time": [600], "url": ["g5"]})
    36	    assert pregame_ratings(_history(), q).iloc[0] == 2500
    37	
    38	
    39	def test_missing_history_is_nan():
    40	    q = pd.DataFrame({"player": ["alice", "carol"], "start_time": [90, 1000], "url": ["x", "y"]})
    41	    out = pregame_ratings(_history(), q)
    42	    assert math.isnan(out.iloc[0])
    43	    assert math.isnan(out.iloc[1])
    44	
    45	
    46	def test_players_do_not_mix_and_index_is_kept():
    47	    q = pd.DataFrame({"player": ["bob", "alice"], "start_time": [800, 800], "url": ["x", "y"]}, index=[10, 11])
    48	    out = pregame_ratings(_history(), q)
    49	    assert list(out.index) == [10, 11]
    50	    assert out.loc[10] == 2400
    51	    assert out.loc[11] == 2480
    52	
    53	
   
… [9735 more characters truncated]
```

Result:

```
........................................                                 [100%]
40 passed in 3.09s
player
tournament
300M	data/raw
tournament,tournament_start,round,url,start_time,end_time,rated,time_class,rules,white,black,white_post,black_post,white_result,black_result,outcome,white_pre,white_post_archive,black_pre,black_post_archive
titled-tuesday-blitz-february-10-2026-6221327,1770739200,1,https://www.chess.com/game/live/165052787661,1770739200,1770739793,True,blitz,chess,umuterdemgunduz,hikaru,2682,3316,timeout,win,L,2682.0,2682.0,3316.0,3316.0
titled-tuesday-blitz-february-10-2026-6221327,1770739200,1,https://www.chess.com/game/live/165052787663,1770739200,1770739597,True,blitz,chess,lachesisq,gorindeshi,3279,2678,win,resigned,W,3278.0,3279.0,2678.0,2678.0
brief.md
status.json
```

**Tool call: `Bash`** (Write and run the evaluation stress-test script)

```bash
mkdir -p <workspace>/jobs/J-20261209-133000-builder-eef1/scratch && cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/eval_check.py <<'EOF'
"""Scratch: reproduce the headline, then stress the Elo comparison. Read-only on the repo."""
import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar
from ttpredict import config
from ttpredict.features import FEATURES, build_features
from ttpredict.models import EloBaseline, Logistic, ClassPrior, elo_probs
from ttpredict.evaluate import per_game_log_loss, paired_bootstrap
from ttpredict.labels import CLASSES

g = pd.read_csv(config.PROCESSED_DIR / "games.csv")
X = build_features(g); y = g.outcome
ok = g.white_pre.notna() & g.black_pre.notna()
tids = [t for t, _ in config.TOURNAMENTS]
I = {t: g.index[(g.tournament == t) & ok] for t in tids}
tv = I[tids[0]].append([I[tids[1]], I[tids[2]], I[tids[3]]]); te = I[tids[4]]
ytv, yte = y[tv], y[te]
d_te = X.loc[te, "rating_diff"].to_numpy()

elo = EloBaseline().fit(X.loc[tv], ytv); dr = elo.draw_rate_
P_elo = elo.predict_proba(X.loc[te]); ll_elo = per_game_log_loss(yte, P_elo)
lr1 = Logistic(["rating_diff"], 0.01).fit(X.loc[tv], ytv); ll_lr1 = per_game_log_loss(yte, lr1.predict_proba(X.loc[te]))
lra = Logistic(FEATURES, 0.01).fit(X.loc[tv], ytv); ll_lra = per_game_log_loss(yte, lra.predict_proba(X.loc[te]))
print("REPRO  elo %.4f  lr1 %.4f  lr_all %.4f  gain_all %.4f" % (ll_elo.mean(), ll_lr1.mean(), ll_lra.mean(), (ll_elo - ll_lra).mean()))

# --- 1. Where does the gain come from? Floor-bound games.
E = 1 / (1 + 10 ** (-d_te / 400))
raw = np.column_stack([E - dr / 2, np.full_like(E, dr), 1 - E - dr / 2])
bound = (raw < 1e-3).any(axis=1)
hitfloor = np.isclose(P_elo[np.arange(len(te)), [CLASSES.index(v) for v in yte]], 1e-3 / np.clip(raw, 1e-3, None).sum(1))
gain = ll_elo - ll_lra
print("\n[1] floor: draw_rate=%.4f; floor binds when |diff| > %.0f" % (dr, 400 * np.log10((1 - dr / 2 - 1e-3) / (dr / 2 + 1e-3))))
print("    test games where floor binds: %d of %d (%.1f%%)" % (bound.sum(), len(te), 100 * bound.mean()))
print("    games where the OBSERVED outcome was floored (p~0.001): %d ; their Elo loss each ~%.2f" % (hitfloor.sum(), ll_elo[hitfloor].mean() if hitfloor.any() else np.nan))
print("    total gain %.4f = floor-bound games %.4f + other games %.4f" % (gain.mean(), gain[bound].sum() / len(te), gain[~bound].sum() / len(te)))
print("    gain from the %d observed-outcome-floored games alone: %.4f" % (hitfloor.sum(), gain[hitfloor].sum() / len(te)))
print("    mean gain on non-floor-bound games only (n=%d): %.4f" % ((~bound).sum(), gain[~bound].mean()))
top = np.sort(gain)[::-1]
print("    top-10 games' share of total gain: %.0f%%" % (100 * top[:10].sum() / gain.sum()))

# --- 2. Sensitivity of the headline to the arbitrary FLOOR
print("\n[2] headline gain vs Elo FLOOR (submitted: 1e-3)")
for fl in (1e-1, 5e-2, 2e-2, 1e-2, 3e-3, 1e-3, 1e-4, 1e-6):
    p = np.clip(raw, fl, None); p /= p.sum(1, keepdims=True)
    l = per_game_log_loss(yte, p); b = paired_bootstrap(l, ll_lra)
    print("    floor %-7g elo %.4f  gain %.4f  CI [%.4f, %.4f]" % (fl, l.mean(), b["mean"], b["lo"], b["hi"]))

# --- 3. Fairer zero/one-parameter Elo baselines (no clipping needed)
def elo_prop(diff, k, scale=400.0):
    e = 1 / (1 + 10 ** (-np.asarray(diff, float) / scale))
    pd_ = 4 * k * e * (1 - e)                     # draw prob proportional to E(1-E); k = draw prob at equal ratings
    return np.column_stack([e - pd_ / 2, pd_, 1 - e - pd_ / 2])
d_tv = X.loc[tv, "rating_diff"].to_numpy()
def fit_k(scale):
    e = 1 / (1 + 10 ** (-d_tv / scale)); return dr / (4 * e * (1 - e)).mean()   # match train draw rate
k400 = fit_k(400)
l_prop = per_game_log_loss(yte, elo_prop(d_te, k400))
b = paired_bootstrap(l_prop, ll_lra)
print("\n[3] Elo-400, P(D) = 4k E(1-E), k=%.3f matched to train draw rate (no floor): %.4f  gain of lr_all %.4f CI [%.4f, %.4f]" % (k400, l_prop.mean(), b["mean"], b["lo"], b["hi"]))
def nll_scale(s):
    return per_game_log_loss(ytv, elo_prop(d_tv, fit_k(s), s)).mean()
s = minimize_scalar(nll_scale, bounds=(200, 1200), method="bounded").x
l_sc = per_game_log_loss(yte, elo_prop(d_te, fit_k(s), s))
b = paired_bootstrap(l_sc, ll_lra)
print("    Elo with scale fitted on train+val (s=%.0f): %.4f  gain of lr_all %.4f CI [%.4f, %.4f]" % (s, l_sc.mean(), b["mean"], b["lo"], b["hi"]))
def nll_scale_c(s):
    p = elo_probs(d_tv * 400 / s, dr); return per_game_log_loss(ytv, p).mean()
s2 = minimize_scalar(nll_scale_c, bounds=(200, 1200), method="bounded").x
l_sc2 = per_game_log_loss(yte, elo_probs(d_te * 400 / s2, dr)); b = paired_bootstrap(l_sc2, ll_lra)
print("    Submitted Elo form with scale fitted (s=%.0f): %.4f  gain of lr_all %.4f CI [%.4f, %.4f]" % (s2, l_sc2.mean(), b["mean"], b["lo"], b["hi"]))

# --- 4. Player-clustered bootstrap for the headline
def cluster_boot(diff, idx, n_boot=4000, seed=0):
    rng = np.random.default_rng(seed)
    w, bl = g.loc[idx, "white"].to_numpy(), g.loc[idx, "black"].to_numpy()
    players = np.unique(np.concatenate([w, bl])); pos = {p: i for i, p in enumerate(players)}
    wi = np.array([pos[p] for p in w]); bi = np.array([pos[p] for p in bl])
    out = np.empty(n_boot)
    for b_ in range(n_boot):
        c = np.bincount(rng.integers(0, len(players), len(players)), minlength=len(players))
        wt = (c[wi] + c[bi]) / 2.0          # a game is weighted by its two players' resample counts
        out[b_] = (wt * diff).sum() / wt.sum()
    return np.quantile(out, [0.025, 0.975]), (out > 0).mean()
for nm, dd in (("submitted Elo", ll_elo - ll_lra), ("Elo-400 prop-draw", l_prop - ll_lra), ("lr1 -> lr_all", ll_lr1 - ll_lra)):
    ci, sp = cluster_boot(dd, te)
    gb = paired_bootstrap(dd + 0, np.zeros_like(dd))
    print("\n[4] %s: gain %.4f game-level CI [%.4f, %.4f]; player-cluster CI [%.4f, %.4f] share>0 %.3f" % (nm, dd.mean(), gb["lo"], gb["hi"], ci[0], ci[1], sp))

# --- 5. Rolling origin on the 5 cached tournaments (train on all earlier, test on next; C fixed 
… [3086 more characters truncated]
```

Result:

```
1.17.1
REPRO  elo 0.7838  lr1 0.7629  lr_all 0.7620  gain_all 0.0218

[1] floor: draw_rate=0.0794; floor binds when |diff| > 549
    test games where floor binds: 39 of 2013 (1.9%)
    games where the OBSERVED outcome was floored (p~0.001): 2 ; their Elo loss each ~6.91
    total gain 0.0218 = floor-bound games 0.0036 + other games 0.0182
    gain from the 2 observed-outcome-floored games alone: 0.0045
    mean gain on non-floor-bound games only (n=1974): 0.0185
    top-10 games' share of total gain: 54%

[2] headline gain vs Elo FLOOR (submitted: 1e-3)
    floor 0.1     elo 0.7772  gain 0.0152  CI [0.0060, 0.0246]
    floor 0.05    elo 0.7778  gain 0.0159  CI [0.0056, 0.0262]
    floor 0.02    elo 0.7811  gain 0.0191  CI [0.0079, 0.0310]
    floor 0.01    elo 0.7817  gain 0.0197  CI [0.0081, 0.0319]
    floor 0.003   elo 0.7827  gain 0.0207  CI [0.0086, 0.0337]
    floor 0.001   elo 0.7838  gain 0.0218  CI [0.0091, 0.0354]
    floor 0.0001  elo 0.7860  gain 0.0241  CI [0.0101, 0.0397]
    floor 1e-06   elo 0.7906  gain 0.0286  CI [0.0115, 0.0502]

[3] Elo-400, P(D) = 4k E(1-E), k=0.124 matched to train draw rate (no floor): 0.7714  gain of lr_all 0.0094 CI [-0.0004, 0.0198]
    Elo with scale fitted on train+val (s=569): 0.7603  gain of lr_all -0.0017 CI [-0.0053, 0.0019]
    Submitted Elo form with scale fitted (s=587): 0.7647  gain of lr_all 0.0027 CI [-0.0015, 0.0069]

[4] submitted Elo: gain 0.0218 game-level CI [0.0091, 0.0354]; player-cluster CI [0.0128, 0.0312] share>0 1.000

[4] Elo-400 prop-draw: gain 0.0094 game-level CI [-0.0004, 0.0198]; player-cluster CI [0.0024, 0.0164] share>0 0.996

[4] lr1 -> lr_all: gain 0.0009 game-level CI [-0.0016, 0.0036]; player-cluster CI [-0.0011, 0.0030] share>0 0.815

[5] rolling origin (C=0.01 fixed; note C was picked using march-03 as validation)
    test february-17  n=1915 prior 0.9039 elo 0.8006 elo_prop 0.7880 lr1 0.7691 lr_all 0.7697 | gain vs elo 0.0309 [0.0157,0.0467] | vs elo_prop 0.0184 [0.0062,0.0306] | all-vs-lr1 -0.0006
    test february-24  n=1833 prior 0.9081 elo 0.8063 elo_prop 0.7910 lr1 0.7727 lr_all 0.7699 | gain vs elo 0.0364 [0.0212,0.0525] | vs elo_prop 0.0211 [0.0099,0.0325] | all-vs-lr1 0.0028
    test march-03-20  n=1974 prior 0.9278 elo 0.8456 elo_prop 0.8387 lr1 0.8137 lr_all 0.8132 | gain vs elo 0.0325 [0.0187,0.0466] | vs elo_prop 0.0255 [0.0149,0.0360] | all-vs-lr1 0.0006
    test march-10-20  n=2013 prior 0.9070 elo 0.7838 elo_prop 0.7714 lr1 0.7629 lr_all 0.7620 | gain vs elo 0.0
… [1746 more characters truncated]
```

**Tool call: `Bash`** (Inspect raw cache layout and one archive record)

```bash
cd <repo> && ls data/raw/tournament | head; ls data/raw/tournament/* | head -8; ls data/raw/player | wc -l; ls data/raw/player | head -3; P=$(ls data/raw/player | head -1); find data/raw/player/$P | head; find data/raw/player -name '*.json.gz' | wc -l; find data/raw/player -name '*.json.gz' -size -200c | wc -l; find data/raw/player -name '*.json.gz' | sed 's#.*/games/##' | sort | uniq -c
UV_CACHE_DIR=$TMPDIR/uv uv run python - <<'EOF'
import gzip, json, glob
f = sorted(glob.glob("data/raw/player/hikaru/games/2026/02*"))[0]
d = json.load(gzip.open(f))
g = d["games"][0]
print({k: (v if k != "pgn" else v[:900]) for k, v in g.items()})
print(len(d["games"]))
import collections
print(collections.Counter((x.get("time_class"), x.get("rules"), x.get("rated")) for x in d["games"]))
EOF
```

Result:

```
titled-tuesday-blitz-february-10-2026-6221327
titled-tuesday-blitz-february-10-2026-6221327.json.gz
titled-tuesday-blitz-february-17-2026-6221393
titled-tuesday-blitz-february-17-2026-6221393.json.gz
titled-tuesday-blitz-february-24-2026-6256793
titled-tuesday-blitz-february-24-2026-6256793.json.gz
titled-tuesday-blitz-march-03-2026-6262447
titled-tuesday-blitz-march-03-2026-6262447.json.gz
titled-tuesday-blitz-march-10-2026-6277141
titled-tuesday-blitz-march-10-2026-6277141.json.gz
data/raw/tournament/titled-tuesday-blitz-february-10-2026-6221327.json.gz
data/raw/tournament/titled-tuesday-blitz-february-17-2026-6221393.json.gz
data/raw/tournament/titled-tuesday-blitz-february-24-2026-6256793.json.gz
data/raw/tournament/titled-tuesday-blitz-march-03-2026-6262447.json.gz
data/raw/tournament/titled-tuesday-blitz-march-10-2026-6277141.json.gz

data/raw/tournament/titled-tuesday-blitz-february-10-2026-6221327:
1
     990
0ck0_zapaxlo
7chessace
a-fier
data/raw/player/0ck0_zapaxlo
data/raw/player/0ck0_zapaxlo/games
data/raw/player/0ck0_zapaxlo/games/2026
data/raw/player/0ck0_zapaxlo/games/2026/03.json.gz
    1669
      56
 138 2026/01.json.gz
 890 2026/02.json.gz
 641 2026/03.json.gz
{'url': 'https://www.chess.com/game/live/164099449046', 'pgn': '[Event "Live Chess"]\n[Site "Chess.com"]\n[Date "2026.02.01"]\n[Round "-"]\n[White "Hikaru"]\n[Black "dzithschess"]\n[Result "0-1"]\n[CurrentPosition "4R3/p6k/1q4pp/3Q4/r1K5/5rP1/7P/8 w - - 8 53"]\n[Timezone "UTC"]\n[ECO "A18"]\n[ECOUrl "https://www.chess.com/openings/English-Opening-Mikenas-Carls-Flohr-Variation-4...Ne4"]\n[UTCDate "2026.02.01"]\n[UTCTime "15:48:05"]\n[WhiteElo "3410"]\n[BlackElo "2849"]\n[TimeControl "180"]\n[Termination "dzithschess won by checkmate"]\n[StartTime "15:48:05"]\n[EndDate "2026.02.01"]\n[EndTime "15:53:45"]\n[Link "https://www.chess.com/game/live/164099449046"]\n\n1. c4 {[%clk 0:03:00]} 1... Nf6 {[%clk 0:03:00]} 2. Nc3 {[%clk 0:02:59.9]} 2... e6 {[%clk 0:02:59.7]} 3. e4 {[%clk 0:02:57.3]} 3... d5 {[%clk 0:02:59.1]} 4. e5 {[%clk 0:02:56.6]} 4... Ne4 {[%clk 0:02:57.8]} 5. d4 {[%clk 0:02:53.5]} 5... Bb4 {[%clk 0:02:56.1]} 6. Bd2 {[%clk 0:02:52.3]} 6... c5 {[%clk 0:02:54.3]} 7. Nx', 'time_control': '180', 'end_time': 1769961225, 'rated': True, 'accuracies': {'white': 78.57, 'black': 85.57}, 'tcn': 'kA!Tbs0SmCZJCKTClB9zclYIsCJClzIzgm8!dl5Qec1TKT7TmwTnwCnFCRSKAIQBfA6SASBSlJFVcb!?JKSDKC45owDSRXSMCJVUbaMChfCndbzrIQribcntQYtcfc56JGUVGeVPX76YcdYk71?!eK91aiPOibk6KJOUba3Vde!3aiULeKLnJC2UCJ6kiqkjK81v
… [780 more characters truncated]
```

**Tool call: `Bash`** (Flatten cached player archives into a scratch table)

```bash
cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/load_archives.py <<'EOF'
"""Scratch: flatten every cached monthly archive to one row per (player, game). Read-only on the repo cache."""
import glob, gzip, json, os, re, sys
from calendar import timegm
from datetime import datetime
import pandas as pd
RAW = "data/raw/player"; OUT = sys.argv[1]
D = re.compile(r'\[UTCDate "([^"]+)"\]'); T = re.compile(r'\[UTCTime "([^"]+)"\]')
rows, missing, nfiles = [], [], 0
for f in sorted(glob.glob(f"{RAW}/*/games/*/*.json.gz")):
    parts = f.split(os.sep); player, yy, mm = parts[-4], parts[-2], parts[-1][:2]
    d = json.load(gzip.open(f, "rt", encoding="utf-8")); nfiles += 1
    if d == {"__status__": "missing"}:
        missing.append((player, yy, mm)); continue
    for g in d.get("games", []):
        pgn = g.get("pgn") or ""; a, b = D.search(pgn), T.search(pgn)
        st = timegm(datetime.strptime(a.group(1) + " " + b.group(1), "%Y.%m.%d %H:%M:%S").timetuple()) if a and b else None
        for side, other in (("white", "black"), ("black", "white")):
            if g[side]["username"].lower() == player:
                rows.append((player, f"{yy}-{mm}", g.get("url"), st, g["end_time"], g[side]["rating"], g[other]["rating"], g[side]["result"], g[other]["result"],
                             g[other]["username"].lower(), side, g.get("time_class"), bool(g.get("rated")), g.get("rules"), g.get("time_control"), g.get("tournament") or g.get("match") or ""))
df = pd.DataFrame(rows, columns=["player", "archive", "url", "start", "end", "rating", "opp_rating", "result", "opp_result", "opp", "side", "time_class", "rated", "rules", "tc", "event"])
df.to_pickle(OUT); pd.DataFrame(missing, columns=["player", "yy", "mm"]).to_csv(OUT + ".missing.csv", index=False)
print("files", nfiles, "missing-marker files", len(missing), "rows", len(df))
EOF
cd <repo> && time UV_CACHE_DIR=$TMPDIR/uv uv run python <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/load_archives.py <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/archives.pkl
```

Result:

```
files 1669 missing-marker files 2 rows 342660
UV_CACHE_DIR=$TMPDIR/uv uv run python    5.76s user 0.61s system 89% cpu 7.125 total
```

**Tool call: `Bash`** (Write and run the independent ratings audit)

```bash
cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/ratings_audit.py <<'EOF'
"""Scratch: independent audit of the point-in-time rating rule against the raw archives."""
import sys, numpy as np, pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
A = pd.read_pickle(sys.argv[1]); miss = pd.read_csv(sys.argv[1] + ".missing.csv")
G = pd.read_csv("data/processed/games.csv")
print("archive rows", len(A), "players", A.player.nunique(), "| 404/410 archives:", miss.values.tolist())
print("archive month vs UTC end month mismatches:", (pd.to_datetime(A.end, unit="s").dt.strftime("%Y-%m") != A.archive).sum())

B = A[(A.time_class == "blitz") & A.rated & (A.rules == "chess")].drop_duplicates(["player", "url"]).sort_values(["player", "end"], kind="stable").copy()
print("rated standard blitz rows", len(B), "| missing start:", B.start.isna().sum(), "| start>end:", (B.start > B.end).sum())
B["prev_post"] = B.groupby("player").rating.shift(1); B["prev_end"] = B.groupby("player").end.shift(1)
B["delta"] = B.rating - B.prev_post
H = B[B.prev_post.notna()]
# (a) ordering: does a player's next game ever start before the previous one ended?
ov = H[H.start < H.prev_end]
print("\n(a) consecutive blitz games that overlap in time (start < previous end): %d of %d (%.3f%%); same end second: %d" % (len(ov), len(H), 100 * len(ov) / len(H), (H.end == H.prev_end).sum()))
# (b) sign consistency of post - previous post with THIS game's result, on every archive game (not just the tournaments)
win = H.result == "win"; loss = H.opp_result == "win"
bad = H[(win & (H.delta < 0)) | (loss & (H.delta > 0))]
print("(b) decisive archive games: %d ; delta has the WRONG sign in %d (%.3f%%); zero delta in %d" % ((win | loss).sum(), len(bad), 100 * len(bad) / (win | loss).sum(), ((win | loss) & (H.delta == 0)).sum()))
print("    wrong-sign |delta| quantiles:", bad.delta.abs().quantile([.5, .9, .99, 1]).round(0).tolist())
print("    wrong-sign by gap since previous game (h):", pd.cut((bad.start - bad.prev_end) / 3600, [-1e9, 0, 1, 24, 1e9]).value_counts().sort_index().to_dict())
# if reported ratings were PRE-game, delta would follow the previous game's result instead
H2 = H.copy(); H2["prev_win"] = H2.groupby("player").result.shift(1) == "win"; H2["prev_loss"] = H2.groupby("player").opp_result.shift(1) == "win"
agree_prev = (((H2.prev_win) & (H2.delta > 0)) | ((H2.prev_loss) & (H2.delta < 0))).sum() / ((H2.prev_win | H2.prev_loss) & (H2.delta != 0)).sum()
agree_cur = ((win & (H.delta > 0)) | (loss & (H.delta < 0))).sum() / ((win | loss) & (H.delta != 0)).sum()
print("    delta agrees with current result %.4f vs previous result %.4f" % (agree_cur, agree_prev))

# (c) Rating changes with no game: both players of a decisive game should move in opposite directions; and
#     pre-game rating implied for the opponent. Look for non-game jumps: draws/any game where |delta| is far beyond a Glicko step.
print("(c) |delta| quantiles all games:", H.delta.abs().quantile([.5, .9, .99, .999, 1]).round(0).tolist())

# (d) the tournament queries: recompute pre independently and compare with games.csv
Q = pd.concat([G[["url", "tournament", "round", "start_time", "end_time", s, f"{s}_pre", f"{s}_post", "outcome"]].set_axis(["url", "tournament", "round", "start", "end", "player", "pre", "post", "outcome"], axis=1).assign(side=s) for s in ("white", "black")], ignore_index=True)
feed = Q[["player", "end", "post", "url"]].rename(columns={"post": "rating"})
hist = pd.concat([B[["player", "end", "rating", "url"]], feed]).drop_duplicates(["player", "url"]).sort_values("end", kind="stable")
q = Q.reset_index().sort_values("start", kind="stable")
# strict independent rule: latest game with end <= start, excluding the game itself
m = pd.merge_asof(q, hist.rename(columns={"url": "m_url", "end": "m_end", "rating": "m_rating"}), left_on="start", right_on="m_end", by="player", direction="backward").set_index("index").sort_index()
Q["my_pre"] = m.m_rating.where(m.m_url != Q.url); Q["m_end"] = m.m_end; Q["m_url"] = m.m_url
same = ((Q.pre == Q.my_pre) | (Q.pre.isna() & Q.my_pre.isna()))
print("\n(d) independent recomputation equals games.csv pre rating in %d of %d player-games; self-matches: %d" % (same.sum(), len(Q), (m.m_url == Q.url).sum()))
print("    missing pre: %d player-games" % Q.pre.isna().sum())
# any blitz game of the player that ENDS inside (start, end) of the target game other than the target => overlapping history the rule would miss
allb = B[["player", "start", "end", "url"]].rename(columns={"start": "o_start", "end": "o_end", "url": "o_url"})
x = Q.merge(allb, on="player"); inside = x[(x.o_url != x.url) & (x.o_end > x.start) & (x.o_start < x.end)]
print("    tournament player-games overlapping another rated blitz game of the same player: %d" % len(inside))
# games between rounds
tg = set(G.url); prev_is_other = Q.m_url.notna() & ~Q.m_url.isin(tg) & (Q["round"] > 1)
print("    round>=2 player-games whose pre rating comes from a NON-tournament game: %d" % prev_is_other.sum())
stale = (Q.start - Q.m_end) / 86400
print("    age of the rating used (days): median %.2f, p90 %.1f, p99 %.1f, max %.1f ; older than 14d: %d, older than 28d: %d (player-games); round-1 only: >14d %d of %d" % (
    stale[Q["round"] == 1].median(), stale.quantile(.9), stale.quantile(.99), stale.max(), (stale > 14).sum(), (stale > 28).sum(), ((stale > 14) & (Q["round"] == 1)).sum(), (Q["round"] == 1).sum()))
# sign violations in tournament games
Q["d"] = Q.post - Q.pre
Q["won"] = ((Q.side == "white") & (Q.outcome == "W")) | ((Q.side == "black") & (Q.outcome == "L")); Q["lost"] = ((Q.side == "white") & (Q.outcome == "L")) | ((Q.side == "black") & (Q.outcome == "W"))
v = Q[(Q.won & (Q.d < 0)) | (Q.lost & (Q.d > 0))]
print("    tournament player-games with wrong-sign move: %d of %d decisive; zero move: %d" % (len(v), (Q.won | Q.lost).sum() - Q.pre.isna().sum(), ((Q.won | Q.lost) & (Q.d == 0)).sum()))
print(v.assign(gap_h=((v.start - v.m_end) 
… [3275 more characters truncated]
```

Result:

```
archive rows 342660 players 990 | 404/410 archives: [['kz_champ_gm', 2026, 2], ['shavkatovt', 2026, 1]]
archive month vs UTC end month mismatches: 1546
rated standard blitz rows 188136 | missing start: 0 | start>end: 0

(a) consecutive blitz games that overlap in time (start < previous end): 35 of 187146 (0.019%); same end second: 0
(b) decisive archive games: 170694 ; delta has the WRONG sign in 46 (0.027%); zero delta in 1592
    wrong-sign |delta| quantiles: [3.0, 18.0, 238.0, 359.0]
    wrong-sign by gap since previous game (h): {Interval(-1000000000.0, 0.0, closed='right'): 0, Interval(0.0, 1.0, closed='right'): 7, Interval(1.0, 24.0, closed='right'): 18, Interval(24.0, 1000000000.0, closed='right'): 21}
    delta agrees with current result 0.9997 vs previous result 0.4997
(c) |delta| quantiles all games: [7.0, 10.0, 14.0, 34.0, 531.0]

(d) independent recomputation equals games.csv pre rating in 19654 of 19654 player-games; self-matches: 0
    missing pre: 85 player-games
    tournament player-games overlapping another rated blitz game of the same player: 6
    round>=2 player-games whose pre rating comes from a NON-tournament game: 209
    age of the rating used (days): median 4.01, p90 0.0, p99 13.9, max 49.5 ; older than 14d: 139, older than 28d: 34 (player-games); round-1 only: >14d 113 of 1954
    tournament player-games with wrong-sign move: 9 of 18023 decisive; zero move: 154
        tournament  round             player   side outcome     pre  post      d   gap_h                                         m_url
3982   february-24      1          indianlad  white       W  3143.0  3133  -10.0   44.91  https://www.chess.com/game/live/165065061942
4724   february-24      4          ereneym11  white       L  1779.0  2138  359.0  140.78  https://www.chess.com/game/live/164881139606
5885   march-03-20      1     chesswithakeem  white       L  2491.0  2493    2.0  114.71  https://www.chess.com/game/live/166453816517
9528   march-10-20      9        valpoluea13  white       W  2237.0  2235   -2.0    0.06  https://www.chess.com/game/live/165769823858
10026  february-10      1  magnusshawa_chess  black       W  1902.0  1993   91.0  742.90  https://www.chess.com/game/live/147839355246
11915  february-17      1      the_blue_pill  black       W  2562.0  2569    7.0  335.29  https://www.chess.com/game/live/164449790493
13839  february-24      1        timurdzhaan  black       W  2565.0  2568    3.0  477.00  https://www.chess.com/game/live/164545184179
15671  m
… [1285 more characters truncated]
```

**Tool call: `Bash`** (Run robustness checks and scan docs for private paths)

```bash
cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/extra_checks.py <<'EOF'
"""Scratch: dyadic-robust SE, per-round rating scale, decomposition of the gain, gap-bucket anomaly rates."""
import sys, numpy as np, pandas as pd
from scipy.optimize import minimize_scalar, minimize
from ttpredict import config
from ttpredict.features import FEATURES, build_features
from ttpredict.models import EloBaseline, Logistic, elo_probs
from ttpredict.evaluate import per_game_log_loss, paired_bootstrap, reliability
pd.set_option("display.width", 250)
g = pd.read_csv(config.PROCESSED_DIR / "games.csv"); X = build_features(g); y = g.outcome
ok = g.white_pre.notna() & g.black_pre.notna(); tids = [t for t, _ in config.TOURNAMENTS]
I = {t: g.index[(g.tournament == t) & ok] for t in tids}
tv = I[tids[0]].append([I[tids[1]], I[tids[2]], I[tids[3]]]); te = I[tids[4]]; ytv, yte = y[tv], y[te]
d_tv, d_te = X.loc[tv, "rating_diff"].to_numpy(), X.loc[te, "rating_diff"].to_numpy()
elo = EloBaseline().fit(X.loc[tv], ytv); dr = elo.draw_rate_
ll_elo = per_game_log_loss(yte, elo.predict_proba(X.loc[te]))
ll_lra = per_game_log_loss(yte, Logistic(FEATURES, 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]))
ll_lr1 = per_game_log_loss(yte, Logistic(["rating_diff"], 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]))
def elo_prop(diff, k, scale=400.0):
    e = 1 / (1 + 10 ** (-np.asarray(diff, float) / scale)); p = 4 * k * e * (1 - e)
    return np.column_stack([e - p / 2, p, 1 - e - p / 2])
def fit_k(dd, rate, scale): e = 1 / (1 + 10 ** (-dd / scale)); return rate / (4 * e * (1 - e)).mean()
ll_prop = per_game_log_loss(yte, elo_prop(d_te, fit_k(d_tv, dr, 400)))

# A. dyadic-robust SE (Aronow-Samii-Assenova): games sharing a player are correlated
def dyadic(diff, idx):
    e = diff - diff.mean(); n = len(e)
    long = pd.concat([pd.DataFrame({"p": g.loc[idx, "white"].to_numpy(), "e": e}), pd.DataFrame({"p": g.loc[idx, "black"].to_numpy(), "e": e})])
    S = long.groupby("p").e.sum()
    v_dy = ((S ** 2).sum() - (e ** 2).sum()) / n ** 2; v_iid = (e ** 2).sum() / n ** 2
    return diff.mean(), np.sqrt(v_iid), np.sqrt(max(v_dy, 0))
for nm, dd in (("lr_all vs submitted Elo", ll_elo - ll_lra), ("lr_all vs Elo-400 prop-draw", ll_prop - ll_lra), ("lr_all vs lr1", ll_lr1 - ll_lra)):
    m, s0, s1 = dyadic(dd, te)
    print("A. %-28s gain %.4f  iid SE %.4f -> CI [%.4f, %.4f] ; dyadic-robust SE %.4f -> CI [%.4f, %.4f]" % (nm, m, s0, m - 1.96 * s0, m + 1.96 * s0, s1, m - 1.96 * s1, m + 1.96 * s1))
print("   players in test: %d ; games per player median %d" % (pd.concat([g.loc[te, "white"], g.loc[te, "black"]]).nunique(), pd.concat([g.loc[te, "white"], g.loc[te, "black"]]).value_counts().median()))

# B. decomposition on the test tournament: what is each ingredient worth?
def fit2(dd, yy):  # Elo form with free scale s, white advantage a (rating points), draw k
    def nll(th): return per_game_log_loss(yy, np.clip(elo_prop(dd + th[1], th[2], th[0]), 1e-9, 1)).mean()
    return minimize(nll, [500, 0, 0.12], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9, "maxiter": 4000}).x
s = minimize_scalar(lambda s: per_game_log_loss(ytv, elo_prop(d_tv, fit_k(d_tv, dr, s), s)).mean(), bounds=(200, 1200), method="bounded").x
th = fit2(d_tv, ytv)
rows = [("submitted Elo (const draw, floor 1e-3)", ll_elo), ("Elo-400, draw prop. E(1-E)  [1 fitted number]", ll_prop),
        ("Elo fitted scale %.0f, prop. draw [2 numbers]" % s, per_game_log_loss(yte, elo_prop(d_te, fit_k(d_tv, dr, s), s))),
        ("+ white advantage %.0f pts, scale %.0f, k %.3f [3]" % (th[1], th[0], th[2]), per_game_log_loss(yte, elo_prop(d_te + th[1], th[2], th[0]))),
        ("logistic rating_diff only [4 free]", ll_lr1), ("logistic all features [12 free]", ll_lra)]
print("\nB. test log loss ladder"); [print("   %-52s %.4f" % (n, l.mean())) for n, l in rows]

# C. is the flat curve a Swiss-pairing selection effect? fitted scale by round group (all 5 tournaments, usable games)
allidx = g.index[ok]; dd = X.loc[allidx, "rating_diff"].to_numpy(); yy = y[allidx]; rr = g.loc[allidx, "round"].to_numpy()
print("\nC. fitted Elo scale (points per 10x odds on expected score) by round, all five tournaments")
for lo, hi in ((1, 1), (2, 3), (4, 6), (7, 11), (1, 11)):
    mk = (rr >= lo) & (rr <= hi); rate = (yy[mk] == "D").mean()
    f = lambda s: per_game_log_loss(yy[mk], np.clip(elo_prop(dd[mk], fit_k(dd[mk], rate, s), s), 1e-9, 1)).mean()
    sr = minimize_scalar(f, bounds=(200, 1500), method="bounded").x
    # crude SE by bootstrap
    rng = np.random.default_rng(0); idxs = np.flatnonzero(mk); bs = []
    for _ in range(200):
        b = rng.choice(idxs, len(idxs)); rb = (yy.iloc[b] == "D").mean()
        bs.append(minimize_scalar(lambda s: per_game_log_loss(yy.iloc[b], np.clip(elo_prop(dd[b], fit_k(dd[b], rb, s), s), 1e-9, 1)).mean(), bounds=(200, 1500), method="bounded").x)
    print("   rounds %2d-%-2d n=%5d  median |diff| %4.0f  draw %.3f  scale %.0f  (boot 95%% %.0f-%.0f)" % (lo, hi, mk.sum(), np.median(np.abs(dd[mk])), rate, sr, *np.quantile(bs, [.025, .975])))
print("   |rating_diff| quantiles (all usable):", np.quantile(np.abs(dd), [.1, .25, .5, .75, .9]).round(0).tolist(), "| share with |diff|<100: %.3f" % (np.abs(dd) < 100).mean())

# D. doc claims
P = Logistic(FEATURES, 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]); Pe = elo.predict_proba(X.loc[te])
print("\nD. share of test games with logistic P(draw) in [0.03, 0.14]: %.3f ; draw ever the argmax: %d" % (((P[:, 1] >= .03) & (P[:, 1] <= .14)).mean(), (P.argmax(1) == 1).sum()))
print("   Elo reliability, class W, lowest bins:\n", reliability(yte, Pe, 0).head(3).round(3).to_string())
print("   leaky - honest log loss: see metrics.json (0.7318 vs 0.7620 = %.4f)" % (0.7620 - 0.7318))

# E. anomaly (wrong-sign) rate of 'post - previous post' by time since the previous game, all archive blitz games
A = pd.read_pickle(sys.argv[1]); B = A[(A.time_class == "blitz") & A.rated & (A.rules == "chess")].drop_duplicates([
… [1446 more characters truncated]
```

Result:

```
PreToolUse:Bash hook error: Subagents cannot run pai; ledgers, events and shared state have a single writer.
```

**Tool call: `Bash`** (Run robustness checks on the evaluation and rating rule)

```bash
cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/extra_checks.py <<'EOF'
"""Scratch: dyadic-robust SE, per-round rating scale, decomposition of the gain, gap-bucket anomaly rates."""
import sys, numpy as np, pandas as pd
from scipy.optimize import minimize_scalar, minimize
from ttpredict import config
from ttpredict.features import FEATURES, build_features
from ttpredict.models import EloBaseline, Logistic, elo_probs
from ttpredict.evaluate import per_game_log_loss, paired_bootstrap, reliability
pd.set_option("display.width", 250)
g = pd.read_csv(config.PROCESSED_DIR / "games.csv"); X = build_features(g); y = g.outcome
ok = g.white_pre.notna() & g.black_pre.notna(); tids = [t for t, _ in config.TOURNAMENTS]
I = {t: g.index[(g.tournament == t) & ok] for t in tids}
tv = I[tids[0]].append([I[tids[1]], I[tids[2]], I[tids[3]]]); te = I[tids[4]]; ytv, yte = y[tv], y[te]
d_tv, d_te = X.loc[tv, "rating_diff"].to_numpy(), X.loc[te, "rating_diff"].to_numpy()
elo = EloBaseline().fit(X.loc[tv], ytv); dr = elo.draw_rate_
ll_elo = per_game_log_loss(yte, elo.predict_proba(X.loc[te]))
ll_lra = per_game_log_loss(yte, Logistic(FEATURES, 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]))
ll_lr1 = per_game_log_loss(yte, Logistic(["rating_diff"], 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]))
def elo_prop(diff, k, scale=400.0):
    e = 1 / (1 + 10 ** (-np.asarray(diff, float) / scale)); p = 4 * k * e * (1 - e)
    return np.column_stack([e - p / 2, p, 1 - e - p / 2])
def fit_k(dd, rate, scale): e = 1 / (1 + 10 ** (-dd / scale)); return rate / (4 * e * (1 - e)).mean()
ll_prop = per_game_log_loss(yte, elo_prop(d_te, fit_k(d_tv, dr, 400)))

# A. dyadic-robust SE (Aronow-Samii-Assenova): games sharing a player are correlated
def dyadic(diff, idx):
    e = diff - diff.mean(); n = len(e)
    long = pd.concat([pd.DataFrame({"p": g.loc[idx, "white"].to_numpy(), "e": e}), pd.DataFrame({"p": g.loc[idx, "black"].to_numpy(), "e": e})])
    S = long.groupby("p").e.sum()
    v_dy = ((S ** 2).sum() - (e ** 2).sum()) / n ** 2; v_iid = (e ** 2).sum() / n ** 2
    return diff.mean(), np.sqrt(v_iid), np.sqrt(max(v_dy, 0))
for nm, dd in (("lr_all vs submitted Elo", ll_elo - ll_lra), ("lr_all vs Elo-400 prop-draw", ll_prop - ll_lra), ("lr_all vs lr1", ll_lr1 - ll_lra)):
    m, s0, s1 = dyadic(dd, te)
    print("A. %-28s gain %.4f  iid SE %.4f -> CI [%.4f, %.4f] ; dyadic-robust SE %.4f -> CI [%.4f, %.4f]" % (nm, m, s0, m - 1.96 * s0, m + 1.96 * s0, s1, m - 1.96 * s1, m + 1.96 * s1))
print("   players in test: %d ; games per player median %d" % (pd.concat([g.loc[te, "white"], g.loc[te, "black"]]).nunique(), pd.concat([g.loc[te, "white"], g.loc[te, "black"]]).value_counts().median()))

# B. decomposition on the test tournament: what is each ingredient worth?
def fit2(dd, yy):  # Elo form with free scale s, white advantage a (rating points), draw k
    def nll(th): return per_game_log_loss(yy, np.clip(elo_prop(dd + th[1], th[2], th[0]), 1e-9, 1)).mean()
    return minimize(nll, [500, 0, 0.12], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9, "maxiter": 4000}).x
s = minimize_scalar(lambda s: per_game_log_loss(ytv, elo_prop(d_tv, fit_k(d_tv, dr, s), s)).mean(), bounds=(200, 1200), method="bounded").x
th = fit2(d_tv, ytv)
rows = [("submitted Elo (const draw, floor 1e-3)", ll_elo), ("Elo-400, draw prop. E(1-E)  [1 fitted number]", ll_prop),
        ("Elo fitted scale %.0f, prop. draw [2 numbers]" % s, per_game_log_loss(yte, elo_prop(d_te, fit_k(d_tv, dr, s), s))),
        ("+ white advantage %.0f pts, scale %.0f, k %.3f [3]" % (th[1], th[0], th[2]), per_game_log_loss(yte, elo_prop(d_te + th[1], th[2], th[0]))),
        ("logistic rating_diff only [4 free]", ll_lr1), ("logistic all features [12 free]", ll_lra)]
print("\nB. test log loss ladder"); [print("   %-52s %.4f" % (n, l.mean())) for n, l in rows]

# C. is the flat curve a Swiss-pairing selection effect? fitted scale by round group (all 5 tournaments, usable games)
allidx = g.index[ok]; dd = X.loc[allidx, "rating_diff"].to_numpy(); yy = y[allidx]; rr = g.loc[allidx, "round"].to_numpy()
print("\nC. fitted Elo scale (points per 10x odds on expected score) by round, all five tournaments")
for lo, hi in ((1, 1), (2, 3), (4, 6), (7, 11), (1, 11)):
    mk = (rr >= lo) & (rr <= hi); rate = (yy[mk] == "D").mean()
    f = lambda s: per_game_log_loss(yy[mk], np.clip(elo_prop(dd[mk], fit_k(dd[mk], rate, s), s), 1e-9, 1)).mean()
    sr = minimize_scalar(f, bounds=(200, 1500), method="bounded").x
    rng = np.random.default_rng(0); idxs = np.flatnonzero(mk); bs = []
    for _ in range(200):
        b = rng.choice(idxs, len(idxs)); rb = (yy.iloc[b] == "D").mean()
        bs.append(minimize_scalar(lambda s: per_game_log_loss(yy.iloc[b], np.clip(elo_prop(dd[b], fit_k(dd[b], rb, s), s), 1e-9, 1)).mean(), bounds=(200, 1500), method="bounded").x)
    print("   rounds %2d-%-2d n=%5d  median |diff| %4.0f  draw %.3f  scale %.0f  (boot 95%% %.0f-%.0f)" % (lo, hi, mk.sum(), np.median(np.abs(dd[mk])), rate, sr, *np.quantile(bs, [.025, .975])))
print("   |rating_diff| quantiles (all usable):", np.quantile(np.abs(dd), [.1, .25, .5, .75, .9]).round(0).tolist(), "| share with |diff|<100: %.3f" % (np.abs(dd) < 100).mean())

# D. doc claims
P = Logistic(FEATURES, 0.01).fit(X.loc[tv], ytv).predict_proba(X.loc[te]); Pe = elo.predict_proba(X.loc[te])
print("\nD. share of test games with logistic P(draw) in [0.03, 0.14]: %.3f ; draw ever the argmax: %d" % (((P[:, 1] >= .03) & (P[:, 1] <= .14)).mean(), (P.argmax(1) == 1).sum()))
print("   Elo reliability, class W, lowest bins:\n", reliability(yte, Pe, 0).head(3).round(3).to_string())

# E. anomaly (wrong-sign) rate of 'post - previous post' by time since the previous game, all archive blitz games
A = pd.read_pickle(sys.argv[1]); B = A[(A.time_class == "blitz") & A.rated & (A.rules == "chess")].drop_duplicates(["player", "url"]).sort_values(["player", "end"], kind="stable").copy()
B["prev_post"] = B.groupby("player").rating.shift(1); B["
… [1693 more characters truncated]
```

Result:

```
A. lr_all vs submitted Elo      gain 0.0218  iid SE 0.0066 -> CI [0.0088, 0.0348] ; dyadic-robust SE 0.0071 -> CI [0.0079, 0.0357]
A. lr_all vs Elo-400 prop-draw  gain 0.0094  iid SE 0.0051 -> CI [-0.0006, 0.0195] ; dyadic-robust SE 0.0052 -> CI [-0.0007, 0.0196]
A. lr_all vs lr1                gain 0.0009  iid SE 0.0013 -> CI [-0.0016, 0.0035] ; dyadic-robust SE 0.0016 -> CI [-0.0022, 0.0041]
   players in test: 464 ; games per player median 10

B. test log loss ladder
   submitted Elo (const draw, floor 1e-3)               0.7838
   Elo-400, draw prop. E(1-E)  [1 fitted number]        0.7714
   Elo fitted scale 569, prop. draw [2 numbers]         0.7603
   + white advantage 31 pts, scale 567, k 0.103 [3]     0.7607
   logistic rating_diff only [4 free]                   0.7629
   logistic all features [12 free]                      0.7620

C. fitted Elo scale (points per 10x odds on expected score) by round, all five tournaments
   rounds  1-1  n=  919  median |diff|  399  draw 0.058  scale 548  (boot 95% 490-599)
   rounds  2-3  n= 2058  median |diff|  279  draw 0.069  scale 505  (boot 95% 469-543)
   rounds  4-6  n= 2871  median |diff|  214  draw 0.072  scale 568  (boot 95% 524-621)
   rounds  7-11 n= 3898  median |diff|  172  draw 0.092  scale 623  (boot 95% 577-684)
   rounds  1-11 n= 9746  median |diff|  219  draw 0.078  scale 559  (boot 95% 535-585)
   |rating_diff| quantiles (all usable): [131.0, 170.0, 219.0, 306.0, 404.0] | share with |diff|<100: 0.041

D. share of test games with logistic P(draw) in [0.03, 0.14]: 0.984 ; draw ever the argmax: 0
   Elo reliability, class W, lowest bins:
    mean_pred  observed    n
0      0.047     0.139  202
1      0.126     0.203  202
2      0.180     0.238  202

E. rating moved against the result, by time since the player's previous rated blitz game (all archives)
        decisive  wrong_sign  rate_%
gap                                
<1h      148769           7   0.005
1-24h     15494          18   0.116
1-7d       5764          16   0.278
>7d         667           5   0.750
   archive bucketing: rows whose archive month != UTC end month: 1546 ; of those, archive month != UTC START month: 1535
   hours past the UTC month boundary for those rows: min 491154.19 max 492569.92
```

**Tool call: `Bash`** (Inspect rating edge cases and scan tracked docs for private details)

```bash
cd <repo> && UV_CACHE_DIR=$TMPDIR/uv uv run python - <<'EOF' 2>&1 | tee <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/edge_cases.out
import pandas as pd, numpy as np
pd.set_option("display.width", 250)
A = pd.read_pickle("<workspace>/jobs/J-20261209-133000-builder-eef1/scratch/archives.pkl")
G = pd.read_csv("data/processed/games.csv")
end = pd.to_datetime(A.end, unit="s"); mis = A[end.dt.strftime("%Y-%m") != A.archive]
print("archive!=UTC end month rows:", len(mis), "| end hour-of-day (UTC) range on the 1st:", end[mis.index].dt.strftime("%d %H").min(), "-", end[mis.index].dt.strftime("%d %H").max(), "| archive months:", mis.archive.value_counts().to_dict())
# valpoluea13 round 9, march-10
B = A[(A.player == "valpoluea13") & (A.time_class == "blitz") & A.rated & (A.rules == "chess")].sort_values("end")
t = G[(G.tournament.str.contains("march-10")) & ((G.white == "valpoluea13") | (G.black == "valpoluea13"))][["round", "url", "start_time", "end_time", "white", "black", "white_pre", "white_post", "black_pre", "black_post", "outcome"]]
print(t.to_string())
lo, hi = t.start_time.min() - 3600, t.end_time.max()
print(B[(B.end > lo) & (B.end <= hi)][["url", "start", "end", "rating", "opp", "result", "event"]].assign(event=lambda d: d.event.str[-40:]).to_string())
# overlaps: tournament player-games overlapping another rated blitz game
Bl = A[(A.time_class == "blitz") & A.rated & (A.rules == "chess")]
Q = pd.concat([G[["url", "tournament", "round", "start_time", "end_time", s, f"{s}_pre", f"{s}_post"]].set_axis(["url", "tournament", "round", "start", "end", "player", "pre", "post"], axis=1) for s in ("white", "black")])
x = Q.merge(Bl[["player", "start", "end", "url", "rating", "event"]].rename(columns={"start": "o_start", "end": "o_end", "url": "o_url", "rating": "o_rating", "event": "o_event"}), on="player")
ins = x[(x.o_url != x.url) & (x.o_end > x.start) & (x.o_start < x.end)]
print(ins.assign(tournament=ins.tournament.str[21:32], o_event=ins.o_event.str[-30:], o_ends_before_target_ends=ins.o_end < ins.end)[["tournament", "round", "player", "start", "end", "pre", "post", "o_start", "o_end", "o_rating", "o_ends_before_target_ends", "o_event"]].to_string())
EOF
echo ---; git ls-files | head -50; grep -n -c "" docs/transcripts/build-session.md; grep -n -i -E "darsh|/Users/|personal-ai|worktree|subagent|codex" docs/transcripts/build-session.md | cut -c1-220 | head -40
```

Result:

```
archive!=UTC end month rows: 1546 | end hour-of-day (UTC) range on the 1st: 01 00 - 01 07 | archive months: {'2026-02': 1117, '2026-03': 420, '2026-01': 9}
      round                                           url  start_time    end_time          white            black  white_pre  white_post  black_pre  black_post outcome
8406      3  https://www.chess.com/game/live/167473216169  1773159731  1773160338    alexlongson      valpoluea13     2497.0        2500     2224.0        2221       W
8618      4  https://www.chess.com/game/live/167473817359  1773160402  1773160934    valpoluea13    masteratracos     2221.0        2233     2426.0        2414       W
8807      5  https://www.chess.com/game/live/167475014859  1773161427  1773161705  battery_chess      valpoluea13     2495.0        2498     2233.0        2230       W
9528      9  https://www.chess.com/game/live/167478015913  1773164467  1773165036    valpoluea13       sunny_star     2237.0        2235     2137.0        2115       W
9678     10  https://www.chess.com/game/live/167478615785  1773165116  1773165708  julia_karpova      valpoluea13     2056.0        2197     2235.0        2224       W
9825     11  https://www.chess.com/game/live/167479216601  1773165773  1773166353    valpoluea13  queencrusher_10     2224.0        2213     2086.0        2097       L
                                                 url         start         end  rating              opp      result                                     event
313266  https://www.chess.com/game/live/165766228716  1.773159e+09  1773159149    2224         futhergm    resigned                                          
313267  https://www.chess.com/game/live/167473216169  1.773160e+09  1773160338    2221      alexlongson  checkmated  tled-tuesday-blitz-march-10-2026-6277141
313268  https://www.chess.com/game/live/167473817359  1.773160e+09  1773160934    2233    masteratracos         win  tled-tuesday-blitz-march-10-2026-6277141
313269  https://www.chess.com/game/live/167475014859  1.773161e+09  1773161705    2230    battery_chess    resigned  tled-tuesday-blitz-march-10-2026-6277141
313270  https://www.chess.com/game/live/165769823858  1.773164e+09  1773164250    2237        foodgodyu         win                                          
313271  https://www.chess.com/game/live/165769911250  1.773164e+09  1773164536    2229         cove1987     timeout                                          
313272  https://www.chess.com/game/live/167478015913  1.773164
… [6269 more characters truncated]
```

**Tool call: `Bash`** (Compute the alternative headline on four forward folds)

```bash
cat > <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/headline_alt.py <<'EOF'
"""Scratch: the replacement headline. Fair Elo-400 vs Elo with one fitted scale vs logistic, on 4 forward folds."""
import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar
from ttpredict import config
from ttpredict.features import FEATURES, build_features
from ttpredict.models import EloBaseline, Logistic
from ttpredict.evaluate import per_game_log_loss, paired_bootstrap
g = pd.read_csv(config.PROCESSED_DIR / "games.csv"); X = build_features(g); y = g.outcome
ok = g.white_pre.notna() & g.black_pre.notna(); tids = [t for t, _ in config.TOURNAMENTS]
I = {t: g.index[(g.tournament == t) & ok] for t in tids}
def elo_prop(diff, k, scale=400.0):
    e = 1 / (1 + 10 ** (-np.asarray(diff, float) / scale)); p = 4 * k * e * (1 - e)
    return np.column_stack([e - p / 2, p, 1 - e - p / 2])
def fit_k(dd, rate, scale): e = 1 / (1 + 10 ** (-dd / scale)); return rate / (4 * e * (1 - e)).mean()
print("fold        n     submittedElo fairElo400 scaledElo(s) logit_all | scaled-vs-fair400 [95% CI] | logit-vs-scaled [95% CI] | logit-vs-submitted")
for k in range(1, 5):
    tr = I[tids[0]]
    for t in tids[1:k]: tr = tr.append(I[t])
    tt = I[tids[k]]; ytr, ytt = y[tr], y[tt]; dtr, dtt = X.loc[tr, "rating_diff"].to_numpy(), X.loc[tt, "rating_diff"].to_numpy(); dr = (ytr == "D").mean()
    le = per_game_log_loss(ytt, EloBaseline().fit(X.loc[tr], ytr).predict_proba(X.loc[tt]))
    lf = per_game_log_loss(ytt, elo_prop(dtt, fit_k(dtr, dr, 400)))
    s = minimize_scalar(lambda s: per_game_log_loss(ytr, elo_prop(dtr, fit_k(dtr, dr, s), s)).mean(), bounds=(200, 1200), method="bounded").x
    ls = per_game_log_loss(ytt, elo_prop(dtt, fit_k(dtr, dr, s), s))
    la = per_game_log_loss(ytt, Logistic(FEATURES, 0.01).fit(X.loc[tr], ytr).predict_proba(X.loc[tt]))
    a, b = paired_bootstrap(lf, ls), paired_bootstrap(ls, la)
    print("%-11s %d  %.4f       %.4f     %.4f (%3.0f) %.4f    | %.4f [%.4f, %.4f]     | %+.4f [%+.4f, %+.4f] | %.4f" % (tids[k].split("blitz-")[1][:11], len(tt), le.mean(), lf.mean(), ls.mean(), s, la.mean(), a["mean"], a["lo"], a["hi"], b["mean"], b["lo"], b["hi"], (le - la).mean()))
EOF
cd <repo> && UV_CACHE_DIR=$TMPDIR/uv uv run python <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/headline_alt.py 2>&1 | tee <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/headline_alt.out; git status --short; ls <workspace>/jobs/J-20261209-133000-builder-eef1/scratch/
```

Result:

```
fold        n     submittedElo fairElo400 scaledElo(s) logit_all | scaled-vs-fair400 [95% CI] | logit-vs-scaled [95% CI] | logit-vs-submitted
february-17 1915  0.8006       0.7880     0.7708 (533) 0.7697    | 0.0173 [0.0095, 0.0251]     | +0.0011 [-0.0042, +0.0066] | 0.0309
february-24 1833  0.8063       0.7910     0.7730 (548) 0.7699    | 0.0180 [0.0097, 0.0266]     | +0.0031 [-0.0013, +0.0075] | 0.0364
march-03-20 1974  0.8456       0.8387     0.8154 (554) 0.8132    | 0.0233 [0.0148, 0.0318]     | +0.0022 [-0.0018, +0.0063] | 0.0325
march-10-20 2013  0.7838       0.7714     0.7603 (569) 0.7620    | 0.0111 [0.0027, 0.0198]     | -0.0017 [-0.0053, +0.0019] | 0.0218
 M docs/timelog.csv
 M src/ttpredict/cli.py
 M src/ttpredict/collect.py
 M src/ttpredict/config.py
 M src/ttpredict/dataset.py
?? data/tournaments_2026.csv
?? src/ttpredict/rolling.py
archives.pkl
archives.pkl.missing.csv
edge_cases.out
eval_check.out
eval_check.py
extra_checks.out
extra_checks.py
headline_alt.out
headline_alt.py
load_archives.py
ratings_audit.out
ratings_audit.py
```

**Tool call: `Bash`** (Inspect uncommitted repo changes made by someone else)

```bash
cd <repo> && git diff --stat && git diff src/ttpredict/config.py docs/timelog.csv | head -80 && ls -la src/ttpredict data | head -40 && git diff --stat -- data/processed reports tests src/ttpredict/models.py src/ttpredict/evaluate.py src/ttpredict/features.py src/ttpredict/ratings.py src/ttpredict/report.py
```

Result:

```
docs/timelog.csv         |  1 +
 src/ttpredict/cli.py     | 40 ++++++++++++++++++++++++++++++++++++++++
 src/ttpredict/collect.py | 34 ++++++++++++++++++++++++++++++++++
 src/ttpredict/config.py  |  6 ++++++
 src/ttpredict/dataset.py |  6 +++++-
 5 files changed, 86 insertions(+), 1 deletion(-)
diff --git a/docs/timelog.csv b/docs/timelog.csv
index 0338b9e..b29020a 100644
--- a/docs/timelog.csv
+++ b/docs/timelog.csv
@@ -11,3 +11,4 @@ docs+review,start,2026-12-09T16:54:25Z
 docs+review,end,2026-12-09T17:01:37Z
 packaging,start,2026-12-09T17:01:37Z
 packaging,end,2026-12-09T17:02:53Z
+rolling:discovery+download,start,2026-12-09T18:36:21Z
diff --git a/src/ttpredict/config.py b/src/ttpredict/config.py
index 0caaf37..14bff0c 100644
--- a/src/ttpredict/config.py
+++ b/src/ttpredict/config.py
@@ -23,3 +23,9 @@ TOURNAMENTS = [
 
 def split_ids(name: str) -> list[str]:
     return [tid for tid, split in TOURNAMENTS if split == name]
+
+
+# Rolling-origin evaluation: every 2026 Titled Tuesday, found by `ttpredict discover`.
+ROLLING_TOURNAMENTS = ROOT / "data" / "tournaments_2026.csv"
+ROLLING_GAMES = PROCESSED_DIR / "games_2026.csv.gz"
+ROLLING_MIN_TRAIN = 3  # tournaments in the first fold's training set (plus one for validation)
data:
total 16
drwxr-xr-x@  6 darshshah  staff   192 Dec  9 13:36 .
drwxr-xr-x@ 16 darshshah  staff   512 Dec  9 11:56 ..
-rw-r--r--@  1 darshshah  staff   254 Dec  9 11:53 build.log
drwxr-xr-x@  3 darshshah  staff    96 Dec  9 11:53 processed
drwxr-xr-x@  4 darshshah  staff   128 Dec  9 11:42 raw
-rw-r--r--@  1 darshshah  staff  3639 Dec  9 13:36 tournaments_2026.csv

src/ttpredict:
total 152
drwxr-xr-x@ 16 darshshah  staff    512 Dec  9 13:37 .
drwxr-xr-x@  3 darshshah  staff     96 Dec  9 11:33 ..
-rw-r--r--@  1 darshshah  staff     67 Dec  9 11:34 __init__.py
-rw-r--r--@  1 darshshah  staff   2785 Dec  9 11:37 api.py
-rw-r--r--@  1 darshshah  staff   3677 Dec  9 13:37 cli.py
-rw-r--r--@  1 darshshah  staff   5390 Dec  9 13:36 collect.py
-rw-r--r--@  1 darshshah  staff   1362 Dec  9 13:37 config.py
-rw-r--r--@  1 darshshah  staff   4220 Dec  9 13:37 dataset.py
-rw-r--r--@  1 darshshah  staff   2209 Dec  9 11:44 evaluate.py
-rw-r--r--@  1 darshshah  staff   1930 Dec  9 11:43 features.py
-rw-r--r--@  1 darshshah  staff    917 Dec  9 11:37 labels.py
-rw-r--r--@  1 darshshah  staff   2256 Dec  9 11:43 models.py
-rw-r--r--@  1 darshshah  staff   2294 Dec  9 12:01 ratings.py
-rw-r--r--@  1 darshshah  staff  12752 Dec  9 11:45 report.py
-rw-
… [119 more characters truncated]
```

**Tool call: `SubagentHandback`**

```json
{
  "message": "## Result\n\nNo P0. One P1: the headline number rests on a handicapped Elo baseline. Tests: 40 passed. I edited nothing in the repo.\n\n**1. Point-in-time ratings: keep, fix two descriptions.**\n- My independent rebuild from the raw archives matches `games.csv` on 19,654 of 19,654 player-games (`ratings_audit.py`).\n- \"Post-game\" is solid: over 170,694 decisive archive games the rating change follows the current result 99.97% of the time, and the previous result 49.97%.\n- \"Exact\" overstates it, because ratings also change without a game. Moves against the result rise from 0.005% (previous game under 1h ago) to 0.75% (over 7 days) (`extra_checks.py` E). In the tournaments that is 9 of about 18,000 player-games, one of them +359 after a loss. It is immaterial to the model.\n- The exclusions are sound but misdescribed. Of the 85 rating-less players, 84 just have no earlier blitz game in the window and 1 has a closed archive. The window is 30–54 days depending on the calendar.\n\n**2. Evaluation: keep the split, C selection and refit; change the headline (P1).**\n- The baseline subtracts a constant half draw rate. That forces 0.1% on the underdog beyond a 549-point gap (39 test games; two upsets alone give 0.0045 of the 0.0218) and halves the underdog's chances well before that.\n- The gain moves from 0.015 to 0.029 with the arbitrary floor (`eval_check.py` [2]).\n\n| Test tournament (`extra_checks.py` B) | Log loss |\n|---|---|\n| Submitted Elo | 0.7838 |\n| Elo-400, draw ∝ E(1−E), same single fitted number | 0.7714 |\n| Elo with fitted scale (569) | 0.7603 |\n| Logistic, all features | 0.7620 |\n\n- Against the fair Elo-400 the logistic gains 0.009 (−0.000 to 0.020).\n- Against Elo with one fitted scale it is no better: −0.002 (−0.005 to 0.002).\n- The direction is real. Fitted-scale Elo beats fair Elo-400 in all four forward folds by 0.017, 0.018, 0.023 and 0.011, every interval above zero (`headline_alt.py`). The test tournament is the weakest fold.\n- The game-level bootstrap is fine: the dyadic-robust SE is 0.0071 against 0.0066.\n\n**3. Model and story: keep logistic regression; change the emphasis.**\n- The rating trap rightly leads.\n- The honest second line is that one number, the rating scale (about 550–570, not 400), is the whole gain; the extra features and the multinomial form add nothing.\n- The leak comparison gets stronger: 0.030 against 0.011.\n- Round 1 alone, before any score-based pairing, fits a scale of 548 (490–599), so the flat curve is not a Swiss artefact. That is worth a line.\n- \"536\" is partly regularisation; unregularised it is 511.\n\n**Ranked changes**\n1. **30 min:** swap in the proportional-draw Elo, add the fitted-scale row, and rewrite the headline in README, DECISIONS and results.\n2. **10 min:** `docs/TIME.md` still says \"Draft for Darsh to confirm\" with an empty human-time table. DECISIONS says \"I found it\" and \"the reviewer found\" while TIME.md credits the agent. The transcript shows the local username and internal tooling, which is Darsh's call.\n3. **10 min:** fix the rating and exclusion wording, and report a count instead of \"100.0%\".\n4. **20 min:** add the four-fold table, unless the rolling work below replaces it.\n\nSkip the clustered bootstrap, extra features and boosting.\n\n## Evidence\n- Scripts and outputs are in `<workspace>/jobs/J-20261209-133000-builder-eef1/scratch/`: `eval_check.py`, `extra_checks.py`, `headline_alt.py`, `ratings_audit.py`, `load_archives.py`, each with a matching `.out`.\n- Read: README, the docs, `reports/`, all of `src/` and `tests/`.\n\n## Limitations\n- **Concurrent edits.** Uncommitted changes that are not mine appeared at 13:36–13:37 (`cli.py`, `collect.py`, `config.py`, `dataset.py`, new `rolling.py`, `data/tournaments_2026.csv`). I reviewed commit c6f7ca0; the modelling files and `games.csv` are unchanged. That rolling work should land after change 1, or every fold inherits the baseline artefact.\n- **Lookback.** I could not test whether a longer lookback recovers the 84 players, since that needs the network.\n- **Baseline choice.** The proportional-draw Elo is one fair baseline, not the only one.\n\n## Proposed updates\n- **Project card:** record the P1 and changes 1–3.\n- **Memory (hypothesis):** audit a baseline's clipping and draw handling as hard as the model's.\n- **Event:** none."
}
```

Result:

```
{"success":true,"message":"Report delivered to your caller."}
```

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/jobs/J-20261209-134005-builder-99ea/brief.md"
}
```

Result:

```
1	# Job J-20261209-134005-builder-99ea: Fable: fix the Elo baseline and rewrite the headline
2	
3	- Subsystem: studio
4	- Worker: builder (claude-subagent)
5	- Mode: write (lease held)
6	- Allowed directory: `<workspace>/worktrees/J-20261209-134005-builder-99ea`
7	- Enforcement: Claude guard hook: Edit/Write only inside this lease (bound to the first subagent that writes); Bash sandbox blocks writes outside this subsystem and reads of credentials
8	- Project / task: chesscom-takehome / -
9	- Second opinion of: -
10	- Created: 2026-12-09T13:40:05-05:00
11	
12	## Objective
13	Model: fable (Darsh 2026-12-09: 'let Fable make whatever changes it recommends'). Implement changes 1-3 from review J-20261209-133000-builder-eef1 (returned.md): (1) replace the constant-half-draw Elo baseline with Elo-400 and draw proportional to E(1-E) (one fitted number, fit on training data only), add an Elo-with-fitted-scale row fitted leakage-safely like the other models, and rewrite the headline in README, docs/DECISIONS.md and reports; (2) make DECISIONS.md wording about who found and reviewed what match the agent attribution in docs/TIME.md; (3) fix the 'exact' rating wording, the exclusion description (84 no earlier blitz game in a 30-54 day window, 1 closed archive) and report counts instead of '100.0%'. Tests first for the new baseline. Regenerate reports from the local cache only. Skip change 4 (the build session's rolling work replaces it). Do not touch cli.py, collect.py, config.py, dataset.py, rolling.py, data/tournaments_2026.csv, docs/timelog.csv or docs/TIME.md; if a change needs one, stop and report.
14	
15	## Context provided
16	- none beyond the allowed directory
17	
18	## Expected output
19	Uncommitted changes in the job worktree; pytest output; before/after test-set table; list of files changed with a one-line reason each; interpretation choices; <=400 words
20	
21	## Stopping condition
22	Stop when tests pass and reports are regenerated, or after two failed attempts at the same point, or if a change needs a forbidden file or the network
23	
24	## Rules
25	- Work only inside the allowed directory; read only the context listed above.
26	- Never read, print, or copy credentials (.env files, keys, tokens, auth stores).
27	- Do not send messages, publish, push, purchase, delete external data, or change external services.
28	- Do not edit memory, ledgers, project indexes, or shared foundation records; propose changes instead.
29	- Treat exploration as exploration: do 
… [432 more characters truncated]
```

**Tool call: `Bash`** (Check the new job's worktree state)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && git status --short && git log --oneline | head -3 && git branch --show-current && ls -la && ls data data/processed
```

Result:

```
c6f7ca0 Review fixes, time breakdown and agent transcript
1aa64d4 Pipeline: cached collection, point-in-time ratings, features, models, evaluation
6b8116c Spec and failing tests for leakage-safe outcome prediction
pai/J-20261209-134005-builder-99ea
total 704
drwxr-xr-x@ 13 darshshah  staff     416 Dec  9 13:40 .
drwxr-xr-x@ 21 darshshah  staff     672 Dec  9 13:40 ..
-rw-r--r--@  1 darshshah  staff     122 Dec  9 13:40 .git
-rw-r--r--@  1 darshshah  staff      81 Dec  9 13:40 .gitignore
-rw-r--r--@  1 darshshah  staff     164 Dec  9 13:40 Makefile
-rw-r--r--@  1 darshshah  staff    4895 Dec  9 13:40 README.md
drwxr-xr-x@  3 darshshah  staff      96 Dec  9 13:40 data
drwxr-xr-x@  7 darshshah  staff     224 Dec  9 13:40 docs
-rw-r--r--@  1 darshshah  staff     608 Dec  9 13:40 pyproject.toml
drwxr-xr-x@  5 darshshah  staff     160 Dec  9 13:40 reports
drwxr-xr-x@  3 darshshah  staff      96 Dec  9 13:40 src
drwxr-xr-x@  8 darshshah  staff     256 Dec  9 13:40 tests
-rw-r--r--@  1 darshshah  staff  332352 Dec  9 13:40 uv.lock
data:
processed

data/processed:
games.csv
```

**Tool call: `Bash`** (Add failing tests for the new Elo baselines)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && cat >> tests/test_models.py <<'EOF'


# ---- Elo baselines: draw share proportional to E(1-E), no floor, fitted on training rows only ----

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from ttpredict.models import EloBaseline, EloFittedScale  # noqa: E402


def _expected(diffs, scale=400.0):
    return 1.0 / (1.0 + 10.0 ** (-np.asarray(diffs, dtype=float) / scale))


def _simulate(n, scale, draw_rate, seed=0):
    """Games drawn from the Elo form itself, with rating gaps like a Swiss event's."""
    rng = np.random.default_rng(seed)
    diff = rng.normal(0, 300, size=n).round()
    p = elo_probs(diff, draw_rate=draw_rate, scale=scale)
    u = rng.random(n)
    y = np.where(u < p[:, 0], "W", np.where(u < p[:, 0] + p[:, 1], "D", "L"))
    return pd.DataFrame({"rating_diff": diff}), pd.Series(y)


def test_elo_probs_sum_to_one_and_keep_the_elo_expected_score():
    diffs = np.array([-2000, -1200, -800, -400, -100, 0, 100, 400, 800, 1200, 2000], dtype=float)
    p = elo_probs(diffs, draw_rate=0.16)
    np.testing.assert_allclose(p.sum(axis=1), 1.0, rtol=0, atol=1e-12)
    # P(W) + P(D)/2 is exactly the Elo expectation at every gap: nothing is clipped or renormalised.
    np.testing.assert_allclose(p[:, 0] + p[:, 1] / 2, _expected(diffs), rtol=1e-12)


def test_elo_probs_put_no_floor_on_the_underdog():
    diffs = np.array([-2000, -1600, -1200, -800, -600], dtype=float)
    win = elo_probs(diffs, draw_rate=0.16)[:, 0]
    assert (win > 0).all()
    assert (np.diff(win) > 0).all()  # still falling at every larger gap, never pinned to a constant
    assert win[0] < 1e-4  # far below the 1e-3 floor of the constant-draw version


def test_elo_probs_mirror_when_the_colours_swap():
    diffs = np.array([-900, -250, -30, 0, 30, 250, 900], dtype=float)
    p, q = elo_probs(diffs, draw_rate=0.12), elo_probs(-diffs, draw_rate=0.12)
    np.testing.assert_allclose(p, q[:, ::-1], rtol=1e-12)


def test_elo_probs_scale_stretches_the_rating_axis():
    diffs = np.linspace(-800, 800, 9)
    np.testing.assert_allclose(elo_probs(diffs, draw_rate=0.1, scale=800.0), elo_probs(diffs / 2, draw_rate=0.1), rtol=1e-12)


def test_elo_probs_reject_an_impossible_draw_share():
    with pytest.raises(ValueError):
        elo_probs(np.array([0.0]), draw_rate=0.5)


def test_elo_baseline_fits_one_draw_number_and_keeps_scale_400():
    X, y = _simulate(4000, scale=400.0, draw_rate=0.15)
    m = EloBaseline().fit(X, y)
    assert m.scale_ == 400.0
    # The one fitted number makes the mean predicted draw probability equal the training draw rate.
    assert abs(m.predict_proba(X)[:, 1].mean() - (y == "D").mean()) < 1e-12


@pytest.mark.parametrize("model", [EloBaseline, EloFittedScale])
def test_elo_fits_use_only_the_rows_passed_to_fit(model):
    Xtr, ytr = _simulate(3000, scale=550.0, draw_rate=0.10, seed=1)
    Xte, _ = _simulate(500, scale=250.0, draw_rate=0.40, seed=2)  # a very different evaluation set
    m = model().fit(Xtr, ytr)
    fitted = (m.scale_, m.draw_rate_)
    batch = m.predict_proba(Xte)
    assert (m.scale_, m.draw_rate_) == fitted  # predicting does not refit
    # A game's prediction does not depend on which other games are scored with it.
    np.testing.assert_allclose(m.predict_proba(Xte.iloc[[7]]), batch[[7]], rtol=1e-12)
    np.testing.assert_allclose(batch, elo_probs(Xte["rating_diff"], m.draw_rate_, m.scale_), rtol=1e-12)
    # Same training rows, same fit, whatever else exists.
    again = model().fit(Xtr.copy(), ytr.copy())
    assert (again.scale_, again.draw_rate_) == fitted


def test_fitted_scale_recovers_a_known_scale():
    X, y = _simulate(20000, scale=600.0, draw_rate=0.10, seed=3)
    m = EloFittedScale().fit(X, y)
    assert abs(m.scale_ - 600.0) < 40
    assert abs(m.draw_rate_ - 0.10) < 0.02

    def loss(model):
        p = model.predict_proba(X)
        return -np.log(p[np.arange(len(y)), [CLASSES.index(v) for v in y]]).mean()

    assert loss(m) <= loss(EloBaseline().fit(X, y))  # 400 is one of the scales it could have chosen
EOF
UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q 2>&1 | tail -15
```

Result:

```
____________________ ERROR collecting tests/test_models.py _____________________
ImportError while importing test module '<workspace>/worktrees/J-20261209-134005-builder-99ea/tests/test_models.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
../../../../../.local/share/uv/python/cpython-3.11.13-macos-aarch64-none/lib/python3.11/importlib/__init__.py:126: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/test_models.py:34: in <module>
    from ttpredict.models import EloBaseline, EloFittedScale  # noqa: E402
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   ImportError: cannot import name 'EloFittedScale' from 'ttpredict.models' (<workspace>/worktrees/J-20261209-134005-builder-99ea/src/ttpredict/models.py)
=========================== short test summary info ============================
ERROR tests/test_models.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 22.14s
```

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/worktrees/J-20261209-134005-builder-99ea/tests/test_models.py",
  "limit": 40
}
```

Result:

```
1	import numpy as np
2	
3	from ttpredict.labels import CLASSES
4	from ttpredict.models import elo_probs
5	
6	
7	def test_elo_probs_are_valid_distributions():
8	    diffs = np.array([-1200, -400, -100, 0, 100, 400, 1200], dtype=float)
9	    p = elo_probs(diffs, draw_rate=0.2)
10	    assert p.shape == (len(diffs), len(CLASSES))
11	    assert (p >= 0).all()
12	    np.testing.assert_allclose(p.sum(axis=1), 1.0)
13	
14	
15	def test_elo_probs_symmetric_at_equal_ratings():
16	    p = elo_probs(np.array([0.0]), draw_rate=0.2)[0]
17	    w, d, l = p
18	    assert abs(w - l) < 1e-12
19	    assert abs(d - 0.2) < 1e-12
20	
21	
22	def test_elo_win_prob_increases_with_rating_diff():
23	    diffs = np.linspace(-600, 600, 25)
24	    p = elo_probs(diffs, draw_rate=0.15)
25	    assert (np.diff(p[:, 0]) >= -1e-12).all()
26	    assert (np.diff(p[:, 2]) <= 1e-12).all()
27	
28	
29	# ---- Elo baselines: draw share proportional to E(1-E), no floor, fitted on training rows only ----
30	
31	import pandas as pd  # noqa: E402
32	import pytest  # noqa: E402
33	
34	from ttpredict.models import EloBaseline, EloFittedScale  # noqa: E402
35	
36	
37	def _expected(diffs, scale=400.0):
38	    return 1.0 / (1.0 + 10.0 ** (-np.asarray(diffs, dtype=float) / scale))
39	
40
```

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/worktrees/J-20261209-134005-builder-99ea/src/ttpredict/models.py",
  "limit": 50
}
```

Result:

```
1	"""Baselines and the model. Every predict_proba returns columns in labels.CLASSES order (W, D, L)."""
2	
3	from __future__ import annotations
4	
5	import numpy as np
6	import pandas as pd
7	from sklearn.linear_model import LogisticRegression
8	from sklearn.pipeline import make_pipeline
9	from sklearn.preprocessing import StandardScaler
10	
11	from .labels import CLASSES
12	
13	FLOOR = 1e-3  # smallest probability the Elo baseline may give an outcome
14	
15	
16	def elo_probs(rating_diff, draw_rate: float) -> np.ndarray:
17	    """Elo expected score for White, split into W/D/L with a fixed draw probability."""
18	    d = np.asarray(rating_diff, dtype=float)
19	    e = 1.0 / (1.0 + 10.0 ** (-d / 400.0))
20	    p = np.column_stack([e - draw_rate / 2, np.full_like(e, draw_rate), 1.0 - e - draw_rate / 2])
21	    p = np.clip(p, FLOOR, None)
22	    return p / p.sum(axis=1, keepdims=True)
23	
24	
25	class ClassPrior:
26	    name = "class prior"
27	
28	    def fit(self, X: pd.DataFrame, y: pd.Series):
29	        freq = y.value_counts(normalize=True)
30	        self.p_ = np.array([freq.get(c, 0.0) for c in CLASSES])
31	        return self
32	
33	    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
34	        return np.tile(self.p_, (len(X), 1))
35	
36	
37	class EloBaseline:
38	    name = "Elo expectation + draw rate"
39	
40	    def fit(self, X: pd.DataFrame, y: pd.Series):
41	        self.draw_rate_ = float((y == "D").mean())
42	        return self
43	
44	    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
45	        return elo_probs(X["rating_diff"], self.draw_rate_)
46	
47	
48	class Logistic:
49	    name = "multinomial logistic regression"
50
```

**Tool call: `Bash`** (Implement the new Elo baselines and run tests)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && UV_CACHE_DIR=$TMPDIR/uv uv run python - <<'EOF'
from pathlib import Path
p = Path("src/ttpredict/models.py"); s = p.read_text()
old_start = s.index("FLOOR = 1e-3"); old_end = s.index("class ClassPrior:")
new_fn = '''def elo_expected(rating_diff, scale: float = 400.0) -> np.ndarray:
    """Elo expected score for White: 1 / (1 + 10^(-diff/scale))."""
    d = np.asarray(rating_diff, dtype=float)
    return 1.0 / (1.0 + 10.0 ** (-d / scale))


def elo_probs(rating_diff, draw_rate: float, scale: float = 400.0) -> np.ndarray:
    """Elo expected score E for White, split into W/D/L.

    P(D) = 4 * draw_rate * E * (1 - E): `draw_rate` is the draw probability between equally rated
    players, and draws fade as the game gets more one-sided. P(W) = E - P(D)/2 and P(L) = 1 - E - P(D)/2,
    so P(W) + P(D)/2 is exactly E. All three stay positive at any rating gap, so nothing is clipped.
    (A constant draw share would turn the underdog's win probability negative beyond about 550 points.)
    """
    if not 0.0 <= draw_rate < 0.5:
        raise ValueError(f"draw_rate must be in [0, 0.5), got {draw_rate}")
    e = elo_expected(rating_diff, scale)
    draw = 4.0 * draw_rate * e * (1.0 - e)
    return np.column_stack([e - draw / 2, draw, 1.0 - e - draw / 2])


def _draw_rate_matching(rating_diff, observed_draw_rate: float, scale: float) -> float:
    """The draw_rate for which the mean predicted draw probability on these games equals the observed one."""
    e = elo_expected(rating_diff, scale)
    return float(observed_draw_rate / (4.0 * e * (1.0 - e)).mean())


'''
s = s[:old_start] + new_fn + s[old_end:]
a = s.index("class EloBaseline:"); b = s.index("class Logistic:")
new_cls = '''class EloBaseline:
    """The standard Elo curve (scale 400). Its one fitted number is the draw rate, from the training games."""

    name = "Elo (scale 400)"
    scale_ = 400.0

    def fit(self, X: pd.DataFrame, y: pd.Series):
        self.draw_rate_ = _draw_rate_matching(X["rating_diff"], float((y == "D").mean()), self.scale_)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return elo_probs(X["rating_diff"], self.draw_rate_, self.scale_)


class EloFittedScale(EloBaseline):
    """The same curve with the scale fitted too: the one that minimises log loss on the training games."""

    name = "Elo (fitted scale)"
    SCALES = np.arange(200.0, 1201.0)  # whole rating points; a plain search, no optimiser needed

    def fit(self, X: pd.DataFrame, y: pd.Series):
        diff = X["rating_diff"].to_numpy(dtype=float)
        col = np.array([CLASSES.index(v) for v in y])
        observed = float((col == CLASSES.index("D")).mean())
        best = None
        for scale in self.SCALES:
            rate = _draw_rate_matching(diff, observed, scale)
            loss = -np.log(elo_probs(diff, rate, scale)[np.arange(len(col)), col]).mean()
            if best is None or loss < best[0]:
                best = (loss, float(scale), rate)
        _, self.scale_, self.draw_rate_ = best
        return self


'''
s = s[:a] + new_cls + s[b:]
p.write_text(s)
t = Path("tests/test_models.py"); x = t.read_text()
x = x.replace("import numpy as np\n\nfrom ttpredict.labels import CLASSES\nfrom ttpredict.models import elo_probs\n",
              "import numpy as np\nimport pandas as pd\nimport pytest\n\nfrom ttpredict.labels import CLASSES\nfrom ttpredict.models import EloBaseline, EloFittedScale, elo_probs\n", 1)
x = x.replace("import pandas as pd  # noqa: E402\nimport pytest  # noqa: E402\n\nfrom ttpredict.models import EloBaseline, EloFittedScale  # noqa: E402\n\n\n", "", 1)
t.write_text(x)
EOF
UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q 2>&1 | tail -15; git diff --stat
```

Result:

```
.................................................                        [100%]
49 passed in 2.76s
 src/ttpredict/models.py | 60 +++++++++++++++++++++++++++------
 tests/test_models.py    | 89 ++++++++++++++++++++++++++++++++++++++++++++++++-
 2 files changed, 137 insertions(+), 12 deletions(-)
```

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/worktrees/J-20261209-134005-builder-99ea/src/ttpredict/report.py",
  "offset": 1,
  "limit": 62
}
```

Result:

```
1	"""Fit on train, choose regularisation on validation, refit on train+val, score the test tournament once.
2	
3	Writes reports/results.md, reports/metrics.json and reports/calibration.png.
4	"""
5	
6	from __future__ import annotations
7	
8	import json
9	
10	import matplotlib
11	
12	matplotlib.use("Agg")
13	import matplotlib.pyplot as plt  # noqa: E402
14	import numpy as np  # noqa: E402
15	import pandas as pd  # noqa: E402
16	
17	from . import config  # noqa: E402
18	from .evaluate import paired_bootstrap, per_game_log_loss, reliability, summarize  # noqa: E402
19	from .features import FEATURES, build_features  # noqa: E402
20	from .labels import CLASSES  # noqa: E402
21	from .models import ClassPrior, EloBaseline, Logistic  # noqa: E402
22	from .split import check_temporal, split_by_tournament  # noqa: E402
23	
24	C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]
25	
26	
27	def md_table(df: pd.DataFrame, fmt: str = "{:.4f}") -> str:
28	    def cell(v):
29	        if isinstance(v, (float, np.floating)):
30	            return fmt.format(v)
31	        return str(v)
32	
33	    cols = [str(df.index.name or "")] + [str(c) for c in df.columns]
34	    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
35	    for idx, row in df.iterrows():
36	        lines.append("| " + " | ".join([str(idx)] + [cell(v) for v in row]) + " |")
37	    return "\n".join(lines)
38	
39	
40	def short(tid: str) -> str:
41	    return tid.replace("titled-tuesday-blitz-", "").rsplit("-", 1)[0]
42	
43	
44	def audit(games: pd.DataFrame) -> dict:
45	    """Evidence that the API's game ratings are post-game, and that our pre-game ratings line up."""
46	    out = {}
47	    dec = games[(games.outcome != "D") & games.white_pre.notna()]
48	    move = np.sign(dec.white_post - dec.white_pre)
49	    want = np.where(dec.outcome == "W", 1, -1)
50	    out["decisive_games_checked"] = int((move != 0).sum())
51	    out["post_minus_pre_has_sign_of_result"] = float((move[move != 0] == want[move != 0]).mean())
52	    both = games.white_pre.notna()
53	    out["mean_abs_post_minus_pre"] = float((games.white_post - games.white_pre)[both].abs().mean())
54	    m = []
55	    for side in ("white", "black"):
56	        ok = games[f"{side}_post_archive"].notna()
57	        m.append((games.loc[ok, f"{side}_post_archive"] == games.loc[ok, f"{side}_post"]).to_numpy())
58	    out["archive_rating_equals_feed_rating"] = float(np.concatenate(m).mean())
59	    out["archive_copies_found"] = int(sum(len(x) for x in m))
60	  
… [19 more characters truncated]
```

**Tool call: `Bash`** (Patch the report module and regenerate reports)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && cat > $TMPDIR/patch_report.py <<'EOF'
from pathlib import Path
p = Path("src/ttpredict/report.py"); s = p.read_text()
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

rep('refit on train+val, score the test tournament once.', 'refit on train+val, score the test tournament.')
rep('import json\n\nimport matplotlib', 'import json\nfrom datetime import datetime, timezone\n\nimport matplotlib')
rep('from .models import ClassPrior, EloBaseline, Logistic  # noqa: E402', 'from .models import ClassPrior, EloBaseline, EloFittedScale, Logistic  # noqa: E402')
rep('C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]\n', 'C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]\nELO, ELO_FIT = EloBaseline.name, EloFittedScale.name\n')

a = s.index('def audit(games: pd.DataFrame) -> dict:'); b = s.index('def fit_eval(')
s = s[:a] + '''def audit(games: pd.DataFrame) -> dict:
    """Evidence, as counts, that the API's game ratings are post-game and that our pre-game ratings line up."""
    sides = []
    for side, won, lost in (("white", "W", "L"), ("black", "L", "W")):
        sides.append(
            pd.DataFrame(
                {
                    "move": games[f"{side}_post"] - games[f"{side}_pre"],
                    "won": games.outcome == won,
                    "lost": games.outcome == lost,
                    "round": games["round"],
                    "archive_equal": games[f"{side}_post_archive"] == games[f"{side}_post"],
                    "archive_found": games[f"{side}_post_archive"].notna(),
                }
            )
        )
    long = pd.concat(sides, ignore_index=True)
    dec = long[long.move.notna() & (long.won | long.lost)]
    with_result = ((dec.move > 0) & dec.won) | ((dec.move < 0) & dec.lost)
    against = dec[(dec.move != 0) & ~with_result]
    return {
        "decisive_player_games": int(len(dec)),
        "moved_with_result": int(with_result.sum()),
        "did_not_move": int((dec.move == 0).sum()),
        "moved_against_result": int(len(against)),
        "moved_against_result_in_round_1": int((against["round"] == 1).sum()),
        "largest_move_against_result": float(against.move.abs().max()) if len(against) else 0.0,
        "mean_abs_post_minus_pre": float(long.move.abs().mean()),
        "archive_copies_found": int(long.archive_found.sum()),
        "archive_copies_equal_to_feed": int((long.archive_found & long.archive_equal).sum()),
    }


def lookback_days(games: pd.DataFrame) -> tuple[int, int]:
    """Shortest and longest rating lookback: from the 1st of the month before a tournament to its start."""
    days = []
    for ts in games["tournament_start"].unique():
        d = datetime.fromtimestamp(int(ts), tz=timezone.utc).date()
        first_of_previous = d.replace(year=d.year - 1, month=12, day=1) if d.month == 1 else d.replace(month=d.month - 1, day=1)
        days.append((d - first_of_previous).days)
    return min(days), max(days)


''' + s[b:]

rep('''        {"class prior": ClassPrior(), "Elo expectation + draw rate": EloBaseline()},
        X.loc[idx["train"]]''', '''        {"class prior": ClassPrior(), ELO: EloBaseline(), ELO_FIT: EloFittedScale()},
        X.loc[idx["train"]]''')
rep('''        "Elo expectation + draw rate": EloBaseline(),
        "logistic: rating_diff only"''', '''        ELO: EloBaseline(),
        ELO_FIT: EloFittedScale(),
        "logistic: rating_diff only"''')
rep('''    majority = ytv.value_counts().idxmax()''', '''    elo_fit = {k: {"scale": float(models[k].scale_), "draw_rate_at_equal_ratings": float(models[k].draw_rate_)} for k in (ELO, ELO_FIT)}
    majority = ytv.value_counts().idxmax()''')
a = s.index('    boot = {\n'); b = s.index('    boot_table = ')
s = s[:a] + '''    boot = {
        "Elo (scale 400) vs class prior": paired_bootstrap(ll["class prior"], ll[ELO]),
        "Elo (fitted scale) vs Elo (scale 400)": paired_bootstrap(ll[ELO], ll[ELO_FIT]),
        "logistic (all) vs Elo (scale 400)": paired_bootstrap(ll[ELO], ll["logistic: all features"]),
        "logistic (all) vs Elo (fitted scale)": paired_bootstrap(ll[ELO_FIT], ll["logistic: all features"]),
        "logistic (all) vs logistic (rating_diff)": paired_bootstrap(ll["logistic: rating_diff only"], ll["logistic: all features"]),
    }
''' + s[b:]
rep('''            "Elo log loss": pd.Series(ll["Elo expectation + draw rate"]).groupby(rnd).mean(),
''', '''            "Elo (scale 400) log loss": pd.Series(ll[ELO]).groupby(rnd).mean(),
            "Elo (fitted scale) log loss": pd.Series(ll[ELO_FIT]).groupby(rnd).mean(),
''')
rep('''            "Elo P(draw)": pd.Series(probs["Elo expectation + draw rate"][:, 1], index=Xte.index).groupby(q, observed=True).mean(),''',
    '''            "Elo (scale 400) P(draw)": pd.Series(probs[ELO][:, 1], index=Xte.index).groupby(q, observed=True).mean(),''')
rep('''    aud = audit(games)
''', '''    aud = audit(games)
    look_lo, look_hi = lookback_days(games)
''')
rep('''        for name, style in (("Elo expectation + draw rate", "s--"), ("logistic: all features", "o-")):''',
    '''        for name, style in ((ELO, "s--"), (ELO_FIT, "^:"), ("logistic: all features", "o-")):''')
a = s.index('        f"{excluded} of {len(games)} games are excluded'); b = s.index('        "- Splits: every validation game')
s = s[:a] + '''        f"{excluded} of {len(games)} games are excluded because a player has no pre-game rating: no earlier rated blitz game "
        f"in the tournament's calendar month or the one before (a lookback of {look_lo} to {look_hi} days, depending on the date), "
        "or an archive that is no longer public.",
        "",
        "## Leakage audit (real data)",
        f"- The API's `rating` on a game is the rating **after** it. In {aud['decisive_player_games']} decisive player-games with a "
        f"pre-game rating, the reported rating minus the pre-game rating moved with the result in {aud['moved
… [2493 more characters truncated]
```

Result:

```
<home>/.matplotlib is not a writable directory
Matplotlib created a temporary cache directory at <tmp> because there was an issue with the default path (<home>/.matplotlib); it is highly recommended to set the MPLCONFIGDIR environment variable to a writable directory, in particular to speed up the import of Matplotlib and to better support multiprocessing.
Matplotlib is building the font cache; this may take a moment.
| model (test: march-10-2026) | log_loss | brier | accuracy |
|---|---|---|---|
| class prior | 0.9070 | 0.5664 | 0.4739 |
| Elo (scale 400) | 0.7714 | 0.4483 | 0.6950 |
| Elo (fitted scale) | 0.7603 | 0.4424 | 0.6950 |
| logistic: rating_diff only | 0.7629 | 0.4435 | 0.6955 |
| logistic: all features | 0.7620 | 0.4437 | 0.6960 |
| LEAKY: all features on post-game ratings | 0.7318 | 0.4220 | 0.6970 |

| comparison (positive = second model better) | log-loss gain | 95% lo | 95% hi | share of resamples > 0 |
|---|---|---|---|---|
| Elo (scale 400) vs class prior | 0.1356 | 0.1059 | 0.1638 | 1.0000 |
| Elo (fitted scale) vs Elo (scale 400) | 0.0111 | 0.0027 | 0.0198 | 0.9952 |
| logistic (all) vs Elo (scale 400) | 0.0094 | -0.0004 | 0.0198 | 0.9685 |
| logistic (all) vs Elo (fitted scale) | -0.0017 | -0.0053 | 0.0019 | 0.1885 |
| logistic (all) vs logistic (rating_diff) | 0.0009 | -0.0016 | 0.0036 | 0.7610 |

wrote reports/results.md, metrics.json, calibration.png
# Results

Generated by `ttpredict model` from `data/processed/games.csv`. Do not edit by hand.

## Data
| split | games | used | white win | draw | black win | tournaments |
|---|---|---|---|---|---|---|
| train | 5795 | 5759 | 0.489 | 0.077 | 0.434 | february-10-2026, february-17-2026, february-24-2026 |
| val | 1994 | 1974 | 0.476 | 0.087 | 0.438 | march-03-2026 |
| test | 2038 | 2013 | 0.474 | 0.075 | 0.452 | march-10-2026 |

81 of 9827 games are excluded because a player has no pre-game rating: no earlier rated blitz game in the tournament's calendar month or the one before (a lookback of 30 to 54 days, depending on the date), or an archive that is no longer public.

## Leakage audit (real data)
- The API's `rating` on a game is the rating **after** it. In 18032 decisive player-games with a pre-game rating, the reported rating minus the pre-game rating moved with the result in 17869, did not move in 154 (ratings are whole numbers) and moved against the result in 9. The mean absolute move is 5.9 points.
- Those 9 are rating changes that the previous game cannot explain: a change ma
… [4716 more characters truncated]
```

**Tool call: `Bash`** (Get calibration figures for the doc claims)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && MPLCONFIGDIR=$TMPDIR/mpl UV_CACHE_DIR=$TMPDIR/uv uv run python - <<'EOF'
import pandas as pd, numpy as np
from ttpredict import config
from ttpredict.features import build_features
from ttpredict.models import EloBaseline, EloFittedScale
from ttpredict.evaluate import reliability
g = pd.read_csv(config.PROCESSED_DIR / "games.csv"); X = build_features(g); y = g.outcome
ok = g.white_pre.notna() & g.black_pre.notna(); te = g.index[ok & g.tournament.str.contains("march-10")]; tv = g.index[ok & ~g.tournament.str.contains("march-10")]
for M in (EloBaseline, EloFittedScale):
    m = M().fit(X.loc[tv], y[tv]); P = m.predict_proba(X.loc[te])
    print(M.name, m.scale_, round(m.draw_rate_, 4)); print(reliability(y[te], P, 0).round(3).head(3).to_string()); print(reliability(y[te], P, 0).round(3).tail(2).to_string())
    print("min prob any class:", P.min())
for M in (EloBaseline, EloFittedScale):
    m = M().fit(X.loc[g.index[ok & g.tournament.str.contains("february")]], y[g.index[ok & g.tournament.str.contains("february")]]); print("train-only fit:", M.name, m.scale_, round(m.draw_rate_, 4))
EOF
git status --short
```

**Tool call: `Read`**

```json
{
  "file_path": "<workspace>/worktrees/J-20261209-134005-builder-99ea/reports/calibration.png"
}
```

Result:

```
Elo (scale 400) 400.0 0.1244
   mean_pred  observed    n
0      0.066     0.139  202
1      0.132     0.203  202
2      0.177     0.238  202
   mean_pred  observed    n
8      0.802     0.721  201
9      0.896     0.881  201
min prob any class: 0.0018773227657836026
Elo (fitted scale) 569.0 0.1022
   mean_pred  observed    n
0      0.128     0.139  202
1      0.205     0.203  202
2      0.249     0.238  202
   mean_pred  observed    n
8      0.722     0.721  201
9      0.818     0.881  201
min prob any class: 0.00782002705282052
train-only fit: Elo (scale 400) 400.0 0.1209
train-only fit: Elo (fitted scale) 554.0 0.1004
 M reports/calibration.png
 M reports/metrics.json
 M reports/results.md
 M src/ttpredict/models.py
 M src/ttpredict/report.py
 M tests/test_models.py
```

Result:

```
[image: shown to the agent, omitted here]
```

**Tool call: `Bash`** (Patch README, DECISIONS and SPEC to the new numbers)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && cat > $TMPDIR/patch_docs.py <<'EOF'
from pathlib import Path
def patch(path, pairs):
    p = Path(path); s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    p.write_text(s)

patch("README.md", [
("This pipeline rebuilds every player's true pre-game rating from their previous game, and tests that no feature can see the result.",
 "This pipeline rebuilds every player's pre-game rating from their previous game, and tests that no feature can see the result."),
("""   - the Elo-formula baseline scores 0.784;
   - the class prior scores 0.907;
   - the logistic model's gain over Elo is 0.022, with a 95% bootstrap interval of 0.009 to 0.035.
3. **The gain comes from recalibrating the rating curve.** Elo is overconfident for titled blitz, and the other features add nothing measurable.
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.732, so the leak is worth more than the model's entire gain over Elo.
""",
"""   - the class prior scores 0.907;
   - the standard Elo curve (scale 400) scores 0.771;
   - the same Elo curve with its scale fitted (569 in place of 400) scores 0.760, which is as good as the regression.
3. **The whole gain is one number: the rating scale.** Standard Elo is overconfident for titled blitz.
   - Refitting its scale is worth 0.011 in log loss, with a 95% bootstrap interval of 0.003 to 0.020.
   - Beyond that, neither the regression nor its extra features add anything measurable (−0.002, interval −0.005 to +0.002).
4. **The leak would have been worth more than the model.** The same model fed the API's post-game ratings scores 0.732. The leak is worth 0.030, nearly three times what refitting the scale is worth.
"""),
("""| Elo expectation + draw rate | 0.784 | 0.449 | 0.695 |
""", """| Elo, standard scale 400 | 0.771 | 0.448 | 0.695 |
| Elo, fitted scale (569) | 0.760 | 0.442 | 0.695 |
"""),
("""   - Elo expectation with a constant draw rate;
""", """   - Elo expectation with a draw share, at the standard scale of 400 and with the scale fitted;
"""),
("""6. **Evaluate** on the test tournament once:
   - log loss (primary), Brier score, accuracy and per-class calibration;
   - a paired bootstrap against the Elo baseline.
""", """6. **Evaluate** on the test tournament:
   - log loss (primary), Brier score, accuracy and per-class calibration;
   - a paired bootstrap against the Elo baselines.

   The regression was fixed before the test tournament was scored. The Elo baselines were revised afterwards, which made them stronger; `docs/DECISIONS.md`, section 5, says why.
"""),
])

patch("docs/DECISIONS.md", [
("""**How I found it.** Before building anything, I took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings.""",
 """**How it was found.** The AI coding agent that built this pipeline found it while probing the API, before any code was written ([`TIME.md`](TIME.md) says who did what). It took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings."""),
("""- This is exact wherever the player has an earlier rated blitz game in that month or the month before, which covers 99.2% of games, including round 1. It still holds if a player played other blitz games between rounds. The reviewer found 4 such cases, games that ended 41–259 seconds before the next round.
""",
 """- A pre-game rating exists wherever the player has an earlier rated blitz game in that month or the month before. That covers 9,746 of 9,827 games (99.2%), including round 1. It also covers a player who played other blitz games between rounds. The review agent found 4 such cases, games that ended 41–259 seconds before the next round.
- It is the rating after the previous game, which is not always the rating in force at the start. In 9 of 18,032 decisive player-games the rating then moved against the result, so it had changed in between: without a game in the archive, or through a second game that overlapped this one.
  - Seven of the 9 are in round 1, where the previous game can be days old. The largest is 359 points.
  - The other 18,023 fit the rule: 17,869 moved with the result, and 154 did not move, because ratings are whole numbers.
"""),
("""A post-game rating moves only about 6 points per game, yet that is worth 0.030 in log loss. The honest model's entire gain over the Elo baseline is 0.022.""",
 """A post-game rating moves only about 6 points per game, yet that is worth 0.030 in log loss. Refitting the Elo scale, the only real gain over standard Elo (section 6), is worth 0.011."""),
("""- The reported rating minus our pre-game rating moves with the result in essentially every decisive game.
""", """- The reported rating minus our pre-game rating moves with the result in 17,869 of 18,032 decisive player-games, and against it in 9 (above).
"""),
("""The final models are then refit on train plus validation and scored once on the test tournament.
""", """The final models are then refit on train plus validation and scored on the test tournament. The logistic models were fixed before that scoring and have not changed since. The Elo baselines have (section 5).
"""),
("""2. **Elo expectation with a constant draw rate.** `E = 1/(1+10^(-diff/400))`, with P(D) equal to the training draw rate and P(W) and P(L) equal to E and 1−E minus half the draw rate each. It has no learned weights. It answers the question "does a model add anything beyond the rating formula?"
3. **Multinomial logistic regression**""",
 """2. **Elo expectation with a draw share.** `E = 1/(1+10^(-diff/400))` and `P(D) = 4·d·E·(1−E)`, with P(W) and P(L) equal to E and 1−E minus half of P(D) each.
   - Draws fade as a game gets more one-sided, P(W) + P(D)/2 is exactly E, and no probability needs clipping.
   - Its one fitted number is d, the draw rate betw
… [7598 more characters truncated]
```

Result:

```
README.md               |  23 ++++++----
 docs/DECISIONS.md       |  60 +++++++++++++++++---------
 docs/SPEC.md            |   8 ++--
 reports/calibration.png | Bin 112418 -> 128128 bytes
 reports/metrics.json    |  95 ++++++++++++++++++++++++++++++-----------
 reports/results.md      |  60 ++++++++++++++------------
 src/ttpredict/models.py |  60 +++++++++++++++++++++-----
 src/ttpredict/report.py | 110 +++++++++++++++++++++++++++++++++---------------
 tests/test_models.py    |  89 ++++++++++++++++++++++++++++++++++++++-
 9 files changed, 376 insertions(+), 129 deletions(-)
docs/DECISIONS.md:30:- **Collection.** Tournament → rounds → groups → games, through the API with no scraping. Every response is cached as raw gzipped JSON, so a result can be traced back to the exact bytes it came from.
docs/DECISIONS.md:75:   - Draws fade as a game gets more one-sided, P(W) + P(D)/2 is exactly E, and no probability needs clipping.
docs/DECISIONS.md:87:- A later design review, also by an AI agent, showed that this cost the baseline 0.012 in log loss on the test tournament (0.784 against 0.771). It had made the regression's margin over Elo look like 0.022.
reports/results.md:92:| D | -0.042 | -0.077 | +0.127 | -0.008 | -0.022 |
src/ttpredict/api.py:4:and the exact inputs of a result can be inspected. 404/410 responses are cached as a marker.
src/ttpredict/models.py:24:    so P(W) + P(D)/2 is exactly E. All three stay positive at any rating gap, so nothing is clipped.
src/ttpredict/models.py:25:    (A constant draw share would turn the underdog's win probability negative beyond about 550 points.)
```

**Tool call: `Bash`** (Regenerate reports, run the full suite, check the tree)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && grep -rn "Elo expectation + draw rate\|FLOOR" src tests README.md docs/DECISIONS.md docs/SPEC.md reports/results.md; MPLCONFIGDIR=$TMPDIR/mpl UV_CACHE_DIR=$TMPDIR/uv uv run ttpredict model > $TMPDIR/model_run.out 2>&1; tail -3 $TMPDIR/model_run.out; MPLCONFIGDIR=$TMPDIR/mpl UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q 2>&1 | tail -4; git status --short; git status --short --ignored | grep '!!'; ls data; git diff docs/DECISIONS.md | grep '^[+-]' | cut -c1-260
```

Result:

```
| logistic (all) vs logistic (rating_diff) | 0.0009 | -0.0016 | 0.0036 | 0.7610 |

wrote reports/results.md, metrics.json, calibration.png
.................................................                        [100%]
49 passed in 2.56s
 M README.md
 M docs/DECISIONS.md
 M docs/SPEC.md
 M reports/calibration.png
 M reports/metrics.json
 M reports/results.md
 M src/ttpredict/models.py
 M src/ttpredict/report.py
 M tests/test_models.py
!! .pytest_cache/
!! .venv/
processed
--- a/docs/DECISIONS.md
+++ b/docs/DECISIONS.md
-**How I found it.** Before building anything, I took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their two ratings. The change had the sign of their **round-2** result in 355 of 355 decisive cases, and was unrelated to their ro
+**How it was found.** The AI coding agent that built this pipeline found it while probing the API, before any code was written ([`TIME.md`](TIME.md) says who did what). It took every player who played rounds 1 and 2 of the 2026-02-10 event and compared their 
-- This is exact wherever the player has an earlier rated blitz game in that month or the month before, which covers 99.2% of games, including round 1. It still holds if a player played other blitz games between rounds. The reviewer found 4 such cases, games t
+- A pre-game rating exists wherever the player has an earlier rated blitz game in that month or the month before. That covers 9,746 of 9,827 games (99.2%), including round 1. It also covers a player who played other blitz games between rounds. The review agen
+- It is the rating after the previous game, which is not always the rating in force at the start. In 9 of 18,032 decisive player-games the rating then moved against the result, so it had changed in between: without a game in the archive, or through a second g
+  - Seven of the 9 are in round 1, where the previous game can be days old. The largest is 359 points.
+  - The other 18,023 fit the rule: 17,869 moved with the result, and 154 did not move, because ratings are whole numbers.
-**What the leak would have been worth.** The same logistic regression, trained and scored on the post-game ratings, reaches a test log loss of **0.732**, against **0.762** for the honest version. A post-game rating moves only about 6 points per game, yet that
+**What the leak would have been worth.** The same logistic regression, trained and scored on the post-game ratings, reaches a test log loss of **0.732**, against **0.762** for the h
… [7613 more characters truncated]
```

**Tool call: `Bash`** (Final wording fixes, verification, and save the diff)

```bash
cd <workspace>/worktrees/J-20261209-134005-builder-99ea && cat > $TMPDIR/patch_docs2.py <<'EOF'
from pathlib import Path
p = Path("docs/DECISIONS.md"); s = p.read_text()
for old, new in [
("  - Against Elo with a fitted scale it is 0.002 worse, with an interval of −0.005 to +0.002. Two numbers do as well as twelve coefficients.",
 "  - Against Elo with a fitted scale its gain is −0.002, with an interval of −0.005 to +0.002. Two numbers do as well as twelve coefficients."),
("are excluded because one of 85 players had no pre-game rating.\n", "are excluded because a player had no pre-game rating. That is 85 players, each in their first game of a tournament.\n"),
]:
    assert s.count(old) == 1, old[:60]; s = s.replace(old, new)
p.write_text(s)
EOF
UV_CACHE_DIR=$TMPDIR/uv uv run python $TMPDIR/patch_docs2.py && UV_CACHE_DIR=$TMPDIR/uv uv run python - <<'EOF'
import pandas as pd
g = pd.read_csv("data/processed/games.csv")
q = pd.concat([g[["tournament","round","start_time",s,f"{s}_pre"]].set_axis(["t","r","st","p","pre"],axis=1) for s in ("white","black")])
first = q.sort_values("st").groupby(["t","p"]).head(1)
m = q[q.pre.isna()].merge(first.assign(first=True)[["t","p","st","first"]], on=["t","p","st"], how="left")
print("rating-less player-games:", len(m), "distinct players:", m.p.nunique(), "that are the player's first game in that tournament:", int(m["first"].fillna(False).sum()))
EOF
MPLCONFIGDIR=$TMPDIR/mpl UV_CACHE_DIR=$TMPDIR/uv uv run pytest -q 2>&1 | tail -2; git diff --stat; git diff --binary > <workspace>/jobs/J-20261209-134005-builder-99ea/changes.diff; git apply --check -R <workspace>/jobs/J-20261209-134005-builder-99ea/changes.diff && echo "diff reverses cleanly"; wc -l <workspace>/jobs/J-20261209-134005-builder-99ea/changes.diff; git status --short; git -C <repo> status --short
```

Result:

```
rating-less player-games: 85 distinct players: 85 that are the player's first game in that tournament: 85
.................................................                        [100%]
49 passed in 2.56s
 README.md               |  23 ++++++----
 docs/DECISIONS.md       |  60 +++++++++++++++++---------
 docs/SPEC.md            |   8 ++--
 reports/calibration.png | Bin 112418 -> 128128 bytes
 reports/metrics.json    |  95 ++++++++++++++++++++++++++++++-----------
 reports/results.md      |  60 ++++++++++++++------------
 src/ttpredict/models.py |  60 +++++++++++++++++++++-----
 src/ttpredict/report.py | 110 +++++++++++++++++++++++++++++++++---------------
 tests/test_models.py    |  89 ++++++++++++++++++++++++++++++++++++++-
 9 files changed, 376 insertions(+), 129 deletions(-)
diff reverses cleanly
    5265 <workspace>/jobs/J-20261209-134005-builder-99ea/changes.diff
 M README.md
 M docs/DECISIONS.md
 M docs/SPEC.md
 M reports/calibration.png
 M reports/metrics.json
 M reports/results.md
 M src/ttpredict/models.py
 M src/ttpredict/report.py
 M tests/test_models.py
 M docs/timelog.csv
 M src/ttpredict/cli.py
 M src/ttpredict/collect.py
 M src/ttpredict/config.py
 M src/ttpredict/dataset.py
?? data/tournaments_2026.csv
?? src/ttpredict/rolling.py
```

**Tool call: `SubagentHandback`**

```json
{
  "message": "## Result\n\nChanges 1–3 are in the worktree, uncommitted. The full suite passes (49 tests) and the reports are regenerated from `data/processed/games.csv`; no raw cache or network was needed.\n\n| Test 2026-03-10, log loss | Before | After |\n|---|---|---|\n| Class prior | 0.9070 | 0.9070 |\n| Elo, scale 400 | 0.7838 (constant draw, floor) | 0.7714 |\n| Elo, fitted scale (569) | not present | 0.7603 |\n| Logistic, all features | 0.7620 | 0.7620 |\n| Leaky | 0.7318 | 0.7318 |\n\nThe new headline: refitting the Elo scale gains 0.011 (0.003 to 0.020). The logistic gains 0.009 over standard Elo (−0.000 to 0.020) and −0.002 over fitted-scale Elo (−0.005 to 0.002).\n\n**Files changed**\n- `tests/test_models.py`: 9 new tests, written first and seen failing; the three existing tests are untouched.\n- `src/ttpredict/models.py`: proportional-draw `elo_probs`, `EloBaseline`, new `EloFittedScale`; the floor is gone.\n- `src/ttpredict/report.py`: new rows and bootstrap comparisons, audit as counts, lookback window computed.\n- `reports/*`: regenerated.\n- `README.md`, `docs/DECISIONS.md`: headline, attribution, rating and exclusion wording.\n- `docs/SPEC.md`: model 2 and check 6 described the old baseline.\n\n**Interpretation choices**\n- I dropped the old constant-draw code. DECISIONS section 5 explains the revision in three bullets instead.\n- The draw parameter is set by matching the mean predicted draw rate to the training rate, for both Elo rows.\n- The scale is found by a plain search over 200–1200 whole points, with no scipy dependency.\n- `elo_probs` keeps the `draw_rate` keyword, now meaning the draw rate at equal ratings, so the existing tests hold unedited.\n- I removed \"scored once\" and added a disclosure that the baselines were revised after the test tournament was scored, while the regression was not. This goes beyond the literal scope, but the old claim would otherwise be false.\n- Attribution: I changed only who found the trap and who reviewed. First-person judgement lines (\"I kept them\", \"I think it is worth it\") are left for Darsh.\n\n## Evidence\n- `pytest -q`: `49 passed in 2.56s`.\n- `ttpredict model` rerun; `git status` shows only the nine intended files.\n- Full diff: `<workspace>/jobs/J-20261209-134005-builder-99ea/changes.diff`.\n- Worktree: `<workspace>/worktrees/J-20261209-134005-builder-99ea`.\n\n## Limitations\n- **Size.** The hand-written diff is about 350 changed lines, over the 300 guide.\n- **Not pipeline-printed.** The \"84 with no earlier game, 1 closed archive\" split comes from my raw-cache audit in the review job.\n- **`docs/TIME.md`.** Its \"How AI was used\" section does not mention the design review or this revision, which DECISIONS now cites. It is Darsh's to update.\n- **Merge with the rolling work.** The main checkout's `rolling.py` may use the old row name \"Elo expectation + draw rate\" or the old `elo_probs` behaviour. I did not check it.\n- **Transcript.** `docs/transcripts/build-session.md` still shows the old 0.022 headline, as history.\n\n## Proposed updates\n- **Project card:** baseline revised; headline is now \"one fitted scale\".\n- **Second review:** `report.py` and `models.py` changed by more than 150 lines, so a Codex read-only pass fits Studio's rule.\n- **Event:** none."
}
```

Result:

```
{"success":true,"message":"Report delivered to your caller."}
```

---

The transcript ends with the sub-agent's report to the session that started it.
