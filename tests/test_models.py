import numpy as np
import pandas as pd
import pytest

from ttpredict.labels import CLASSES
from ttpredict.models import EloBaseline, EloFittedScale, elo_probs


def test_elo_probs_are_valid_distributions():
    diffs = np.array([-1200, -400, -100, 0, 100, 400, 1200], dtype=float)
    p = elo_probs(diffs, draw_rate=0.2)
    assert p.shape == (len(diffs), len(CLASSES))
    assert (p >= 0).all()
    np.testing.assert_allclose(p.sum(axis=1), 1.0)


def test_elo_probs_symmetric_at_equal_ratings():
    p = elo_probs(np.array([0.0]), draw_rate=0.2)[0]
    w, d, l = p
    assert abs(w - l) < 1e-12
    assert abs(d - 0.2) < 1e-12


def test_elo_win_prob_increases_with_rating_diff():
    diffs = np.linspace(-600, 600, 25)
    p = elo_probs(diffs, draw_rate=0.15)
    assert (np.diff(p[:, 0]) >= -1e-12).all()
    assert (np.diff(p[:, 2]) <= 1e-12).all()


# ---- Elo baselines: draw share proportional to E(1-E), no floor, fitted on training rows only ----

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
