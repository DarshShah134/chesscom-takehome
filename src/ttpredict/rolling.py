"""Rolling-origin (walk-forward) evaluation over every 2026 Titled Tuesday.

For each tournament t from the fifth onward: train on every tournament before t-1, choose the
regularisation on t-1, refit on both, and score t. Writes reports/rolling.md, rolling.json and rolling.png.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .evaluate import cluster_bootstrap, per_game_log_loss  # noqa: E402
from .features import FEATURES, build_features  # noqa: E402
from .models import ClassPrior, EloBaseline, EloFittedScale, Logistic  # noqa: E402
from .report import C_GRID, audit, md_table, short  # noqa: E402
from .split import check_temporal  # noqa: E402

PRIOR, ELO, ELO_FIT = "class prior", EloBaseline.name, EloFittedScale.name
LR_DIFF, LR_ALL = "logistic: rating_diff only", "logistic: all features"
LEAKY = "LEAKY: all features on post-game ratings"
MODEL_NAMES = [PRIOR, ELO, ELO_FIT, LR_DIFF, LR_ALL, LEAKY]

# (label, baseline, challenger): the gain is baseline log loss minus challenger log loss.
COMPARISONS = [
    ("Elo (scale 400) over class prior", PRIOR, ELO),
    ("Elo (fitted scale) over Elo (scale 400)", ELO, ELO_FIT),
    ("logistic (all) over Elo (fitted scale)", ELO_FIT, LR_ALL),
    ("logistic (all) over logistic (rating_diff)", LR_DIFF, LR_ALL),
    ("leak: post-game ratings over honest logistic (all)", LR_ALL, LEAKY),
]


def rolling_folds(tournaments: pd.DataFrame, min_train: int) -> list[dict]:
    """Walk-forward folds over tournaments ordered by start time (expanding training window)."""
    order = tournaments.sort_values("start_time", kind="stable")["tournament"].tolist()
    return [dict(train=order[: t - 1], val=order[t - 1], test=order[t]) for t in range(min_train + 1, len(order))]


def _choose_C(features, X, y, tr, va) -> float:
    best = None
    for C in C_GRID:
        ll = per_game_log_loss(y[va], Logistic(features, C).fit(X.loc[tr], y[tr]).predict_proba(X.loc[va])).mean()
        if best is None or ll < best[1] - 1e-9:
            best = (C, ll)
    return best[0]


def fit_fold(X, X_leaky, y, tr, va, te, keep_models: dict | None = None) -> tuple[dict, dict]:
    """Fit every model for one fold and return its test probabilities. Uses y only on tr and va."""
    c_diff = _choose_C(["rating_diff"], X, y, tr, va)
    c_all = _choose_C(FEATURES, X, y, tr, va)
    tv = tr.append(va)
    models = {
        PRIOR: ClassPrior(),
        ELO: EloBaseline(),
        ELO_FIT: EloFittedScale(),
        LR_DIFF: Logistic(["rating_diff"], c_diff),
        LR_ALL: Logistic(FEATURES, c_all),
    }
    probs = {name: m.fit(X.loc[tv], y[tv]).predict_proba(X.loc[te]) for name, m in models.items()}
    probs[LEAKY] = Logistic(FEATURES, c_all).fit(X_leaky.loc[tv], y[tv]).predict_proba(X_leaky.loc[te])
    if keep_models is not None:
        keep_models.update(models)
    info = dict(
        C_rating_diff=c_diff,
        C_all=c_all,
        elo_fitted_scale=float(models[ELO_FIT].scale_),
        elo_draw_rate_at_equal_ratings=float(models[ELO].draw_rate_),
    )
    return probs, info


def _summaries(ll: dict, week: np.ndarray, keep: np.ndarray) -> pd.DataFrame:
    rows = {}
    if not keep.any():
        return pd.DataFrame(index=pd.Index([], name="comparison (no test weeks in this subset)"))
    for label, base, chal in COMPARISONS:
        d = ll[base][keep] - ll[chal][keep]
        b = cluster_bootstrap(d, week[keep])
        per_week = pd.Series(d).groupby(week[keep]).mean()
        rows[label] = {
            "pooled gain": b["mean"],
            "95% lo (weeks resampled)": b["lo"],
            "95% hi": b["hi"],
            "weeks with gain > 0": f"{int((per_week > 0).sum())} of {len(per_week)}",
        }
    out = pd.DataFrame(rows).T
    out.index.name = "comparison (gain = lower log loss)"
    return out


def run() -> dict:
    games = pd.read_csv(config.ROLLING_GAMES)
    tours = pd.read_csv(config.ROLLING_TOURNAMENTS)
    tours = tours[tours.tournament.isin(set(games.tournament))]
    X = build_features(games)  # on every game, before filtering, as in the main analysis
    X_leaky = build_features(games.assign(white_pre=games.white_post, black_pre=games.black_post))
    y = games["outcome"]
    usable = games.white_pre.notna() & games.black_pre.notna()
    rows_of = {t: games.index[(games.tournament == t) & usable] for t in tours.tournament}
    date_of = dict(zip(tours.tournament, tours.date))

    folds = rolling_folds(tours, config.ROLLING_MIN_TRAIN)
    ll = {n: [] for n in MODEL_NAMES}
    week, weekly, test_rows, p_draw, last_models = [], [], [], {ELO_FIT: [], LR_ALL: []}, {}
    for i, f in enumerate(folds):
        tr = games.index[games.tournament.isin(f["train"])]
        check_temporal(games.loc[tr], games[games.tournament == f["val"]])
        check_temporal(games[games.tournament == f["val"]], games[games.tournament == f["test"]])
        tr = pd.Index(np.concatenate([rows_of[t] for t in f["train"]]))
        va, te = rows_of[f["val"]], rows_of[f["test"]]
        probs, info = fit_fold(X, X_leaky, y, tr, va, te, keep_models=last_models)
        test_rows.append(te)
        for n in p_draw:
            p_draw[n].append(probs[n][:, 1])
        row = dict(date=date_of[f["test"]], test_games=len(te), train_tournaments=len(f["train"]), draw_rate=float((y[te] == "D").mean()))
        for n in MODEL_NAMES:
            per = per_game_log_loss(y[te], probs[n])
            ll[n].append(per)
            row[n] = float(per.mean())
        row.update(info)
        weekly.append(row)
        week.append(np.full(len(te), i))
        print(f"fold {i + 1}/{len(folds)} {row['date']}: Elo400 {row[ELO]:.4f}  EloFit {row[ELO_FIT]:.4f} "
              f"(scale {info['elo_fitted_scale']:.0f})  logistic {row[LR_ALL]:.4f}", flush=True)

    ll = {n: np.concatenate(v) for n, v in ll.items()}
    week = np.concatenate(week)
    weekly = pd.DataFrame(weekly).set_index("date")
    main_window = {date_of[t] for t, _ in config.TOURNAMENTS if t in date_of}
    outside = ~np.isin(weekly.index.to_numpy()[week], list(main_window))

    # Where the regression's gain comes from: White's first-move edge and draws by strength of the game.
    te_all = pd.Index(np.concatenate(test_rows))
    yt = y[te_all]
    edge = pd.DataFrame(
        {"share of test games": [(yt == c).mean() for c in ("W", "D", "L")]},
        index=pd.Index(["White wins", "draw", "Black wins"], name="outcome (all test weeks)"),
    )
    q = pd.qcut(X.loc[te_all, "rating_mean"], 5)
    draws = pd.DataFrame(
        {
            "games": yt.groupby(q, observed=True).size(),
            "observed draw rate": (yt == "D").groupby(q, observed=True).mean(),
            "logistic P(draw)": pd.Series(np.concatenate(p_draw[LR_ALL]), index=te_all).groupby(q, observed=True).mean(),
            "Elo fitted P(draw)": pd.Series(np.concatenate(p_draw[ELO_FIT]), index=te_all).groupby(q, observed=True).mean(),
        }
    )
    draws.index = [f"{int(i.left)}–{int(i.right)}" for i in draws.index]
    draws.index.name = "mean pre-game rating (quintiles)"
    coefs = last_models[LR_ALL].coefficients()
    coefs.index.name = f"class (last fold: trained on {len(folds[-1]['train']) + 1} weeks; coef. per 1 sd)"

    pooled = pd.DataFrame({"pooled log loss": {n: float(ll[n].mean()) for n in MODEL_NAMES}})
    pooled.index.name = f"model ({len(folds)} test weeks, {len(week)} games)"
    summ_all = _summaries(ll, week, np.ones(len(week), dtype=bool))
    summ_out = _summaries(ll, week, outside)
    aud = audit(games)

    # ---- Plot ---------------------------------------------------------------------------------------
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    dates = pd.to_datetime(weekly.index)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    a1.axhline(0, color="grey", lw=0.8)
    a1.plot(dates, weekly[ELO] - weekly[ELO_FIT], "o-", ms=3, label="Elo fitted scale over Elo 400")
    a1.plot(dates, weekly[ELO_FIT] - weekly[LR_ALL], "s-", ms=3, label="logistic (all) over Elo fitted scale")
    a1.plot(dates, weekly[LR_ALL] - weekly[LEAKY], "^:", ms=3, label="LEAK: post-game over pre-game ratings")
    for d in main_window:
        a1.axvline(pd.Timestamp(d), color="orange", alpha=0.15, lw=6)
    a1.set_ylabel("log-loss gain per test week")
    a1.set_title("Walk-forward gains, one point per test week (shaded: weeks of the main analysis)")
    a1.legend(fontsize=8)
    a2.plot(dates, weekly["elo_fitted_scale"], "o-", ms=3)
    a2.axhline(400, color="grey", lw=0.8, ls="--")
    a2.set_ylabel("fitted Elo scale (standard = 400)")
    a2.set_title("Elo scale fitted on all earlier weeks")
    fig.tight_layout()
    fig.savefig(config.REPORTS_DIR / "rolling.png", dpi=130)
    plt.close(fig)

    # ---- Write --------------------------------------------------------------------------------------
    weekly_out = weekly[["test_games", "draw_rate", ELO, ELO_FIT, LR_ALL, LEAKY, "elo_fitted_scale", "C_all"]].copy()
    weekly_out.columns = ["games", "draw rate", "Elo 400", "Elo fitted", "logistic (all)", "LEAKY", "fitted scale", "C"]
    md = [
        "# Rolling-origin evaluation: every 2026 Titled Tuesday",
        "",
        "Generated by `ttpredict rolling` from `data/processed/games_2026.csv.gz`. Do not edit by hand.",
        "",
        f"- **Data:** {tours.shape[0]} tournaments ({tours.date.min()} to {tours.date.max()}), {len(games)} games, of which "
        f"{int((~usable).sum())} have no pre-game rating and are excluded.",
        f"- **Folds:** {len(folds)} test weeks. Each trains on every earlier week except the one just before the test week, "
        "chooses C on that week, refits on both, and scores the test week once.",
        f"- **Leakage audit on the full year:** in {aud['decisive_player_games']} decisive player-games, the API's reported "
        f"rating minus our pre-game rating moved with the result in {aud['moved_with_result']} "
        f"({aud['moved_with_result'] / aud['decisive_player_games']:.2%}).",
        "",
        "## Pooled log loss over all test games",
        md_table(pooled),
        "",
        "## Gains, all test weeks",
        md_table(summ_all),
        "",
        "## Gains, test weeks outside the main analysis (02-10 to 03-10)",
        "The Elo baselines were revised after the main analysis's test week had been scored. These weeks played no part in that, "
        "or in any other design choice.",
        "",
        md_table(summ_out),
        "",
        "Intervals come from resampling whole test weeks (4,000 resamples). Regular players appear in many weeks, so even these "
        "intervals are slightly optimistic.",
        "",
        "## Where the regression's gain comes from",
        "Standard Elo, with either scale, is symmetric in colour: P(White wins) + P(draw)/2 = E(rating gap). The regression has "
        "an intercept per outcome, so it can learn White's first-move edge. It can also let draws depend on the strength of the game.",
        "",
        md_table(edge, "{:.3f}"),
        "",
        md_table(draws, "{:.3f}"),
        "",
        md_table(coefs, "{:+.3f}"),
        "",
        "![rolling](rolling.png)",
        "",
        "## Per test week",
        md_table(weekly_out, "{:.4f}"),
        "",
    ]
    (config.REPORTS_DIR / "rolling.md").write_text("\n".join(md))
    out = dict(
        tournaments=int(tours.shape[0]),
        games=int(len(games)),
        excluded_games=int((~usable).sum()),
        test_weeks=len(folds),
        test_games=int(len(week)),
        pooled_log_loss={n: float(ll[n].mean()) for n in MODEL_NAMES},
        gains_all_weeks={k: dict(v) for k, v in summ_all.iterrows()},
        gains_outside_main_window={k: dict(v) for k, v in summ_out.iterrows()},
        audit=aud,
        weekly=weekly.reset_index().to_dict(orient="records"),
        outcome_shares=edge["share of test games"].to_dict(),
        draws_by_strength=draws.reset_index().to_dict(orient="records"),
        last_fold_coefficients=coefs.to_dict(orient="index"),
    )
    (config.REPORTS_DIR / "rolling.json").write_text(json.dumps(out, indent=2, default=float))
    print(md_table(pooled))
    print(md_table(summ_all))
    print(md_table(summ_out))
    print(f"\nwrote {config.REPORTS_DIR.relative_to(config.ROOT)}/rolling.md, rolling.json, rolling.png")
    return out
