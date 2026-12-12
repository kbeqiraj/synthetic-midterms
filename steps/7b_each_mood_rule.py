# Step 7b. The whole model under each of the eight mood rules, on the same saved AI answers.
# The correction rate uses the real turnout of the past years, so it is the same under every rule.
# Only the turnout changes. No AI calls.
# Run: python steps/7b_each_mood_rule.py

import numpy as np

from common import save, show_lead
from crowd import assemble, correct, history, mood

PAST = assemble.PAST_MIDTERMS
swing = mood.special_election_swing()
actual = {y: history.house_lead(y) for y in PAST}
result = correct.actual_2026()

S, runs = {}, {}
for y in (*PAST, 2026):
    S[y] = assemble.setup(y)
    _, asked, got = assemble.read_run(S[y], f"3_practice_{y}.json" if y != 2026 else "4_answers_2026.json")
    runs[y] = (asked, got)

real = S[2026]["real"]
practice = {y: assemble.raw_lead(assemble.with_real_turnout(S[y], real[y]), *runs[y]) for y in PAST}
rate = correct.shortfall_rate(practice, actual, swing, PAST)

out = {}
print(f"{'rule':<23}{'2010':>7}{'2014':>7}{'2018':>7}{'2022':>7}{'past avg':>10} | {'balance 2026':>13}{'electorate':>12}{'AI+turnout':>12}{'added':>7}{'2026':>9}{'miss':>7}")
for rule in mood.RULES:
    raw = {y: assemble.raw_lead(assemble.with_rule(S[y], rule), *runs[y]) for y in PAST}
    past = {y: raw[y] + correct.shortfall_rate(practice, actual, swing, [o for o in PAST if o != y]) * swing[y] - actual[y] for y in PAST}
    s = assemble.with_rule(S[2026], rule)
    raw_2026 = assemble.raw_lead(s, *runs[2026])
    forecast = raw_2026 + rate * swing[2026]
    v = s["w"] * s["turnout"]
    electorate = 100 * (v[s["prev"] == "D"].sum() - v[s["prev"] == "R"].sum()) / v.sum()
    avg = float(np.mean([abs(x) for x in past.values()]))
    out[rule] = {"description": mood.RULES[rule], "past_misses": past, "past_average_miss": avg, "turnout_balance_2026": s["aim"],
                 "electorate_harris_minus_trump": electorate, "ai_voters_and_turnout": raw_2026, "shortfall_rate": rate,
                 "added_back": rate * swing[2026], "full_model": forecast, "miss": forecast - result}
    print(f"{rule:<23}" + "".join(f"{past[y]:>+7.1f}" for y in PAST) + f"{avg:>10.1f} | {s['aim']['target']:>13.3f}{electorate:>+12.1f}{show_lead(raw_2026):>12}"
          f"{rate * swing[2026]:>+7.1f}{show_lead(forecast):>9}{forecast - result:>+7.1f}")
change, states = mood.many_states_change(2026)
print(f"\n2026: {len(states)} states with both midterms ({', '.join(states)}); mean change {change:+.3f}, median {mood.many_states_change(2026, 'median')[0]:+.3f}")
print(f"actual 2026: {show_lead(result)}")
save("7b_each_mood_rule.json", {"actual": result, "rules": out, "states_2026": states, "mean_change_2026": change})
