# Past House results, and how the president's party usually does in a midterm.

import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"


def house_lead(year: int) -> float:
    h = json.loads((DATA / "house_vote_history.json").read_text())
    d, r = h["dem_pct"][str(year)], h["rep_pct"][str(year)]
    return 100 * (d - r) / (d + r)


def midterms() -> dict[int, dict]:
    h = json.loads((DATA / "house_vote_history.json").read_text())
    approval = json.loads((DATA / "approval_history.json").read_text())["approval"]
    out = {}
    for y, a in approval.items():
        y = int(y)
        # swing is measured from the president's party's side
        sign = 1 if h["president_party_at_midterm"][str(y)] == "D" else -1
        out[y] = {"approval": a, "swing": sign * (house_lead(y) - house_lead(y - 2))}
    return out


def approval_line(rows: dict | None = None) -> dict:
    rows = rows or midterms()
    x = np.array([v["approval"] for v in rows.values()], float)
    y = np.array([v["swing"] for v in rows.values()], float)
    return {"slope": float(np.polyfit(x, y, 1)[0]), "mean_swing": float(y.mean()), "mean_approval": float(x.mean())}


def usual_swing(approval: float, line: dict) -> float:
    return line["mean_swing"] + line["slope"] * (approval - line["mean_approval"])
