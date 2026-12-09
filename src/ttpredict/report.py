"""Fit on train, choose regularisation on validation, refit on train+val, score the test tournament once.

Writes reports/results.md, reports/metrics.json and reports/calibration.png.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .evaluate import paired_bootstrap, per_game_log_loss, reliability, summarize  # noqa: E402
from .features import FEATURES, build_features  # noqa: E402
from .labels import CLASSES  # noqa: E402
from .models import ClassPrior, EloBaseline, Logistic  # noqa: E402
from .split import check_temporal, split_by_tournament  # noqa: E402

C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0]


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
    """Evidence that the API's game ratings are post-game, and that our pre-game ratings line up."""
    out = {}
    dec = games[(games.outcome != "D") & games.white_pre.notna()]
    move = np.sign(dec.white_post - dec.white_pre)
    want = np.where(dec.outcome == "W", 1, -1)
    out["decisive_games_checked"] = int((move != 0).sum())
    out["post_minus_pre_has_sign_of_result"] = float((move[move != 0] == want[move != 0]).mean())
    both = games.white_pre.notna()
    out["mean_abs_post_minus_pre"] = float((games.white_post - games.white_pre)[both].abs().mean())
    m = []
    for side in ("white", "black"):
        ok = games[f"{side}_post_archive"].notna()
        m.append((games.loc[ok, f"{side}_post_archive"] == games.loc[ok, f"{side}_post"]).to_numpy())
    out["archive_rating_equals_feed_rating"] = float(np.concatenate(m).mean())
    out["archive_copies_found"] = int(sum(len(x) for x in m))
    return out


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
        {"class prior": ClassPrior(), "Elo expectation + draw rate": EloBaseline()},
        X.loc[idx["train"]], y[idx["train"]], X.loc[idx["val"]], y[idx["val"]],
    )
    val_grid = pd.Series(val_rows).unstack(0)
    val_grid.index.name = "C"

    # ---- Test: refit on train+val, score once ------------------------------------------------------
    models = {
        "class prior": ClassPrior(),
        "Elo expectation + draw rate": EloBaseline(),
        "logistic: rating_diff only": Logistic(["rating_diff"], chosen["logistic: rating_diff only"]),
        "logistic: all features": Logistic(FEATURES, chosen["logistic: all features"]),
    }
    Xtv, ytv, Xte, yte = X.loc[idx["trainval"]], y[idx["trainval"]], X.loc[idx["test"]], y[idx["test"]]
    test_table, probs = fit_eval(models, Xtv, ytv, Xte, yte)
    majority = ytv.value_counts().idxmax()
    test_table.loc["class prior", "accuracy"] = float((yte == majority).mean())  # majority-class accuracy

    leaky = Logistic(FEATURES, chosen["logistic: all features"]).fit(X_leaky.loc[idx["trainval"]], ytv)
    leak_row = summarize(yte, leaky.predict_proba(X_leaky.loc[idx["test"]]))
    test_table.loc["LEAKY: all features on post-game ratings", :] = pd.Series(leak_row)
    test_table.index.name = "model (test: " + ", ".join(short(t) for t in config.split_ids("test")) + ")"

    ll = {k: per_game_log_loss(yte, P) for k, P in probs.items()}
    boot = {
        "Elo vs class prior": paired_bootstrap(ll["class prior"], ll["Elo expectation + draw rate"]),
        "logistic (rating_diff) vs Elo": paired_bootstrap(ll["Elo expectation + draw rate"], ll["logistic: rating_diff only"]),
        "logistic (all) vs Elo": paired_bootstrap(ll["Elo expectation + draw rate"], ll["logistic: all features"]),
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
            "Elo log loss": pd.Series(ll["Elo expectation + draw rate"]).groupby(rnd).mean(),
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
            "Elo P(draw)": pd.Series(probs["Elo expectation + draw rate"][:, 1], index=Xte.index).groupby(q, observed=True).mean(),
        }
    )
    draws.index = [f"{int(i.left)}–{int(i.right)}" for i in draws.index]
    draws.index.name = "mean pre-game rating"

    coefs = models["logistic: all features"].coefficients()
    coefs.index.name = "class (coef. per 1 sd)"

    aud = audit(games)

    # ---- Calibration plot ---------------------------------------------------------------------------
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for k, (ax, c) in enumerate(zip(axes, ("White wins", "Draw", "Black wins"))):
        for name, style in (("Elo expectation + draw rate", "s--"), ("logistic: all features", "o-")):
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
        f"{excluded} of {len(games)} games are excluded because a player had no rated blitz game before the tournament "
        "game in that month or the month before (or their archive is no longer public).",
        "",
        "## Leakage audit (real data)",
        f"- The API's `rating` on a game is the rating **after** it: in {aud['post_minus_pre_has_sign_of_result']:.1%} of "
        f"{aud['decisive_games_checked']} decisive games, White's reported rating minus White's true pre-game rating moved "
        f"in the direction of the result (mean absolute move {aud['mean_abs_post_minus_pre']:.1f} points).",
        f"- The archive's copy of each tournament game reports the same rating as the tournament feed in "
        f"{aud['archive_rating_equals_feed_rating']:.2%} of {aud['archive_copies_found']} player-games.",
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
        "## Test (refit on train+val, scored once)",
        md_table(test_table[["log_loss", "brier", "accuracy", "ece_W", "ece_D", "ece_L"]]),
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
