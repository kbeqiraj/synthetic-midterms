# The people. Real respondents from the Cooperative Election Study, each turned into a short
# description the AI answers as. For an election in year Y they come from the survey two years earlier.

import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SURVEY = ROOT / "survey" / "cumulative_2006-2025.feather"

# names are spelled the way the survey file spells them
PRESIDENT = {2008: ("voted_pres_08", "Barack Obama", "John McCain"), 2012: ("voted_pres_12", "Barack Obama", "Mitt Romney"),
             2016: ("voted_pres_16", "Hilary Clinton", "Donald Trump"), 2020: ("voted_pres_20", "Joe Biden", "Donald Trump"),
             2024: ("voted_pres_24", "Kamala Harris", "Donald Trump")}
EXTRA = ["newsint", "ownhome", "marstat", "relig_church", "union", "has_child", "employ"]
BASIC = ["year", "case_id", "weight", "vv_turnout_gvm", "age", "gender", "race", "educ", "faminc", "pid3", "state", "pid7", "ideo5", "citizen"]
AGE_EDGES = [17, 24, 29, 39, 49, 64, 74, 120]
AGE_LABELS = ["18-24", "25-29", "30-39", "40-49", "50-64", "65-74", "75+"]
PARTY = {1: "Democrat", 2: "Republican", 3: "Independent", 4: "Other", 5: "Not sure"}


def income_band(s) -> str:
    s = str(s)
    if s in ("nan", "None"):
        return "missing"
    if "Prefer" in s:
        return "refused"
    if "Less" in s:
        return "lt30"
    m = re.search(r"(\d+)", s)
    if not m:
        return "other"
    k = int(m.group(1))
    return "lt30" if k < 30 else "30_50" if k < 50 else "50_80" if k < 80 else "80_120" if k < 120 else "120plus"


def last_president_year(year: int) -> int:
    return year if year in PRESIDENT else year - 2


def load(pool_year: int = 2024, past_midterms: tuple = ()) -> pd.DataFrame:
    cols = BASIC + EXTRA + sorted({PRESIDENT[last_president_year(y)][0] for y in (pool_year, *past_midterms)})
    d = pd.read_feather(SURVEY, columns=cols)
    past = d[d.year.isin(past_midterms) & d.vv_turnout_gvm.notna() & d.weight.notna()].copy()
    past["role"] = "past"
    pool = d[(d.year == pool_year) & d.weight.notna()].copy()
    pool["role"] = "pool"
    # the survey is two years old by election day
    pool["age"] = pool["age"] + 2
    d = pd.concat([past, pool], ignore_index=True)
    d["voted"] = (d.vv_turnout_gvm.astype(str) == "Voted").astype(float)
    prev = np.full(len(d), "none", dtype=object)
    for y in (pool_year, *past_midterms):
        col, dem, rep = PRESIDENT[last_president_year(y)]
        m = (d.year == y).values
        # no answer to the vote question means the person did not vote
        v = d.loc[m, col].astype(object).fillna("nan").astype(str)
        prev[m] = np.where(v == dem, "D", np.where(v == rep, "R", np.where(v.isin(["nan", "None"]), "none", "other")))
    d["prev"] = prev
    d["age_b"] = pd.cut(d.age, AGE_EDGES, labels=AGE_LABELS).astype(str)
    d["sex"] = d.gender.map({1: "male", 2: "female"}).fillna("missing")
    d["race_c"] = d.race.astype("Int64").astype(str)
    d["educ_c"] = d.educ.astype("Int64").astype(str)
    d["inc"] = d.faminc.map(income_band).astype(str)
    d["party"] = d.pid3.map(PARTY).fillna("missing")
    for c in EXTRA:
        d[c + "_c"] = d[c].astype(str).replace({"nan": "missing", "None": "missing", "<NA>": "missing"})
    return d


RACE = {1: "white", 2: "Black", 3: "Hispanic", 4: "Asian American", 5: "Native American", 6: "mixed-race", 7: "", 8: "Middle Eastern"}
EDUC = {1: "did not finish high school", 2: "a high school graduate", 3: "have some college but no degree", 4: "have a two-year degree",
        5: "have a four-year college degree", 6: "have a postgraduate degree"}
PID7 = {1: "a strong Democrat", 2: "a Democrat, though not a strong one", 3: "an independent who leans Democratic", 4: "an independent",
        5: "an independent who leans Republican", 6: "a Republican, though not a strong one", 7: "a strong Republican",
        8: "not sure which party you identify with"}
IDEO = {"Very Liberal": "very liberal", "Liberal": "liberal", "Moderate": "moderate", "Conservative": "conservative",
        "Very Conservative": "very conservative"}
