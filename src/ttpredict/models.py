"""Baselines and the model. Every predict_proba returns columns in labels.CLASSES order (W, D, L)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .labels import CLASSES

def elo_expected(rating_diff, scale: float = 400.0) -> np.ndarray:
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


class ClassPrior:
    name = "class prior"

    def fit(self, X: pd.DataFrame, y: pd.Series):
        freq = y.value_counts(normalize=True)
        self.p_ = np.array([freq.get(c, 0.0) for c in CLASSES])
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.tile(self.p_, (len(X), 1))


class EloBaseline:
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


class Logistic:
    name = "multinomial logistic regression"

    def __init__(self, features: list[str], C: float = 1.0):
        self.features = list(features)
        self.C = C

    def fit(self, X: pd.DataFrame, y: pd.Series):
        self.pipe_ = make_pipeline(StandardScaler(), LogisticRegression(C=self.C, max_iter=2000))
        self.pipe_.fit(X[self.features], y)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        p = self.pipe_.predict_proba(X[self.features])
        order = [list(self.pipe_.classes_).index(c) for c in CLASSES]
        return p[:, order]

    def coefficients(self) -> pd.DataFrame:
        lr = self.pipe_[-1]
        return pd.DataFrame(lr.coef_, index=lr.classes_, columns=self.features).loc[list(CLASSES)]
