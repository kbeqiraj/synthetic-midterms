# Who shows up. A habit model learned from past midterms, plus one dial for the mood of the year.
# Turnout comes from voting records here, not from what the AI voters say.

import numpy as np
import pandas as pd

from . import people

TRAITS = ["age_b", "sex", "race_c", "educ_c", "inc", "party", "prev"] + [c + "_c" for c in people.EXTRA]


def _fit(X, y, w, strength=1.0, rounds=30):
    b = np.zeros(X.shape[1])
    pen = np.full(X.shape[1], strength)
    pen[0] = 0.0
    for _ in range(rounds):
        p = 1 / (1 + np.exp(-(X @ b)))
        H = (X * (w * p * (1 - p))[:, None]).T @ X + np.diag(pen)
        step = np.linalg.solve(H, X.T @ (w * (y - p)) - pen * b)
        b += step
        if np.abs(step).max() < 1e-7:
            break
    return b


class Habit:
    def __init__(self, d: pd.DataFrame, past_midterms):
        years = list(past_midterms)
        parties = sorted(d.party.unique())
        S = pd.get_dummies(d[TRAITS].astype(str)).astype(np.float32)
        S.insert(0, "const", 1.0)
        past = (d.role == "past").values
        D = np.zeros((len(d), len(years) * (1 + len(parties))), dtype=np.float32)
        w = d.weight.values.astype(float).copy()
        for i, y in enumerate(years):
            m = ((d.year == y) & past).values
            D[m, i] = 1.0
            for j, pa in enumerate(parties):
                D[m & (d.party == pa).values, len(years) + i * len(parties) + j] = 1.0
            # each past midterm gets the same total weight
            w[m] = w[m] / w[m].sum() * 50_000
        b = _fit(np.hstack([S.values, D])[past], d.voted.values[past], w[past])
        k = S.shape[1]
        # a new year has no level or party terms of its own, so it gets the average of the past years
        level = b[k:k + len(years)].mean()
        party_terms = b[k + len(years):].reshape(len(years), len(parties)).mean(axis=0)
        self.logit = S.values @ b[:k] + level + d.party.map(dict(zip(parties, party_terms))).values

    def chance(self, rows) -> np.ndarray:
        return 1 / (1 + np.exp(-self.logit[rows]))


# turnout of last time's Democratic voters divided by turnout of last time's Republican voters
def balance(p, w, prev) -> float:
    return float(np.average(p[prev == "D"], weights=w[prev == "D"]) / np.average(p[prev == "R"], weights=w[prev == "R"]))


def set_balance(p0, w, prev, target: float) -> np.ndarray:
    # the dial pushes D voters one way and R voters the other. everyone else stays put
    side = np.where(prev == "D", 1.0, np.where(prev == "R", -1.0, 0.0))
    logit = np.log(p0 / (1 - p0))
    turn = lambda e: 1 / (1 + np.exp(-(logit + side * e / 2)))
    lo, hi = -4.0, 4.0
    # bisection until the balance hits the target
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if balance(turn(mid), w, prev) < target else (lo, mid)
    return turn((lo + hi) / 2)


def real_balance(d: pd.DataFrame, year: int) -> float:
    m = ((d.year == year) & (d.role == "past")).values
    return balance(d.voted.values[m], d.weight.values.astype(float)[m], d.prev.values[m])
