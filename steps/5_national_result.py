# Step 5. The national number. No AI calls.
# 1. who shows up: the turnout model, with the mood set from special elections and NC early voting
# 2. how they vote: the AI voters' answers, spread to everyone in the survey
# 3. the correction: the gap between the practice runs and the real results, per point of special
#    election swing, times the 2026 swing
# Everything is learned from 2010 to 2022. The 2026 result is only read at the end, to score.
# Run: python steps/5_national_result.py

import numpy as np

from common import save, show_lead
from crowd import assemble, correct, history, mood, people, spread

DRAWS, SEED = 300, 5
PAST = assemble.PAST_MIDTERMS
swing = mood.special_election_swing()

s = assemble.setup(2026)
real = s["real"]

# past midterms, two leads each:
#   raw       turnout from the mood rule, as it would have been set before that election
#   practice  turnout set to what really happened, used to learn the correction rate
S, R, runs, raw, practice, actual = {}, {}, {}, {}, {}, {}
for y in PAST:
    S[y] = assemble.setup(y)
    R[y] = assemble.with_real_turnout(S[y], real[y])
    _, asked, got = assemble.read_run(S[y], f"3_practice_{y}.json")
    runs[y] = (asked, got)
    raw[y], practice[y], actual[y] = assemble.raw_lead(S[y], asked, got), assemble.raw_lead(R[y], asked, got), history.house_lead(y)
rate = correct.shortfall_rate(practice, actual, swing, PAST)

# scoring a past year: the rate is learned from the other three
past_test, polls = {}, correct.past_polls()
for y in PAST:
    others = [o for o in PAST if o != y]
    r = correct.shortfall_rate(practice, actual, swing, others)
    b, a = np.polyfit([swing[o] for o in others], [actual[o] for o in others], 1)
    past_test[y] = {"actual": actual[y], "ai_voters_and_turnout": raw[y], "full_model": raw[y] + r * swing[y], "polls": polls[y],
                    "special_elections_only": float(a + b * swing[y]), "turnout_balance_aimed": S[y]["aim"]["target"],
                    "turnout_balance_real": real[y], "practice_run_with_real_turnout": practice[y]}

# 2026
run, asked, got = assemble.read_run(s, "4_answers_2026.json")
raw_2026 = assemble.raw_lead(s, asked, got)
forecast = raw_2026 + rate * swing[2026]
result = correct.actual_2026()

# how sure is this? first, redraw the voters asked, in 2026 and in every practice run
rng = np.random.default_rng(SEED)
draws = []
for _ in range(DRAWS):
    raw_b = {}
    for y in PAST:
        a_y, g_y = runs[y]
        k = rng.integers(0, len(a_y), len(a_y))
        raw_b[y] = assemble.raw_lead(R[y], a_y[k], g_y[k])
    k = rng.integers(0, len(asked), len(asked))
    draws.append(assemble.raw_lead(s, asked[k], got[k]) + correct.shortfall_rate(raw_b, actual, swing, PAST) * swing[2026])
low, high = np.percentile(draws, [5, 95])
# second, learn the rate without each past midterm in turn
left_out = {y: raw_2026 + correct.shortfall_rate(practice, actual, swing, [o for o in PAST if o != y]) * swing[2026] for y in PAST}

w, prev, v = s["w"], s["prev"], s["w"] * s["turnout"]
ai_turnout = spread.fill_in(s["X"], asked, got[:, 0])
plain = np.array([people.read_answer(a) for a in run["no_news_answers"]])
pos = np.array(run["no_news_positions"])
both = ~np.isnan(plain[:, 1]) & ~np.isnan(got[pos, 1])
news_effect = 100 * float(np.mean(got[pos, 1][both] - plain[:, 1][both]))
base = correct.baselines()

print("PAST MIDTERMS (Democratic lead in points; each year handled as if it had not happened yet)")
print(f"  {'':<6}{'actual':>9}{'AI + turnout':>14}{'full model':>12}{'miss':>7}{'polls':>9}{'miss':>7}{'specials only':>15}{'miss':>7}")
for y, t in past_test.items():
    print(f"  {y:<6}{show_lead(t['actual']):>9}{show_lead(t['ai_voters_and_turnout']):>14}{show_lead(t['full_model']):>12}{t['full_model'] - t['actual']:>+7.1f}"
          f"{show_lead(t['polls']):>9}{t['polls'] - t['actual']:>+7.1f}{show_lead(t['special_elections_only']):>15}{t['special_elections_only'] - t['actual']:>+7.1f}")
avg = lambda k: float(np.mean([abs(t[k] - t["actual"]) for t in past_test.values()]))
print(f"  average miss: full model {avg('full_model'):.1f}, polls {avg('polls'):.1f}, special elections only {avg('special_elections_only'):.1f}, "
      f"AI + turnout {avg('ai_voters_and_turnout'):.1f}")

print(f"\n2026 HOUSE VOTE. Actual: {show_lead(result)}")
table = {"Full model": forecast, "AI voters + turnout model, nothing added": raw_2026, **base}
for name, x in sorted(table.items(), key=lambda kv: abs(kv[1] - result)):
    print(f"  {name:<42} {show_lead(x):>8}   miss {x - result:+5.1f}")
print(f"\nshortfall rate {rate:.3f} x special-election swing {swing[2026]:+.1f} = {rate * swing[2026]:+.1f} points added")
print(f"9 in 10 range when the voters are redrawn: {show_lead(low)} to {show_lead(high)}")
print("leaving each past midterm out of the learning: " + ", ".join(f"{y} {show_lead(x)}" for y, x in left_out.items()))
print(f"turnout balance aimed for: {s['aim']['target']:.3f} (special elections {s['aim']['from_special_elections']:.3f}, "
      f"North Carolina early vote {s['aim']['from_nc_early_vote']:.3f})")
print(f"who shows up, by 2024 vote: Harris voters minus Trump voters {100 * (v[prev == 'D'].sum() - v[prev == 'R'].sum()) / v.sum():+.1f} points; "
      f"turnout {100 * v.sum() / w.sum():.0f}% (the AI voters say {100 * np.sum(w * ai_turnout) / w.sum():.0f}%)")
print(f"the news moved the chance of voting Democratic by {news_effect:+.1f} points on average (1,000 voters asked both ways)")
save("5_national.json", {"actual": result, "full_model": forecast, "ai_voters_and_turnout": raw_2026, "added_back": rate * swing[2026],
                         "shortfall_rate": rate, "special_election_swing": swing, "range_90_redrawing_voters": [low, high],
                         "leaving_out_each_past_midterm": left_out, "turnout_balance": s["aim"],
                         "electorate_harris_minus_trump": 100 * (v[prev == "D"].sum() - v[prev == "R"].sum()) / v.sum(),
                         "turnout_model": v.sum() / w.sum(), "turnout_ai_says": float(np.sum(w * ai_turnout) / w.sum()),
                         "news_effect_points": news_effect, "baselines": base, "past_midterms": past_test,
                         "past_average_miss": {k: avg(k) for k in ("full_model", "polls", "ai_voters_and_turnout", "special_elections_only")},
                         "answers_read": int((~np.isnan(got[:, 1])).sum()), "draws": DRAWS})
