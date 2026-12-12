# From the people who were asked to everyone in the survey.
# A ridge regression learns how the answers go with traits and fills in the rest.

import numpy as np
import pandas as pd

TRAITS = ["pid7", "ideo5", "prev", "age_b", "sex", "race_c", "educ_c", "inc", "state", "newsint_c", "relig_church_c",
          "employ_c", "marstat_c", "ownhome_c", "union_c", "has_child_c", "citizen"]


def trait_table(people: pd.DataFrame) -> np.ndarray:
    X = pd.get_dummies(people[TRAITS].astype(str)).astype(float).values
    return np.hstack([np.ones((len(X), 1)), X])


def fill_in(X: np.ndarray, asked: np.ndarray, answers: np.ndarray, strength: float = 1.0) -> np.ndarray:
    ok = ~np.isnan(answers)
    # work in log odds. clip first so a flat 0 or 100 doesn't blow up
    p = np.clip(answers[ok], 0.01, 0.99)
    y = np.log(p / (1 - p))
    A = X[asked[ok]]
    pen = np.full(X.shape[1], strength)
    # no penalty on the intercept
    pen[0] = 0
    beta = np.linalg.solve(A.T @ A + np.diag(pen), A.T @ y)
    return 1 / (1 + np.exp(-(X @ beta)))


def lead(w, p_vote, p_dem) -> float:
    return float(100 * np.sum(w * p_vote * (2 * p_dem - 1)) / np.sum(w * p_vote))
