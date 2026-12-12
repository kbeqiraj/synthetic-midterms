# Step 3. Practice runs on the four past midterms, 2,000 voters each, with that year's news.
# The AI has read about these elections, so this is not a fair test of it. The runs are only used
# to learn the correction rate in step 5.
# Costs money. Run: python steps/3_practice_runs.py --run

import argparse
import asyncio

import numpy as np

from common import ELECTION_DAY, PAST_MIDTERMS, news, save
from crowd import people
from crowd.ask import Asker

VOTERS, LIMIT = 2000, 20.0


def pick_voters(year: int):
    pool = people.load(year - 2)
    # the year is the seed, so each run draws its own people
    rows = np.sort(np.random.default_rng(year).choice(len(pool), VOTERS, replace=False))
    sample = pool.iloc[rows]
    questions = [people.QUESTION.format(person=people.describe(r, year - 2), when=f"on {ELECTION_DAY[year]}") for r in sample.itertuples()]
    return sample, questions


async def main():
    ai = Asker(budget=LIMIT)
    for year in PAST_MIDTERMS:
        sample, questions = pick_voters(year)
        answers = await ai.ask_many(questions, news(year), tag=f"practice-{year}")
        got = np.array([people.read_answer(a) for a in answers])
        print(f"{year}: {int((~np.isnan(got[:, 1])).sum()):,} of {VOTERS:,} answers read; spent ${ai.cost():.2f}", flush=True)
        save(f"3_practice_{year}.json", {"year": year, "voters": VOTERS, "seed": year, "election_day": ELECTION_DAY[year],
                                         "case_ids": sample.case_id.astype(str).tolist(), "answers": answers})
    save("3_practice_cost.json", {"cost_usd": round(ai.cost(), 3), "usage": ai.usage})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    if not ap.parse_args().run:
        _, q = pick_voters(2010)
        raise SystemExit(f"Example question:\n{q[0]}\n\nThis step makes {VOTERS * len(PAST_MIDTERMS):,} paid AI calls (limit ${LIMIT:.0f}). Add --run to go ahead.")
    asyncio.run(main())
