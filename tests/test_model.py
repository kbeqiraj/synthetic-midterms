# The math of the model on small made up inputs, where the right answer is known ahead of time.

import numpy as np
import pytest

from crowd import correct, history, mood, spread, turnout

# made up turnout balances. the real ones come from the survey, which is not in the repo
BALANCES = {2010: 0.90, 2014: 0.95, 2018: 1.10, 2022: 1.00}


def crowd(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    habit = rng.uniform(0.1, 0.9, n)
    weight = rng.uniform(0.5, 2.0, n)
    prev = rng.choice(np.array(["D", "R", "other", "none"], dtype=object), n)
    return habit, weight, prev


def test_balance_by_hand():
    p = np.array([0.8, 0.4, 0.1])
    w = np.array([1.0, 1.0, 5.0])
    prev = np.array(["D", "R", "none"], dtype=object)
    assert turnout.balance(p, w, prev) == pytest.approx(2.0)


def test_dial_hits_the_target():
    habit, w, prev = crowd()
    for target in (0.8, 1.0, 1.25):
        p = turnout.set_balance(habit, w, prev, target)
        assert turnout.balance(p, w, prev) == pytest.approx(target, abs=1e-6)


def test_dial_only_moves_the_two_sides():
    habit, w, prev = crowd()
    p = turnout.set_balance(habit, w, prev, 1.25)
    rest = (prev != "D") & (prev != "R")
    assert np.allclose(p[rest], habit[rest])
    assert (p[prev == "D"] > habit[prev == "D"]).all()
    assert (p[prev == "R"] < habit[prev == "R"]).all()


def test_target_is_the_average_of_the_two_signals():
    aim = mood.target_balance(2026, BALANCES)
    assert aim["target"] == pytest.approx(np.sqrt(aim["from_special_elections"] * aim["from_nc_early_vote"]))


def test_target_never_sees_the_year_it_predicts():
    # change the 2018 balance and the 2018 target must not move
    changed = {**BALANCES, 2018: 3.0}
    assert mood.target_balance(2018, changed)["target"] == pytest.approx(mood.target_balance(2018, BALANCES)["target"])


def test_no_early_vote_means_special_elections_alone():
    # 2014 has no balance from four years before to build on
    aim = mood.target_balance(2014, {y: b for y, b in BALANCES.items() if y != 2010})
    assert aim["target"] == aim["from_special_elections"]


def test_lead_by_hand():
    w = np.array([1.0, 1.0, 2.0])
    p_vote = np.array([1.0, 0.5, 1.0])
    p_dem = np.array([1.0, 0.0, 0.5])
    # D gets 1 + 0 + 1 = 2 votes, R gets 0 + 0.5 + 1 = 1.5
    assert spread.lead(w, p_vote, p_dem) == pytest.approx(100 * 0.5 / 3.5)


def test_someone_who_stays_home_does_not_move_the_lead():
    w, p_vote, p_dem = np.array([1.0, 1.0]), np.array([0.9, 0.6]), np.array([0.7, 0.2])
    with_one_more = spread.lead(np.append(w, 9.0), np.append(p_vote, 0.0), np.append(p_dem, 1.0))
    assert with_one_more == pytest.approx(spread.lead(w, p_vote, p_dem))


def two_kinds_of_people():
    # 500 of each kind, and only the first 200 of each get asked
    kind = np.repeat([0, 1], 500)
    X = np.column_stack([np.ones(1000), kind == 0, kind == 1]).astype(float)
    asked = np.concatenate([np.arange(0, 200), np.arange(500, 700)])
    answers = np.where(kind[asked] == 0, 0.8, 0.2)
    return kind, X, asked, answers


def test_answers_carry_over_to_people_who_were_not_asked():
    kind, X, asked, answers = two_kinds_of_people()
    p = spread.fill_in(X, asked, answers)
    assert np.allclose(p[kind == 0], 0.8, atol=0.01)
    assert np.allclose(p[kind == 1], 0.2, atol=0.01)


def test_unreadable_answers_are_skipped():
    kind, X, asked, answers = two_kinds_of_people()
    answers[::10] = np.nan
    p = spread.fill_in(X, asked, answers)
    assert not np.isnan(p).any()
    assert np.allclose(p[kind == 0], 0.8, atol=0.01)


def test_shortfall_rate_finds_a_rate_i_planted():
    swing = {2010: 4.0, 2014: -2.0, 2018: 6.0}
    raw = {2010: 1.0, 2014: 3.0, 2018: -5.0}
    actual = {y: raw[y] + 0.5 * swing[y] for y in swing}
    assert correct.shortfall_rate(raw, actual, swing, swing) == pytest.approx(0.5)


def test_usual_swing_follows_the_approval_line():
    # three made up midterms that sit exactly on a line
    rows = {1: {"approval": 40, "swing": -10.0}, 2: {"approval": 50, "swing": -6.0}, 3: {"approval": 60, "swing": -2.0}}
    line = history.approval_line(rows)
    assert line["slope"] == pytest.approx(0.4)
    assert history.usual_swing(50, line) == pytest.approx(-6.0)
    assert history.usual_swing(45, line) == pytest.approx(-8.0)
