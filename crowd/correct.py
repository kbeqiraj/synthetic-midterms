# The correction for what the AI voters miss, and the simple forecasts the model has to beat.

import json
from pathlib import Path

import numpy as np

from . import history, mood

DATA = Path(__file__).resolve().parent.parent / "data"
# approval levels used in the made up news test
LEVELS = (36, 42, 48, 54, 60)


def ai_swings(w, prev, p_vote, p_dem) -> np.ndarray:
    out = []
    for pv, pd_ in zip(p_vote, p_dem):
        ok = ~np.isnan(pv) & ~np.isnan(pd_)
        v = w[ok] * pv[ok]
        # the made up president is a Republican, so this is the R lead
        lead = 100 * np.sum(v * (1 - 2 * pd_[ok])) / v.sum()
        nobody = 100 * (v[prev[ok] == "R"].sum() - v[prev[ok] == "D"].sum()) / v.sum()
        out.append(lead - nobody)
    return np.array(out)


def fit_line(swings_ai: np.ndarray, line: dict) -> tuple[float, float]:
    usual = [history.usual_swing(a, line) for a in LEVELS]
    b, a = np.polyfit(swings_ai, usual, 1)
    return float(a), float(b)


def actual_2026() -> float:
    r = json.loads((DATA / "results_2026_national.json").read_text())
    d, rep = r["democratic_votes"], r["republican_votes"]
    return 100 * (d - rep) / (d + rep)


# a line through zero: actual minus raw = rate x swing
def shortfall_rate(raw: dict, actual: dict, swing: dict, years) -> float:
    return float(sum((actual[y] - raw[y]) * swing[y] for y in years) / sum(swing[y] ** 2 for y in years))


def baselines() -> dict[str, float]:
    polls = json.loads((DATA / "polls_2026.json").read_text())["generic_ballot_two_party_margin"]
    line = history.approval_line()
    sig = mood.special_election_swing()
    past = (2010, 2014, 2018, 2022)
    b, a = np.polyfit([sig[y] for y in past], [history.house_lead(y) for y in past], 1)
    return {"Polls (average of five trackers)": float(polls),
            "Special elections only": float(a + b * sig[2026]),
            "The usual midterm swing": history.house_lead(2024) - line["mean_swing"],
            "Same as 2022": history.house_lead(2022)}


def past_polls() -> dict[int, float]:
    rows = json.loads((DATA / "polls_past_midterms.json").read_text())["midterms"]
    return {int(y): 100 * (v["democrats"] - v["republicans"]) / (v["democrats"] + v["republicans"]) for y, v in rows.items()}
