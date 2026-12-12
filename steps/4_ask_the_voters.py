# Step 4. The main run. 6,000 voters read the real news from July to November 1, 2026 and say how
# likely they are to vote and how likely to vote Democratic. 1,000 of them also answer without
# the news. This step never opens the election result.
# Costs money. Run: python steps/4_ask_the_voters.py --run

import argparse
import asyncio

import numpy as np

from common import ELECTION_DAY, news_2026, save
from crowd import people
from crowd.ask import Asker

VOTERS, NO_NEWS, SEED, LIMIT = 6000, 1000, 3, 50.0


def pick_voters():
    pool = people.load()
    rng = np.random.default_rng(SEED)
    rows = np.sort(rng.choice(len(pool), VOTERS, replace=False))
    # positions inside the 6,000, not row numbers in the survey
    no_news = np.sort(rng.choice(VOTERS, NO_NEWS, replace=False))
    sample = pool.iloc[rows]
    questions = [people.QUESTION.format(person=people.describe(r), when=f"on {ELECTION_DAY[2026]}") for r in sample.itertuples()]
    return sample, questions, no_news


async def main():
    sample, questions, no_news = pick_voters()
    ai = Asker(budget=LIMIT)
    news = news_2026()
    # 20 answers first, to see what one costs before paying for all of them
    trial = await ai.ask_many(questions[:20], news, tag="main")
    saving_the_news = ai.usage["cache_write"] * 5.0 / 1e6
    per_call = (ai.cost() - saving_the_news) / max(ai.usage["calls"], 1)
    print(f"first 20 answers: {trial[:3]} ... ${per_call:.4f} per answer, about ${per_call * (VOTERS + NO_NEWS):.0f} for the full run", flush=True)
    if per_call * (VOTERS + NO_NEWS) > LIMIT:
        raise SystemExit("The full run would go over the limit. Stopping.")
    answers = await ai.ask_many(questions, news, tag="main")
    print(f"with the news: {len(answers):,} answers; spent ${ai.cost():.2f}", flush=True)
    plain = await ai.ask_many([questions[i] for i in no_news], None, tag="main-no-news")
    got = np.array([people.read_answer(a) for a in answers])
    print(f"without the news: {len(plain):,} answers; spent ${ai.cost():.2f}")
    print(f"answers read: {int((~np.isnan(got[:, 1])).sum()):,} of {VOTERS:,}; refused {sum(a == '<REFUSED>' for a in answers)}")
    save("4_answers_2026.json", {"voters": VOTERS, "seed": SEED, "election_day": ELECTION_DAY[2026], "case_ids": sample.case_id.astype(str).tolist(),
                                 "answers": answers, "no_news_positions": no_news.tolist(), "no_news_answers": plain,
                                 "cost_usd": round(ai.cost(), 3), "usage": ai.usage})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    if not ap.parse_args().run:
        _, q, _ = pick_voters()
        raise SystemExit(f"Example question:\n{q[0]}\n\nThis step makes {VOTERS + NO_NEWS:,} paid AI calls (limit ${LIMIT:.0f}). Add --run to go ahead.")
    asyncio.run(main())
