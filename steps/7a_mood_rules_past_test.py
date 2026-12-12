# Step 7a. Is North Carolina alone the right early vote signal? A test on past midterms only.
# Eight ways of setting the mood are tried on 2014, 2018 and 2022 (see RULES in crowd/mood.py).
# Each one predicts the national turnout balance from what was known before that election.
# The headline in step 5 uses the North Carolina rule either way. This step does not touch 2026.
# Run: python steps/7a_mood_rules_past_test.py

import numpy as np

from common import save
from crowd import mood, people, turnout

PAST = (2010, 2014, 2018, 2022)
d = people.load(2024, PAST)
real = {y: turnout.real_balance(d, y) for y in PAST}
out = {"real_balance": real, "rules": {}}
TEST = (2014, 2018, 2022)
print(f"{'':<22}" + "".join(f"{y:>22}" for y in TEST) + f"{'average miss':>16}")
for rule in mood.RULES:
    row, misses = {}, []
    for y in TEST:
        aim = mood.target_balance(y, {o: v for o, v in real.items() if o != y}, rule)
        miss = 100 * (aim["target"] / real[y] - 1)
        row[y] = {**aim, "actual": real[y], "miss_percent": miss}
        misses.append(abs(miss))
    out["rules"][rule] = {"by_year": row, "average_miss_percent": float(np.mean(misses))}
    print(f"{rule:<22}" + "".join(f"{row[y]['target']:>10.3f} ({row[y]['miss_percent']:+5.1f}%)   " for y in TEST) + f"{np.mean(misses):>12.1f}%")
print(f"{'actual':<22}" + "".join(f"{real[y]:>10.3f}            " for y in TEST))
for y in TEST:
    change, states = mood.many_states_change(y)
    print(f"{y}: {len(states)} states with both midterms ({', '.join(states)}); mean change {change:+.3f}, median {mood.many_states_change(y, 'median')[0]:+.3f}")
pres = mood.presidential_year_balance()
for y in TEST:
    change, states = mood.change_since_president(y)
    print(f"{y}: {len(states)} states with the presidential election before ({', '.join(states)}); mean change {change:+.3f}; real balance in {y - 2}: {pres[y - 2]:.3f}")
best = min(out["rules"], key=lambda r: out["rules"][r]["average_miss_percent"])
# the current rule stays unless another one beats it on the past
chosen = best if out["rules"][best]["average_miss_percent"] < out["rules"]["nc_history"]["average_miss_percent"] else "nc_history"
out["chosen"] = chosen
print(f"\nsmallest average miss: {best}. Rule to use: {chosen} ({mood.RULES[chosen]})")
save("7a_mood_rules_past_test.json", out)
