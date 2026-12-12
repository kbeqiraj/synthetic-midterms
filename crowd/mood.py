# The mood of the year, as a target for the turnout balance.
# Built only from things known before election day: special elections and early voting.

import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"


def special_election_swing() -> dict[int, float]:
    gov = json.loads((DATA / "governor_races_va_nj.json").read_text())["swing"]
    races = [r for r in json.loads((DATA / "special_elections.json").read_text())["races"] if r["included"]]
    out = {}
    for cycle in sorted({r["cycle"] for r in races}):
        # the VA and NJ governor races from the year before go into the average too
        g = [gov[s][str(cycle - 1)] for s in ("VA", "NJ") if str(cycle - 1) in gov[s]]
        out[cycle] = float(np.mean([r["swing"] for r in races if r["cycle"] == cycle] + g))
    s26 = json.loads((DATA / "special_elections_2026.json").read_text())["swings"]
    out[2026] = float(np.mean([r["swing"] for r in s26]))
    return out


def nc_early_ratio() -> dict[int, float]:
    rows = json.loads((DATA / "nc_early_vote.json").read_text())["midterms"]
    return {int(y): v["early_ratio"] for y, v in rows.items()}


def many_states_change(year: int, how: str = "mean") -> tuple[float, list[str]]:
    rows = json.loads((DATA / "early_vote_by_state.json").read_text())["midterms"]
    now, before = rows.get(str(year), {}), rows.get(str(year - 4), {})
    states = sorted(set(now) & set(before))
    changes = [now[s]["measure"] - before[s]["measure"] for s in states]
    return (float(np.median(changes)) if how == "median" else float(np.mean(changes))) if states else float("nan"), states


# one early vote reading per midterm, from all states at once. each state is measured against
# itself, so what is left is how the years compare. the earliest year is the zero point
def year_readings(up_to: int) -> dict[int, float]:
    rows = json.loads((DATA / "early_vote_by_state.json").read_text())["midterms"]
    obs = [(s, int(y), v["measure"]) for y, block in rows.items() if int(y) <= up_to for s, v in block.items()]
    states = sorted({s for s, _, _ in obs})
    years = sorted({y for _, y, _ in obs})
    A = np.zeros((len(obs), len(states) + len(years) - 1))
    for i, (s, y, _) in enumerate(obs):
        A[i, states.index(s)] = 1.0
        if years.index(y) > 0:
            A[i, len(states) + years.index(y) - 1] = 1.0
    coef = np.linalg.lstsq(A, np.array([m for _, _, m in obs]), rcond=None)[0]
    return {years[0]: 0.0, **{y: float(coef[len(states) + k]) for k, y in enumerate(years[1:])}}


def presidential_year_balance() -> dict[int, float]:
    rows = json.loads((DATA / "presidential_year_balance.json").read_text())["balance"]
    return {int(y): v for y, v in rows.items()}


def change_since_president(year: int) -> tuple[float, list[str]]:
    rows = json.loads((DATA / "early_vote_by_state.json").read_text())
    now, before = rows["midterms"].get(str(year), {}), rows["presidential_years"].get(str(year - 2), {})
    states = sorted(set(now) & set(before))
    return (float(np.mean([now[s]["measure"] - before[s]["measure"] for s in states])) if states else float("nan")), states


# nc_history is the rule the model uses. the other seven are only there for the comparison in step 7
RULES = {"nc_history": "special elections averaged with North Carolina early voting (voter history)",
         "states_alone": "early voting in many states, change since the last midterm, no special elections",
         "states_mean": "special elections averaged with early voting in many states (mean change since the last midterm)",
         "states_median": "special elections averaged with early voting in many states (median change since the last midterm)",
         "all_years_alone": "early voting in many states set against every past midterm, no special elections",
         "all_years": "special elections averaged with early voting in many states set against every past midterm",
         "since_president_alone": "early voting in many states, change since the presidential election two years before, no special elections",
         "since_president": "special elections averaged with early voting in many states (change since the presidential election two years before)"}


def target_balance(year: int, real: dict[int, float], rule: str = "nc_history") -> dict:
    swing, nc = special_election_swing(), nc_early_ratio()
    # never learn from the year being predicted
    learn = [y for y in real if y != year]
    b, a = np.polyfit([swing[y] for y in learn], [np.log(real[y]) for y in learn], 1)
    out = {"from_special_elections": float(np.exp(a + b * swing[year]))}
    early = None
    if year - 4 in real:
        if rule == "nc_history" and year in nc and year - 4 in nc:
            early = float(real[year - 4] * nc[year] / nc[year - 4])
            out["from_nc_early_vote"] = early
        elif rule in ("states_alone", "states_mean", "states_median"):
            change, states = many_states_change(year, "median" if rule == "states_median" else "mean")
            if len(states) >= 5:
                early = float(real[year - 4] * np.exp(change))
                out["from_early_vote_in_states"], out["states"] = early, states
    if rule in ("all_years", "all_years_alone"):
        _, states = many_states_change(year)
        reading = year_readings(year)
        anchors = [y for y in learn if y in reading and y < year]
        if len(states) >= 5 and anchors:
            level = float(np.mean([np.log(real[y]) - reading[y] for y in anchors]))
            early = float(np.exp(level + reading[year]))
            out["from_early_vote_in_states"], out["anchored_on"] = early, anchors
    if rule in ("since_president", "since_president_alone"):
        pres = presidential_year_balance()
        change, states = change_since_president(year)
        usual = [np.log(real[y]) - np.log(pres[y - 2]) - change_since_president(y)[0] for y in learn
                 if y - 2 in pres and len(change_since_president(y)[1]) >= 5]
        if len(states) >= 5 and year - 2 in pres and usual:
            early = float(np.exp(np.log(pres[year - 2]) + change + np.mean(usual)))
            out["from_early_vote_in_states"], out["states"] = early, states
            out["learned_on"] = [y for y in learn if y - 2 in pres and len(change_since_president(y)[1]) >= 5]
    # no early vote reading for this year, so special elections alone
    if early is None:
        out["target"] = out["from_special_elections"]
    elif rule in ("states_alone", "all_years_alone", "since_president_alone"):
        out["target"] = early
    else:
        # average of the two signals, on a log scale
        out["target"] = float(np.sqrt(out["from_special_elections"] * early))
    return out
