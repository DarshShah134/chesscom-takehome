"""Proper scoring rules, calibration and a paired bootstrap."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .labels import CLASSES


def _idx(y) -> np.ndarray:
    return np.array([CLASSES.index(v) for v in y])


def per_game_log_loss(y, P: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(P[np.arange(len(P)), _idx(y)], 1e-15, 1.0))


def per_game_brier(y, P: np.ndarray) -> np.ndarray:
    Y = np.eye(len(CLASSES))[_idx(y)]
    return ((P - Y) ** 2).sum(axis=1)


def reliability(y, P: np.ndarray, k: int, bins: int = 10) -> pd.DataFrame:
    """One-vs-rest reliability for class k, with equal-count bins (draws are rare, so equal-width bins would be empty)."""
    p = P[:, k]
    hit = (_idx(y) == k).astype(float)
    order = np.argsort(p, kind="stable")
    groups = np.array_split(order, bins)
    rows = [dict(mean_pred=p[g].mean(), observed=hit[g].mean(), n=len(g)) for g in groups if len(g)]
    return pd.DataFrame(rows)


def ece(y, P: np.ndarray, k: int, bins: int = 10) -> float:
    t = reliability(y, P, k, bins)
    return float((t["n"] * (t["mean_pred"] - t["observed"]).abs()).sum() / t["n"].sum())


def summarize(y, P: np.ndarray) -> dict:
    y = np.asarray(y)
    out = dict(
        log_loss=float(per_game_log_loss(y, P).mean()),
        brier=float(per_game_brier(y, P).mean()),
        accuracy=float((np.array(CLASSES)[P.argmax(axis=1)] == y).mean()),
    )
    for k, c in enumerate(CLASSES):
        out[f"ece_{c}"] = ece(y, P, k)
    return out


def paired_bootstrap(loss_a: np.ndarray, loss_b: np.ndarray, n_boot: int = 4000, seed: int = 0) -> dict:
    """Mean of (a - b) per game with a 95% percentile interval. Positive means b has lower loss.

    Resamples games independently, which ignores that each player appears in several games;
    treat the interval as approximate (probably somewhat too narrow).
    """
    d = np.asarray(loss_a) - np.asarray(loss_b)
    rng = np.random.default_rng(seed)
    boots = d[rng.integers(0, len(d), size=(n_boot, len(d)))].mean(axis=1)
    return dict(mean=float(d.mean()), lo=float(np.quantile(boots, 0.025)), hi=float(np.quantile(boots, 0.975)), share_positive=float((boots > 0).mean()))


def cluster_bootstrap(d, clusters, n_boot: int = 4000, seed: int = 0) -> dict:
    """Pooled mean of per-game values d, with a 95% interval from resampling whole clusters (e.g. weeks).

    Games in one tournament share players and conditions on the day, so resampling tournaments
    rather than games gives an honest interval for "how much would this hold up in other weeks".
    """
    d = np.asarray(d, dtype=float)
    ids = pd.factorize(np.asarray(clusters))[0]
    k = ids.max() + 1
    sums = np.bincount(ids, weights=d, minlength=k)
    counts = np.bincount(ids, minlength=k).astype(float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, k, size=(n_boot, k))
    boots = sums[pick].sum(axis=1) / counts[pick].sum(axis=1)
    return dict(
        mean=float(d.mean()),
        lo=float(np.quantile(boots, 0.025)),
        hi=float(np.quantile(boots, 0.975)),
        share_positive=float((boots > 0).mean()),
        clusters=int(k),
    )
