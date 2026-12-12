# Step 0c. The turnout balance in each presidential year, 2012 to 2024, from checked turnout records.
# Step 7a needs it to read a midterm's early vote against the presidential election two years before.
# Run: python steps/0c_presidential_year_balance.py

import json

import numpy as np
import pandas as pd

from common import DATA
from crowd import people, turnout

out = {}
for year in (2012, 2016, 2020, 2024):
    column, dem, rep = people.PRESIDENT[year - 4]
    d = pd.read_feather(people.SURVEY, columns=["year", "weight", "vv_turnout_gvm", column])
    d = d[(d.year == year) & d.vv_turnout_gvm.notna() & d.weight.notna()]
    vote = d[column].astype(object).fillna("nan").astype(str)
    prev = np.where(vote == dem, "D", np.where(vote == rep, "R", "none"))
    voted = (d.vv_turnout_gvm.astype(str) == "Voted").values.astype(float)
    w = d.weight.values.astype(float)
    out[str(year)] = turnout.balance(voted, w, prev)
    rate = lambda side: np.average(voted[prev == side], weights=w[prev == side])
    print(f"{year}: turnout {100 * rate('D'):.1f}% among people who voted Democratic in {year - 4}, {100 * rate('R'):.1f}% among people who voted "
          f"Republican; balance {out[str(year)]:.3f}  ({(prev == 'D').sum():,} and {(prev == 'R').sum():,} people)")
(DATA / "presidential_year_balance.json").write_text(json.dumps({
    "what": "turnout among people who voted Democratic for president four years before, divided by turnout among people who voted Republican",
    "source": "Cooperative Election Study, turnout checked against official records", "balance": out}, indent=1) + "\n")