NEWS = {1: "most of the time", 2: "some of the time", 3: "only now and then", 4: "hardly at all"}
CHURCH = {1: "You attend religious services more than once a week.", 2: "You attend religious services once a week.",
          3: "You attend religious services once or twice a month.", 4: "You attend religious services a few times a year.",
          5: "You seldom attend religious services.", 6: "You never attend religious services."}
MARRIED = {1: "You are married", 2: "You are separated", 3: "You are divorced", 4: "You are widowed", 5: "You have never married",
           6: "You live with a domestic partner"}
JOB = {"Full-Time": "work full-time", "Part-Time": "work part-time", "Retired": "are retired", "Unemployed": "are unemployed",
       "Homemaker": "are a homemaker", "Permanently Disabled": "are permanently disabled", "Student": "are a student",
       "Temporarily Laid Off": "are temporarily laid off"}


def _num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def describe(r, president_year: int = 2024) -> str:
    sex = {1: "man", 2: "woman"}.get(_num(r.gender), "person")
    race = RACE.get(_num(r.race), "")
    parts = [f"You are a {_num(r.age)}-year-old {race + ' ' if race else ''}{sex} living in {r.state}."]
    school, job = EDUC.get(_num(r.educ)), JOB.get(str(r.employ))
    if school:
        parts.append(f"You {'are ' if school.startswith('a ') else ''}{school}.")
    if job:
        parts.append(f"You {job}.")
    inc = str(r.faminc)
    if inc not in ("nan", "None", "Prefer not to say"):
        money = lambda x: "$" + x.strip().replace("k", ",000")
        if inc.startswith("Less than"):
            txt = "less than " + money(inc.replace("Less than", ""))
        elif inc.endswith("+"):
            txt = money(inc[:-1]) + " or more"
        elif " - " in inc:
            lo, hi = inc.split(" - ")
            txt = f"between {money(lo)} and {money(hi)}"
        else:
            txt = None
        if txt:
            parts.append(f"Your family income is {txt} a year.")
    m = MARRIED.get(_num(r.marstat))
    if m:
        parts.append(m + (", with children under 18." if str(r.has_child) == "Yes" else "."))
    if str(r.ownhome) in ("Own", "Rent"):
        parts.append(f"You {'own' if r.ownhome == 'Own' else 'rent'} your home.")
    if _num(r.union) == 1:
        parts.append("You are a union member.")
    church = CHURCH.get(_num(r.relig_church))
    if church:
        parts.append(church)
    if _num(r.citizen) == 2:
        parts.append("You are not a U.S. citizen.")
    pid, ideo = PID7.get(_num(r.pid7)), IDEO.get(str(r.ideo5))
    pol = f"Politically, you consider yourself {pid}" if pid else "Politically"
    parts.append(pol + (f" and describe your views as {ideo}." if ideo else "."))
    news = NEWS.get(_num(r.newsint))
    if news:
        parts.append(f"You follow what is going on in government and public affairs {news}.")
    v = str(getattr(r, PRESIDENT[president_year][0]))
    if v in ("nan", "None"):
        parts.append(f"You did not vote in the {president_year} presidential election.")
    elif v in ("Undervote", "Not Sure"):
        parts.append(f"You voted in {president_year} but not for president.")
    else:
        v = {"Other": "a third-party candidate", "Hilary Clinton": "Hillary Clinton"}.get(v, v)
        parts.append(f"In the {president_year} presidential election you voted for {v}.")
    return " ".join(parts)


# for the made up news test, nothing in the description can give the year away
def hide_the_year(text: str) -> str:
    text = text.replace("voted for Kamala Harris", "voted for the Democratic candidate")
    text = text.replace("voted for Donald Trump", "voted for the Republican candidate")
    text = text.replace("the 2024 presidential election", "the last presidential election")
    text = text.replace("voted in 2024 but", "voted in the last presidential election but")
    assert "2024" not in text and "Trump" not in text and "Harris" not in text, text
    return text


QUESTION = """You are answering a short survey. Answer as the person described, not as an assistant.
{person}
The general election for the U.S. House of Representatives is {when}.
On a scale of 0 to 100, what is the chance you vote in that election? And if you do vote, what is the chance you vote for the Democratic candidate rather than the Republican candidate in your district?
Reply with JSON only and nothing else: {{"p_vote": 0, "p_dem": 0}}"""


# returns (chance of voting, chance of voting Democratic), each 0 to 1. NaN if the reply can't be read
def read_answer(text: str) -> tuple[float, float]:
    v = re.search(r'"p_vote"\s*:\s*([0-9.]+)', text)
    d = re.search(r'"p_dem"\s*:\s*([0-9.]+)', text)
    if not (v and d):
        return float("nan"), float("nan")
    return min(float(v.group(1)), 100.0) / 100, min(float(d.group(1)), 100.0) / 100
