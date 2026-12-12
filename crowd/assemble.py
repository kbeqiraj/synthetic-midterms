# Puts the pieces together for one election year: the people, who shows up, how they vote.

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import mood, people, spread, turnout

RESULTS = Path(__file__).resolve().parent.parent / "results"
PAST_MIDTERMS = (2010, 2014, 2018, 2022)


def setup(year: int, rule: str = "nc_history") -> dict:
    # a past year is handled as if it hasn't happened yet, so nothing here learns from it
    past = tuple(y for y in PAST_MIDTERMS if y != year)
    d = people.load(year - 2, past)
    rows = np.flatnonzero((d.role == "pool").values)
    pool = d.iloc[rows]
    w, prev = pool.weight.values.astype(float), pool.prev.values
    real = {y: turnout.real_balance(d, y) for y in past}
    aim = mood.target_balance(year, real, rule)
    habit = turnout.Habit(d, past).chance(rows)
    return {"year": year, "pool": pool, "w": w, "prev": prev, "aim": aim, "habit": habit, "real": real, "X": spread.trait_table(pool),
            "turnout": turnout.set_balance(habit, w, prev, aim["target"])}


def with_rule(s: dict, rule: str) -> dict:
    aim = mood.target_balance(s["year"], s["real"], rule)
    return {**s, "aim": aim, "turnout": turnout.set_balance(s["habit"], s["w"], s["prev"], aim["target"])}


# practice runs use the turnout that really happened, so whatever gap is left is about the vote
# and not about turnout
def with_real_turnout(s: dict, real_balance: float) -> dict:
    return {**s, "aim": {"target": real_balance}, "turnout": turnout.set_balance(s["habit"], s["w"], s["prev"], real_balance)}


def read_run(s: dict, file: str) -> tuple[dict, np.ndarray, np.ndarray]:
    run = json.loads((RESULTS / file).read_text())
    asked = pd.Index(s["pool"].case_id.astype(str)).get_indexer(run["case_ids"])
    assert (asked >= 0).all(), "a voter in the run is not in the survey"
    return run, asked, np.array([people.read_answer(a) for a in run["answers"]])


def raw_lead(s: dict, asked: np.ndarray, got: np.ndarray, turnout_chance: np.ndarray | None = None) -> float:
    p_dem = spread.fill_in(s["X"], asked, got[:, 1])
    return spread.lead(s["w"], s["turnout"] if turnout_chance is None else turnout_chance, p_dem)
