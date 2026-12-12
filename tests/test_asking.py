# The saved answers and the spending limit. A stand in replaces the real API, so these cost nothing.

import asyncio
from types import SimpleNamespace

import pytest

from crowd import ask


class StandIn:
    def __init__(self):
        self.calls = 0
        self.messages = self

    async def create(self, **sent):
        self.calls += 1
        text = "answer to " + sent["messages"][0]["content"]
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)],
                               usage=SimpleNamespace(input_tokens=1000, output_tokens=100))


@pytest.fixture
def asker(tmp_path):
    a = ask.Asker(budget=1.0, store=tmp_path / "answers.db")
    a._client = StandIn()
    yield a
    a.db.close()


def test_the_same_question_is_paid_for_once(asker):
    first = asyncio.run(asker.ask("question one", tag="t"))
    again = asyncio.run(asker.ask("question one", tag="t"))
    assert first == again == "answer to question one"
    assert asker._client.calls == 1


def test_a_new_tag_asks_again(asker):
    asyncio.run(asker.ask("question one", tag="first run"))
    asyncio.run(asker.ask("question one", tag="second run"))
    assert asker._client.calls == 2


def test_the_bill_adds_up(asker):
    asker.usage.update(input=1_000_000, output=1_000_000)
    assert asker.cost() == pytest.approx(ask.PRICE["input"] + ask.PRICE["output"])


def test_a_step_stops_at_its_limit(asker):
    asker.budget = 0.0
    asyncio.run(asker.ask("question one"))
    with pytest.raises(ask.OverBudget):
        asyncio.run(asker.ask("question two"))
    # what is already saved stays free
    assert asyncio.run(asker.ask("question one")) == "answer to question one"


def test_answers_come_back_in_the_order_asked(asker):
    questions = [f"question {i}" for i in range(20)]
    answers = asyncio.run(asker.ask_many(questions, news=None, tag="t"))
    assert answers == ["answer to " + q for q in questions]
