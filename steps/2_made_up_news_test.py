# Step 2. How do the AI voters react to how the president is doing?
# 600 voters with nothing that dates them read the same quiet, made up news for an unnamed midterm
# year with a Republican president. The only line that changes is his approval: 36, 42, 48, 54 or 60.
# Then compare with how much the president's party usually loses at each approval level.
# This is a check on the AI voters. It does not feed the final number.
# Costs money. Run: python steps/2_made_up_news_test.py --run

import argparse
import asyncio

import numpy as np

from common import save
from crowd import correct, history, people
from crowd.ask import Asker

VOTERS, SEED, LIMIT = 600, 11, 16.0

# boring on purpose. the approval line is the only thing that moves
NEWS = [
    ("July", "Congress passes a bipartisan bill to fund highway and bridge repairs, and the President (a Republican) signs it."),
    ("July", "The Federal Reserve leaves interest rates unchanged, saying the economy is growing at a moderate pace."),
    ("July", "A heat wave strains power grids in several Western states; utilities ask customers to conserve electricity."),
    ("August", "The monthly jobs report shows unemployment little changed, with modest job gains across most industries."),
    ("August", "Lawmakers from both parties hold hearings on rising prescription drug prices but no bill advances."),
    ("August", "A hurricane damages coastal communities in a Southern state; Congress approves emergency aid."),
    ("September", "Congress passes a short-term funding measure to keep the government open into December."),
    ("September", "The Supreme Court begins its new term with cases on federal agency powers and free speech online."),
    ("September", "Inflation figures show prices rising at about the same pace as earlier in the year."),
    ("October", "Candidates for the House and Senate hold debates across the country ahead of the midterm election."),
    ("October", "National polls this month show the President's job approval rating at {A}%, with {D}% disapproving."),
    ("October", "Early voting begins in many states; election officials report steady turnout so far."),
]


# approve and disapprove always add up to 96
def made_up_news(approval: int) -> str:
    return ("The following is a list of news events in the United States between July and late October of this year, in date "
            "order. The President, a Republican, is in the second year of his term. It describes what is happening in the months "
            "before the midterm election.\n\n" + "\n".join(f"{m}: {t.format(A=approval, D=96 - approval)}" for m, t in NEWS))


def pick_voters():
    pool = people.load()
    rows = np.sort(np.random.default_rng(SEED).choice(len(pool), VOTERS, replace=False))
    sample = pool.iloc[rows]
    questions = [people.QUESTION.format(person=people.hide_the_year(people.describe(r)), when="in early November") for r in sample.itertuples()]
    return sample, questions


async def main():
    sample, questions = pick_voters()
    w, prev = sample.weight.values.astype(float), sample.prev.values
    ai = Asker(budget=LIMIT)
    p_vote, p_dem, raw = [], [], {}
    for level in correct.LEVELS:
        answers = await ai.ask_many(questions, made_up_news(level), tag=f"made-up-{level}")
        got = np.array([people.read_answer(a) for a in answers])
        p_vote.append(got[:, 0])
        p_dem.append(got[:, 1])
        raw[level] = answers
        print(f"approval {level}%: {int((~np.isnan(got[:, 1])).sum())} of {VOTERS} answers read; spent ${ai.cost():.2f}", flush=True)
    p_vote, p_dem = np.array(p_vote), np.array(p_dem)
    line = history.approval_line()
    swings = correct.ai_swings(w, prev, p_vote, p_dem)
    usual = [history.usual_swing(a, line) for a in correct.LEVELS]
    a, b = correct.fit_line(swings, line)
    print("\napproval   AI voters' swing   usual swing in history   (president's party, points)")
    for level, s, u in zip(correct.LEVELS, swings, usual):
        print(f"  {level}%        {s:+6.1f}              {u:+6.1f}")
    ai_slope = float(np.polyfit(correct.LEVELS, swings, 1)[0])
    print(f"\nper approval point: AI {ai_slope:.2f}, history {line['slope']:.2f}")
    print(f"correction line: usual swing = {a:+.2f} + {b:.2f} x AI swing")
    save("2_made_up_news.json", {"voters": VOTERS, "seed": SEED, "levels": list(correct.LEVELS), "case_ids": sample.case_id.astype(str).tolist(),
                                 "ai_swing": swings.tolist(), "usual_swing": usual, "ai_slope": ai_slope, "history": line, "a": a, "b": b,
                                 "p_vote": p_vote.tolist(), "p_dem": p_dem.tolist(), "raw_answers": raw,
                                 "cost_usd": round(ai.cost(), 3), "usage": ai.usage})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    if not ap.parse_args().run:
        _, q = pick_voters()
        raise SystemExit(f"Example question:\n{q[0]}\n\nThis step makes {VOTERS * len(correct.LEVELS):,} paid AI calls (limit ${LIMIT:.0f}). Add --run to go ahead.")
    asyncio.run(main())
