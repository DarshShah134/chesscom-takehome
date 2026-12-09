import numpy as np

from ttpredict.labels import CLASSES
from ttpredict.models import elo_probs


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
