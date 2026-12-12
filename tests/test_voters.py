# The voter descriptions and reading the AI's replies. No survey file needed, the people here are made up.

from types import SimpleNamespace

import numpy as np

from crowd import people


def person(**changes):
    base = dict(age=42, gender=2, race=1, state="Ohio", educ=5, employ="Full-Time", faminc="60k - 70k", marstat=1,
                has_child="Yes", ownhome="Own", union=2, relig_church=5, citizen=1, pid7=1, ideo5="Liberal", newsint=1,
                voted_pres_24="Kamala Harris")
    return SimpleNamespace(**{**base, **changes})


def test_reads_a_plain_answer():
    assert people.read_answer('{"p_vote": 80, "p_dem": 35}') == (0.8, 0.35)


def test_reads_an_answer_with_text_around_it():
    reply = 'Here is my answer:\n```json\n{"p_vote": 62.5, "p_dem": 10}\n```'
    assert people.read_answer(reply) == (0.625, 0.1)


def test_anything_over_100_counts_as_100():
    assert people.read_answer('{"p_vote": 150, "p_dem": 100}') == (1.0, 1.0)


def test_half_an_answer_is_no_answer():
    for reply in ('{"p_vote": 80}', "I would rather not say.", ""):
        v, d = people.read_answer(reply)
        assert np.isnan(v) and np.isnan(d)


def test_description_says_who_the_person_is():
    text = people.describe(person())
    assert "woman living in Ohio" in text
    assert "a strong Democrat" in text
    assert "between $60,000 and $70,000 a year" in text
    assert "you voted for Kamala Harris" in text


def test_description_of_someone_who_stayed_home():
    text = people.describe(person(voted_pres_24=None))
    assert "You did not vote in the 2024 presidential election." in text


def test_missing_traits_are_left_out():
    # codes the lookup tables don't know should drop the sentence, not break it
    text = people.describe(person(educ=None, employ="nan", faminc="Prefer not to say", marstat=None))
    assert "None" not in text and "nan" not in text


def test_hidden_description_gives_no_year_away():
    for vote in ("Kamala Harris", "Donald Trump", "Undervote", None):
        hidden = people.hide_the_year(people.describe(person(voted_pres_24=vote)))
        assert "2024" not in hidden and "Harris" not in hidden and "Trump" not in hidden


def test_income_bands():
    assert people.income_band("Less than 10k") == "lt30"
    assert people.income_band("40k - 50k") == "30_50"
    assert people.income_band("150k+") == "120plus"
    assert people.income_band("Prefer not to say") == "refused"
    assert people.income_band(float("nan")) == "missing"
