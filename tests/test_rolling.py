import numpy as np
import pandas as pd
import pytest

from ttpredict.evaluate import cluster_bootstrap
from ttpredict.features import FEATURES
from ttpredict.rolling import MODEL_NAMES, fit_fold, rolling_folds


def _tournaments(n=7, shuffle=True):
    df = pd.DataFrame({"tournament": [f"t{i}" for i in range(n)], "start_time": [1000 * i for i in range(n)]})
    return df.sample(frac=1, random_state=0) if shuffle else df


def test_folds_walk_forward_in_time_order():
    folds = rolling_folds(_tournaments(7), min_train=3)
    assert [f["test"] for f in folds] == ["t4", "t5", "t6"]
    assert [f["val"] for f in folds] == ["t3", "t4", "t5"]
    assert folds[0]["train"] == ["t0", "t1", "t2"]
    assert folds[-1]["train"] == ["t0", "t1", "t2", "t3", "t4"]  # expanding window
    for f in folds:
        assert f["val"] not in f["train"] and f["test"] not in f["train"] and f["val"] != f["test"]
        test_no = int(f["test"][1:])
        assert all(int(t[1:]) < test_no - 1 for t in f["train"])  # train strictly before validation


def test_too_few_tournaments_gives_no_folds():
    assert rolling_folds(_tournaments(4), min_train=3) == []


def _games(seed=0, per_tournament=300, n_t=5):
    rng = np.random.default_rng(seed)
    rows = []
    for t in range(n_t):
        diff = rng.normal(0, 250, per_tournament)
        e = 1 / (1 + 10 ** (-diff / 550))
        u = rng.random(per_tournament)
        out = np.where(u < e - 0.04, "W", np.where(u < e + 0.04, "D", "L"))
        for d, o in zip(diff, out):
            rows.append(dict(tournament=f"t{t}", rating_diff=d, abs_rating_diff=abs(d), rating_mean=2600 + rng.normal(0, 100),
                             round=float(rng.integers(1, 12)), points_diff=float(rng.integers(-3, 4)), outcome=o))
    return pd.DataFrame(rows)


def test_fold_predictions_do_not_depend_on_test_or_later_outcomes():
    g = _games()
    X, y = g[FEATURES], g["outcome"]
    tr, va, te = g.index[g.tournament.isin(["t0", "t1"])], g.index[g.tournament == "t2"], g.index[g.tournament == "t3"]
    base, _ = fit_fold(X, X, y, tr, va, te)
    y2 = y.copy()
    later = g.index[g.tournament.isin(["t3", "t4"])]
    y2[later] = y2[later].map({"W": "L", "D": "W", "L": "D"})
    after, _ = fit_fold(X, X, y2, tr, va, te)
    assert set(base) == set(MODEL_NAMES)
    for name in MODEL_NAMES:
        np.testing.assert_allclose(base[name], after[name], rtol=0, atol=0)


def test_fold_probabilities_are_distributions():
    g = _games(seed=1)
    X, y = g[FEATURES], g["outcome"]
    tr, va, te = g.index[g.tournament.isin(["t0", "t1"])], g.index[g.tournament == "t2"], g.index[g.tournament == "t3"]
    probs, info = fit_fold(X, X, y, tr, va, te)
    for p in probs.values():
        assert p.shape == (len(te), 3)
        np.testing.assert_allclose(p.sum(axis=1), 1.0, atol=1e-9)
    assert {"C_rating_diff", "C_all", "elo_fitted_scale"} <= set(info)


def test_cluster_bootstrap_resamples_whole_clusters():
    d = np.r_[np.full(1000, 1.0), np.full(1000, -1.0)]
    clusters = np.r_[np.zeros(1000), np.ones(1000)]
    res = cluster_bootstrap(d, clusters, n_boot=2000, seed=0)
    assert res["mean"] == pytest.approx(0.0)
    assert res["hi"] - res["lo"] > 1.0  # two clusters: the pooled mean can land anywhere from -1 to 1
    flat = cluster_bootstrap(d, np.arange(2000), n_boot=2000, seed=0)  # every game its own cluster
    assert flat["hi"] - flat["lo"] < 0.2


def test_cluster_bootstrap_constant_gain():
    res = cluster_bootstrap(np.full(50, 0.3), np.repeat(np.arange(5), 10), n_boot=500)
    assert res["mean"] == pytest.approx(0.3) and res["lo"] == pytest.approx(0.3) and res["hi"] == pytest.approx(0.3)
