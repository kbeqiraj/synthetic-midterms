# Step 0b. Early voting by party in every state where it can be measured the same way each year.
# Measure = log of (Dem early ballots / registered Dems) over (Rep early ballots / registered Reps).
# Only steps 7a and 7b use this. The headline number uses North Carolina from step 0.
# The raw files are in early_vote_files/, which is not in the repo.
# Run: python steps/0b_early_vote_states.py

import csv
import json
import math

import pandas as pd

from common import DATA, ROOT

RAW = ROOT / "early_vote_files"
ELECTION_DAY = {2010: "2010-11-02", 2014: "2014-11-04", 2018: "2018-11-06", 2022: "2022-11-08", 2026: "2026-11-03"}
PRESIDENTIAL = {2012: "2012-11-06", 2016: "2016-11-08", 2020: "2020-11-03", 2024: "2024-11-05"}
DAY = {**ELECTION_DAY, **PRESIDENTIAL}
NAMES = {"California": "CA", "Colorado": "CO", "Florida": "FL", "Iowa": "IA", "Maine": "ME", "Nevada": "NV", "Oregon": "OR"}
BAN = {"Calif.": "CA", "Colorado": "CO", "Florida": "FL", "Iowa": "IA", "Maine": "ME", "Nevada": "NV", "Oregon": "OR", "Okla.": "OK",
       "No. Car.": "NC", "Maryland": "MD", "Pennsyl.": "PA", "Penn.": "PA"}
# NC and MD are counted from the states' own files, so the same rule holds every year.
# NC: ballots in by the day before the election. MD: in person early voting.
OWN = {"NC": {2010: (445989, 350237), 2014: (553566, 372948), 2018: (873172, 622135), 2022: (830560, 678279), 2026: (1087549, 739903)},
       "MD": {2014: (189175, 87035), 2018: (423561, 155685), 2022: (220469, 112083), 2026: (365454, 148373)}}
# typed in from the 2020 state pages: date of the last report, Dem ballots, Rep ballots
PAGES_2020 = {"CO": ("2020-11-03", 930805, 822481), "FL": ("2020-11-03", 3548112, 3432696), "IA": ("2020-11-03", 449290, 331802),
              "ME": ("2020-11-02", 237242, 119483), "NC": ("2020-11-02", 1701366, 1443822), "OK": ("2020-11-02", 183899, 205286),
              "OR": ("2020-11-03", 889178, 621802)}
# the states that are usable in each year. LEFT_OUT below says why the others are not
USE = {2010: ["CO", "FL", "IA", "ME", "OR", "NC"],
       2014: ["CA", "CO", "FL", "IA", "ME", "NV", "OR", "NC", "MD"],
       2018: ["CA", "CO", "FL", "IA", "NV", "OR", "OK", "NC", "MD"],
       2022: ["CO", "FL", "IA", "ME", "OR", "PA", "OK", "NC", "MD"],
       2026: ["CO", "FL", "IA", "ME", "OR", "PA", "NC", "MD"],
       2012: ["CO", "FL", "IA", "ME", "OR", "NC"],
       2016: ["CA", "CO", "FL", "IA", "NV", "OR", "NC"],
       2020: ["CO", "FL", "IA", "ME", "OR", "PA", "OK", "NC"],
       2024: ["FL", "IA", "ME", "PA", "NC"]}
LEFT_OUT = {"NV 2010": "mixes counts taken on different dates", "NE 2010": "last report four days before the election",
            "MD 2010": "mixes mail and in person", "PA 2010": "absentee voting needed an excuse then, so it is not the same kind of ballot",
            "ME 2018": "last report four days before the election", "KS 2014": "last report five days before the election",
            "LA 2014": "last report a month before the election", "NE 2018": "last report twelve days before the election",
            "NM 2022": "last report a week before the election", "KY 2022 and 2026": "reports three and four days before the election",
            "OK 2026": "mail ballots only, where 2022 counts mail and in person", "DE 2026": "cannot tell which ballots are counted",
            "MD in the spreadsheets": "mixes mail and in person, so the state's in-person files are used for every year",
            "TX, GA and other states": "no party registration",
            "NV 2012": "last report three days before the election", "CO 2024": "last report by party five days before the election",
            "OR 2024": "no report by party before election day in the collection",
            "MD in presidential years": "the state's in-person files were not collected for those years"}


def number(s: str) -> float:
    return float(s.replace(",", "").replace("%", ""))


def days_before(year: int, date: str) -> int:
    return (pd.Timestamp(DAY[year]) - pd.Timestamp(date)).days


def eve(year: int) -> str:
    return str((pd.Timestamp(DAY[year]) - pd.Timedelta(days=1)).date())


early = {y: {} for y in DAY}

