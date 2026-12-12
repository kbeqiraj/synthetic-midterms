# Step 8. What do the AI voters add? Same people, same turnout model, same mood rule, same kind of
# correction. Only the vote changes: the AI's answers are swapped for a plain rule.
#   last vote  everyone votes for the party they picked for president last time, the rest split evenly
#   party      Democrats and leaners vote Democratic, Republicans and leaners Republican, the rest split evenly
# It also takes the 1,000 voters who answered both with and without the news and compares the two.
# I added this after the run. It is not part of the locked method. No AI calls.
# Run: python steps/8_what_the_ai_adds.py

import numpy as np

from common import save
from crowd import assemble, correct, history, mood, people, spread

PAST = assemble.PAST_MIDTERMS
swing = mood.special_election_swing()
actual = {y: history.house_lead(y) for y in PAST}
result = correct.actual_2026()

S = {y: assemble.setup(y) for y in (*PAST, 2026)}
real = S[2026]["real"]
# the past years again with the turnout that really happened, same as step 5
R = {y: assemble.with_real_turnout(S[y], real[y]) for y in PAST}


def ai_voters(s, y):
    _, asked, got = assemble.read_run(s, f"3_practice_{y}.json" if y != 2026 else "4_answers_2026.json")
    return spread.fill_in(s["X"], asked, got[:, 1])


def last_vote(s, y):
    return np.where(s["prev"] == "D", 1.0, np.where(s["prev"] == "R", 0.0, 0.5))


def party(s, y):
    # on the seven point scale 1 to 3 are Democrats and leaners, 5 to 7 Republicans and leaners
    pid = s["pool"].pid7.astype(float).values
    return np.where(pid <= 3, 1.0, np.where((pid >= 5) & (pid <= 7), 0.0, 0.5))


def whole_model(vote):
    p = {y: vote(S[y], y) for y in S}
    raw = {y: spread.lead(S[y]["w"], S[y]["turnout"], p[y]) for y in S}
    practice = {y: spread.lead(R[y]["w"], R[y]["turnout"], p[y]) for y in PAST}
    rate = correct.shortfall_rate(practice, actual, swing, PAST)
    # a past year is scored with the rate learned from the other three, same as step 5
    past = {y: raw[y] + correct.shortfall_rate(practice, actual, swing, [o for o in PAST if o != y]) * swing[y] - actual[y] for y in PAST}
    full = raw[2026] + rate * swing[2026]
    return {"no_correction": raw[2026], "rate": rate, "added": rate * swing[2026], "full_model": full, "miss": full - result,
            "past_misses": past, "past_average_miss": float(np.mean([abs(v) for v in past.values()]))}


rules = {"AI voters (the model)": ai_voters, "Plain rule: last presidential vote": last_vote, "Plain rule: party": party}
models = {name: whole_model(vote) for name, vote in rules.items()}

# the news, on the 1,000 voters who were asked both ways
s = S[2026]
run, asked, got = assemble.read_run(s, "4_answers_2026.json")
pos = np.array(run["no_news_positions"])
plain = np.array([people.read_answer(a) for a in run["no_news_answers"]])
lead_from = lambda who, answers: spread.lead(s["w"], s["turnout"], spread.fill_in(s["X"], who, answers))
news = {"Plain rule: last presidential vote": models["Plain rule: last presidential vote"]["no_correction"],
        "AI voters without the news (1,000)": lead_from(asked[pos], plain[:, 1]),
        "AI voters with the news (the same 1,000)": lead_from(asked[pos], got[pos, 1]),
        "AI voters with the news (all 6,000)": lead_from(asked, got[:, 1])}

print(f"2026 actual: {result:+.2f}\n")
print("BEFORE ANY CORRECTION (2026, Democratic lead in points)")
for name, x in news.items():
    print(f"  {name:<44}{x:>+7.2f}   miss {x - result:+6.2f}")
print("\nWITH THE CORRECTION")
print(f"  {'':<38}{'added':>7}{'2026':>8}{'miss':>7}   |{'2010':>6}{'2014':>6}{'2018':>6}{'2022':>6}{'past avg':>10}")
for name, m in models.items():
    print(f"  {name:<38}{m['added']:>+7.2f}{m['full_model']:>+8.2f}{m['miss']:>+7.2f}   |"
          + "".join(f"{m['past_misses'][y]:>+6.1f}" for y in PAST) + f"{m['past_average_miss']:>10.2f}")
save("8_what_the_ai_adds.json", {"actual": result, "before_correction": news, "with_correction": models})
