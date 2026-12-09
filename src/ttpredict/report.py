"""Fit on train, choose regularisation on validation, refit on train+val, score the test tournament.

Writes reports/results.md, reports/metrics.json and reports/calibration.png.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .evaluate import paired_bootstrap, per_game_log_loss, reliability, summarize  # noqa: E402
from .features import FEATURES, build_features  # noqa: E402
from .labels import CLASSES  # noqa: E402
from .models import ClassPrior, EloBaseline, EloFittedScale, Logistic  # noqa: E402
from .split import check_temporal, split_by_tournament  # noqa: E402

C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]
ELO, ELO_FIT = EloBaseline.name, EloFittedScale.name


def md_table(df: pd.DataFrame, fmt: str = "{:.4f}") -> str:
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return fmt.format(v)
        return str(v)

    cols = [str(df.index.name or "")] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [cell(v) for v in row]) + " |")
    return "\n".join(lines)


def short(tid: str) -> str:
    return tid.replace("titled-tuesday-blitz-", "").rsplit("-", 1)[0]


def audit(games: pd.DataFrame) -> dict:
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


def fit_eval(models: dict, Xtr, ytr, Xte, yte) -> tuple[pd.DataFrame, dict]:
    rows, probs = {}, {}
    for name, mdl in models.items():
        mdl.fit(Xtr, ytr)
        P = mdl.predict_proba(Xte)
        probs[name] = P
        rows[name] = summarize(yte, P)
    return pd.DataFrame(rows).T, probs


def run() -> dict:
    games = pd.read_csv(config.PROCESSED_DIR / "games.csv")
    # Features on every game first, so "points from earlier rounds" sees the whole tournament.
    X = build_features(games)
    X_leaky = build_features(games.assign(white_pre=games.white_post, black_pre=games.black_post))
    y = games["outcome"]
    usable = games.white_pre.notna() & games.black_pre.notna()

    parts = split_by_tournament(games, config.split_ids("train"), config.split_ids("val"), config.split_ids("test"))
    check_temporal(parts["train"], parts["val"])
    check_temporal(parts["val"], parts["test"])
    idx = {k: v.index[usable.loc[v.index]] for k, v in parts.items()}
    idx["trainval"] = idx["train"].append(idx["val"])

    summary = pd.DataFrame(
        {
            "games": [len(parts[k]) for k in ("train", "val", "test")],
            "used": [len(idx[k]) for k in ("train", "val", "test")],
            "white win": [(y[idx[k]] == "W").mean() for k in ("train", "val", "test")],
            "draw": [(y[idx[k]] == "D").mean() for k in ("train", "val", "test")],
            "black win": [(y[idx[k]] == "L").mean() for k in ("train", "val", "test")],
            "tournaments": [", ".join(short(t) for t in config.split_ids(k)) for k in ("train", "val", "test")],
        },
        index=pd.Index(["train", "val", "test"], name="split"),
    )

    # ---- Validation: choose C for each logistic model -------------------------------------------
    val_rows = {}
    chosen = {}
    for label, feats in (("logistic: rating_diff only", ["rating_diff"]), ("logistic: all features", FEATURES)):
        best = None
        for C in C_GRID:
            m = Logistic(feats, C).fit(X.loc[idx["train"]], y[idx["train"]])
            ll = per_game_log_loss(y[idx["val"]], m.predict_proba(X.loc[idx["val"]])).mean()
            val_rows[(label, C)] = ll
            if best is None or ll < best[1] - 1e-9:
                best = (C, ll)
        chosen[label] = best[0]
    val_base, _ = fit_eval(
        {"class prior": ClassPrior(), ELO: EloBaseline(), ELO_FIT: EloFittedScale()},
        X.loc[idx["train"]], y[idx["train"]], X.loc[idx["val"]], y[idx["val"]],
    )
    val_grid = pd.Series(val_rows).unstack(0)
    val_grid.index.name = "C"

    # ---- Test: refit on train+val, score once ------------------------------------------------------
    models = {
        "class prior": ClassPrior(),
        ELO: EloBaseline(),
        ELO_FIT: EloFittedScale(),
        "logistic: rating_diff only": Logistic(["rating_diff"], chosen["logistic: rating_diff only"]),
        "logistic: all features": Logistic(FEATURES, chosen["logistic: all features"]),
    }
    Xtv, ytv, Xte, yte = X.loc[idx["trainval"]], y[idx["trainval"]], X.loc[idx["test"]], y[idx["test"]]
    test_table, probs = fit_eval(models, Xtv, ytv, Xte, yte)
    elo_fit = {k: {"scale": float(models[k].scale_), "draw_rate_at_equal_ratings": float(models[k].draw_rate_)} for k in (ELO, ELO_FIT)}
    majority = ytv.value_counts().idxmax()
    test_table.loc["class prior", "accuracy"] = float((yte == majority).mean())  # majority-class accuracy

    leaky = Logistic(FEATURES, chosen["logistic: all features"]).fit(X_leaky.loc[idx["trainval"]], ytv)
    leak_row = summarize(yte, leaky.predict_proba(X_leaky.loc[idx["test"]]))
    test_table.loc["LEAKY: all features on post-game ratings", :] = pd.Series(leak_row)
    test_table.index.name = "model (test: " + ", ".join(short(t) for t in config.split_ids("test")) + ")"

    ll = {k: per_game_log_loss(yte, P) for k, P in probs.items()}
    boot = {
        "Elo (scale 400) vs class prior": paired_bootstrap(ll["class prior"], ll[ELO]),
        "Elo (fitted scale) vs Elo (scale 400)": paired_bootstrap(ll[ELO], ll[ELO_FIT]),
        "logistic (all) vs Elo (scale 400)": paired_bootstrap(ll[ELO], ll["logistic: all features"]),
        "logistic (all) vs Elo (fitted scale)": paired_bootstrap(ll[ELO_FIT], ll["logistic: all features"]),
        "logistic (all) vs logistic (rating_diff)": paired_bootstrap(ll["logistic: rating_diff only"], ll["logistic: all features"]),
    }
    boot_table = pd.DataFrame(boot).T[["mean", "lo", "hi", "share_positive"]]
    boot_table.columns = ["log-loss gain", "95% lo", "95% hi", "share of resamples > 0"]
    boot_table.index.name = "comparison (positive = second model better)"

    # Per round on test
    rnd = games.loc[idx["test"], "round"].to_numpy()
    per_round = pd.DataFrame(
        {
            "games": pd.Series(rnd).value_counts().sort_index(),
            "draw rate": pd.Series(yte.to_numpy() == "D").groupby(rnd).mean(),
            "Elo (scale 400) log loss": pd.Series(ll[ELO]).groupby(rnd).mean(),
            "Elo (fitted scale) log loss": pd.Series(ll[ELO_FIT]).groupby(rnd).mean(),
            "logistic (all) log loss": pd.Series(ll["logistic: all features"]).groupby(rnd).mean(),
        }
    )
    per_round.index.name = "round"

    # Draws by strength of the game (test), observed vs predicted
    pall = probs["logistic: all features"]
    q = pd.qcut(Xte["rating_mean"], 4)
    draws = pd.DataFrame(
        {
            "games": yte.groupby(q, observed=True).size(),
            "observed draw rate": (yte == "D").groupby(q, observed=True).mean(),
            "logistic P(draw)": pd.Series(pall[:, 1], index=Xte.index).groupby(q, observed=True).mean(),
            "Elo (scale 400) P(draw)": pd.Series(probs[ELO][:, 1], index=Xte.index).groupby(q, observed=True).mean(),
        }
    )
    draws.index = [f"{int(i.left)}–{int(i.right)}" for i in draws.index]
    draws.index.name = "mean pre-game rating"

    coefs = models["logistic: all features"].coefficients()
    coefs.index.name = "class (coef. per 1 sd)"

    aud = audit(games)
    look_lo, look_hi = lookback_days(games)

    # ---- Calibration plot ---------------------------------------------------------------------------
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for k, (ax, c) in enumerate(zip(axes, ("White wins", "Draw", "Black wins"))):
        for name, style in ((ELO, "s--"), (ELO_FIT, "^:"), ("logistic: all features", "o-")):
            t = reliability(yte, probs[name], k)
            ax.plot(t["mean_pred"], t["observed"], style, label=name, ms=4)
        hi = 0.25 if k == 1 else 1.0
        ax.plot([0, hi], [0, hi], color="grey", lw=0.8)
        ax.set_xlim(0, hi)
        ax.set_ylim(0, hi)
        ax.set_title(f"{c} (test, 10 equal-count bins)")
        ax.set_xlabel("predicted probability")
        ax.set_ylabel("observed frequency")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(config.REPORTS_DIR / "calibration.png", dpi=130)
    plt.close(fig)

    # ---- Write ---------------------------------------------------------------------------------------
    excluded = int((~usable).sum())
    md = [
        "# Results",
        "",
        "Generated by `ttpredict model` from `data/processed/games.csv`. Do not edit by hand.",
        "",
        "## Data",
        md_table(summary, "{:.3f}"),
        "",
        f"{excluded} of {len(games)} games are excluded because a player has no pre-game rating: no earlier rated blitz game "
        f"in the tournament's calendar month or the one before (a lookback of {look_lo} to {look_hi} days, depending on the date), "
        "or an archive that is no longer public.",
        "",
        "## Leakage audit (real data)",
        f"- The API's `rating` on a game is the rating **after** it. In {aud['decisive_player_games']} decisive player-games with a "
        f"pre-game rating, the reported rating minus the pre-game rating moved with the result in {aud['moved_with_result']}, "
        f"did not move in {aud['did_not_move']} (ratings are whole numbers) and moved against the result in "
        f"{aud['moved_against_result']}. The mean absolute move is {aud['mean_abs_post_minus_pre']:.1f} points.",
        f"- Those {aud['moved_against_result']} are rating changes that the previous game cannot explain: a change made without a game, "
        f"or a second game overlapping this one. {aud['moved_against_result_in_round_1']} are in round 1, where the previous game "
        f"can be days old, and the largest is {aud['largest_move_against_result']:.0f} points. So the pre-game rating is the rating "
        "after the previous game, which is not always the rating in force at the start.",
        f"- The archive's copy of each tournament game reports the same rating as the tournament feed in "
        f"{aud['archive_copies_equal_to_feed']} of {aud['archive_copies_found']} player-games.",
        "- Splits: every validation game starts after the last training game ends, and every test game after the last validation game (checked in code).",
        "- Features are invariant to the outcome and post-game ratings of the current and later rounds (`tests/test_features.py`).",
        "",
        "## Validation: log loss by regularisation strength C (fit on train, scored on validation)",
        md_table(val_grid),
        "",
        "Baselines on validation:",
        "",
        md_table(val_base[["log_loss", "brier", "accuracy"]].rename_axis("model")),
        "",
        f"Chosen C: {json.dumps(chosen)}",
        "",
        "## Test (refit on train+val)",
        md_table(test_table[["log_loss", "brier", "accuracy", "ece_W", "ece_D", "ece_L"]]),
        "",
        "Both Elo rows use P(draw) = 4 x d x E(1 - E), where E is the Elo expected score and d, the draw rate between equally "
        "rated players, is set so that the mean predicted draw probability equals the draw rate of the fitting games. "
        f"Fitted on train+val: d = {elo_fit[ELO]['draw_rate_at_equal_ratings']:.3f} at scale 400; "
        f"the fitted scale is {elo_fit[ELO_FIT]['scale']:.0f} rating points, with d = {elo_fit[ELO_FIT]['draw_rate_at_equal_ratings']:.3f}.",
        "",
        "Accuracy for the class prior is majority-class accuracy (always predict a White win). "
        "ECE is expected calibration error per class with 10 equal-count bins. "
        "The LEAKY row is a demonstration, not a model: the same regression fed the post-game ratings the API reports.",
        "",
        "### Paired bootstrap of per-game log-loss gains (test)",
        md_table(boot_table),
        "",
        "Resamples games independently; players appear in many games, so the intervals are approximate.",
        "",
        "### By round (test)",
        md_table(per_round, "{:.3f}"),
        "",
        "### Draws by strength of the game (test)",
        md_table(draws, "{:.3f}"),
        "",
        "### Logistic regression coefficients (standardised features)",
        md_table(coefs, "{:+.3f}"),
        "",
        "![calibration](calibration.png)",
        "",
    ]
    (config.REPORTS_DIR / "results.md").write_text("\n".join(md))
    metrics = dict(
        data=summary.reset_index().to_dict(orient="records"),
        excluded_games=excluded,
        audit=aud,
        chosen_C=chosen,
        elo_fit=elo_fit,
        validation_baselines={k: dict(v) for k, v in val_base[["log_loss", "brier", "accuracy"]].iterrows()},
        validation_grid={f"{k[0]} | C={k[1]}": v for k, v in val_rows.items()},
        test={k: dict(v) for k, v in test_table.iterrows()},
        bootstrap=boot,
    )
    (config.REPORTS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, default=float))

    print(md_table(test_table[["log_loss", "brier", "accuracy"]]))
    print()
    print(md_table(boot_table))
    print(f"\nwrote {config.REPORTS_DIR.relative_to(config.ROOT)}/results.md, metrics.json, calibration.png")
    return metrics
