"""Baselines and the model. Every predict_proba returns columns in labels.CLASSES order (W, D, L)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .labels import CLASSES

FLOOR = 1e-3  # smallest probability the Elo baseline may give an outcome


def elo_probs(rating_diff, draw_rate: float) -> np.ndarray:
    """Elo expected score for White, split into W/D/L with a fixed draw probability."""
    d = np.asarray(rating_diff, dtype=float)
    e = 1.0 / (1.0 + 10.0 ** (-d / 400.0))
    p = np.column_stack([e - draw_rate / 2, np.full_like(e, draw_rate), 1.0 - e - draw_rate / 2])
    p = np.clip(p, FLOOR, None)
    return p / p.sum(axis=1, keepdims=True)


class ClassPrior:
    name = "class prior"

    def fit(self, X: pd.DataFrame, y: pd.Series):
        freq = y.value_counts(normalize=True)
        self.p_ = np.array([freq.get(c, 0.0) for c in CLASSES])
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.tile(self.p_, (len(X), 1))


class EloBaseline:
    name = "Elo expectation + draw rate"

    def fit(self, X: pd.DataFrame, y: pd.Series):
        self.draw_rate_ = float((y == "D").mean())
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return elo_probs(X["rating_diff"], self.draw_rate_)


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