# 2010 and 2014 sheets: party shares of returned ballots, one block of rows per state
for year, date_column in ((2010, 17), (2014, 15)):
    state = None
    for r in list(csv.reader(open(RAW / f"early_vote_{year}_sheet.csv")))[1:]:
        r = r + [""] * 18
        if r[0].strip():
            state, updated = NAMES.get(r[0].strip().split(" (")[0]), r[date_column].strip()
            block = {}
        if state and r[3].strip() in ("Dem", "Rep"):
            block[r[3].strip()] = number(r[4])
            if len(block) == 2:
                m, d, y = updated.split("/")
                early[year][state] = {"dem": block["Dem"], "rep": block["Rep"], "unit": "share of returned ballots",
                                      "as_of": f"{y}-{int(m):02d}-{int(d):02d}", "source": f"US Elections Project {year} spreadsheet"}

state = None
# 2012: same layout, with the date written as day and month
for r in list(csv.reader(open(RAW / "early_vote_2012_sheet.csv")))[1:]:
    r = r + [""] * 14
    if r[0].strip():
        state, updated = {**NAMES, "North Carolina": "NC"}.get(r[0].strip()), r[11].strip()
        block = {}
    if state and r[3].strip() in ("Dem", "Rep"):
        block[r[3].strip()] = number(r[4])
        if len(block) == 2:
            early[2012][state] = {"dem": block["Dem"], "rep": block["Rep"], "unit": "share of returned ballots",
                                  "as_of": str(pd.Timestamp(f"{updated}-2012").date()), "source": "US Elections Project 2012 spreadsheet"}

# 2016 and 2018 sheets give counts
for year, first_row, date_column, dem_column, rep_column in ((2016, 3, 9, 11, 13), (2018, 3, 8, 10, 12)):
    for r in list(csv.reader(open(RAW / f"early_vote_{year}_sheet.csv")))[first_row:]:
        r = r + [""] * 20
        if r[0].strip() in USE[year] and r[dem_column].strip() and r[rep_column].strip():
            m, d = r[date_column].strip().split("/")
            early[year][r[0].strip()] = {"dem": number(r[dem_column]), "rep": number(r[rep_column]), "unit": "ballots",
                                         "as_of": f"{year}-{int(m):02d}-{int(d):02d}", "source": f"US Elections Project {year} spreadsheet"}

for st, (date, d, r) in PAGES_2020.items():
    early[2020][st] = {"dem": d, "rep": r, "unit": "ballots", "as_of": date, "source": "US Elections Project 2020 state page"}

# 2022 to 2026, plus Pennsylvania 2020: last report on or before the day before the election
daily = pd.read_csv(RAW / "ev_state_daily_2026-11-03.csv")
for y in (2020, 2022, 2024, 2026):
    g = daily[(daily.cycle == y) & daily.party_dem.notna() & daily.party_rep.notna() & (daily.date <= eve(y))].sort_values("date").groupby("state").tail(1)
    for r in g.itertuples():
        early[y].setdefault(r.state, {"dem": float(r.party_dem), "rep": float(r.party_rep), "unit": "ballots", "as_of": r.date,
                                      "source": f"ElectIndex collection ({r.source_name})"})
for st, years in OWN.items():
    for y, (d, r) in years.items():
        early[y][st] = {"dem": d, "rep": r, "unit": "ballots", "as_of": eve(y), "source": "state election board files"}

reg = {y: {} for y in DAY}
for y in (2010, 2012, 2014, 2016, 2018, 2020):
    table = json.loads((RAW / f"registration_fall_{y}.json").read_text())
    for name, v in table["rows"].items():
        if name in BAN and v["dem"] and v["rep"]:
            reg[y][BAN[name]] = {"dem": v["dem"], "rep": v["rep"], "source": f"Ballot Access News, fall {y} table"}
r = pd.read_csv(RAW / "party_registration_2026-11-03.csv")
for q in r[r.cycle.isin([2022, 2024, 2026])].itertuples():
    reg[q.cycle][q.state] = {"dem": int(q.reg_dem), "rep": int(q.reg_rep), "as_of": q.as_of_date, "source": "ElectIndex collection, from state reports"}

out = {}
for y in DAY:
    out[y] = {}
    for st in USE[y]:
        e, g = early[y][st], reg[y][st]
        gap = days_before(y, e["as_of"])
        # a reading only counts if the report is from within two days of election day
        assert 0 <= gap <= 2, f"{st} {y}: report is {gap} days before the election"
        measure = math.log((e["dem"] / g["dem"]) / (e["rep"] / g["rep"]))
        out[y][st] = {"early_dem": e["dem"], "early_rep": e["rep"], "unit": e["unit"], "as_of": e["as_of"], "registered_dem": g["dem"],
                      "registered_rep": g["rep"], "measure": measure, "early_source": e["source"], "registration_source": g["source"]}
(DATA / "early_vote_by_state.json").write_text(json.dumps({"measure": "log of (Democratic early ballots / registered Democrats) over (Republican early ballots / registered Republicans)",
                                                          "left_out": LEFT_OUT, "midterms": {str(y): out[y] for y in ELECTION_DAY},
                                                          "presidential_years": {str(y): out[y] for y in PRESIDENTIAL}}, indent=1) + "\n")
for y in sorted(DAY):
    print(y, "midterm     " if y in ELECTION_DAY else "presidential", {st: round(v["measure"], 3) for st, v in out[y].items()})
