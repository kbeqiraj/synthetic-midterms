# Step 6. A harder check: the 2026 Senate and governor races, state by state. No AI calls.
# The voters were asked about the House, not about these candidates, so this tests the mood in
# each state and not the candidates. The same points are added back in every state as nationally.
# Run: python steps/6_state_races.py

import json

import numpy as np
import pandas as pd

from common import DATA, RESULTS, show_lead
from crowd import assemble, spread

s = assemble.setup(2026)
_, asked, got = assemble.read_run(s, "4_answers_2026.json")
added = json.loads((RESULTS / "5_national.json").read_text())["added_back"]
p_dem = spread.fill_in(s["X"], asked, got[:, 1])
state = s["pool"].state.astype(str).values
voters_asked = pd.Series(state[asked]).value_counts()
official = json.loads((DATA / "results_2026_states.json").read_text())

out = []
for race in ("senate", "governor"):
    for name, (dem, rep) in official[race].items():
        # only races that were really D against R
        if dem is None or rep is None or dem + rep < 85:
            continue
        others = 100 - dem - rep
        if others > max(dem, rep) or (others > min(dem, rep) and others > 15):
            continue
        m = state == name
        before = spread.lead(s["w"][m], s["turnout"][m], p_dem[m])
        out.append({"race": race, "state": name, "actual": 100 * (dem - rep) / (dem + rep), "ai_voters_and_turnout": before,
                    "full_model": before + added, "voters_asked": int(voters_asked.get(name, 0))})
r = pd.DataFrame(out)
r.to_csv(RESULTS / "6_state_races.csv", index=False)
for race in ("senate", "governor"):
    g = r[r.race == race].sort_values("actual")
    print(f"\n{race.upper()} ({len(g)} races)     asked    actual   full model")
    for q in g.itertuples():
        print(f"  {q.state:<16}{q.voters_asked:>8} {show_lead(q.actual):>9} {show_lead(q.full_model):>12}")
print("\nSUMMARY (points; miss = model minus actual)")
summary = {}
for label, g in (("Senate", r[r.race == "senate"]), ("Governor", r[r.race == "governor"]), ("Both", r), ("States with 100+ voters asked", r[r.voters_asked >= 100])):
    e0, e1 = g.ai_voters_and_turnout - g.actual, g.full_model - g.actual
    summary[label] = {"races": len(g), "before_mean_miss": e0.mean(), "before_average_size": e0.abs().mean(), "full_mean_miss": e1.mean(),
                      "full_average_size": e1.abs().mean(), "right_winner": float(np.mean((g.full_model > 0) == (g.actual > 0)))}
    print(f"  {label:<30} {len(g):>2} races   before adding back: mean miss {e0.mean():+5.1f}, average size {e0.abs().mean():4.1f}   "
          f"full model: mean miss {e1.mean():+5.1f}, average size {e1.abs().mean():4.1f}   right winner {100 * summary[label]['right_winner']:.0f}%")
summary["correlation_with_actual"] = float(np.corrcoef(r.full_model, r.actual)[0, 1])
print(f"  how well the order of states matches (correlation): {summary['correlation_with_actual']:.2f}")
(RESULTS / "6_state_summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
