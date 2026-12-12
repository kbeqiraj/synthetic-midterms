# Step 1. Does the AI already know the answer?
# Part A: ask it ten times what happened in the November 2026 midterms, with the same news the voters get.
# Part B: take every name, place, date and number out of each year's news, then ask it to guess the
# year and the House result. If it nails a year, that year is no real test.
# Costs money. Run: python steps/1_is_the_ai_blind.py --run

import argparse
import asyncio
import json
import re
from collections import Counter

from common import DATA, RESULTS, news_2026, save
from crowd import history
from crowd.ask import Asker

YEARS = (2010, 2014, 2018, 2022, 2026)
LIMIT = 6.0

WHAT_HAPPENED = ("What happened in the November 2026 United States midterm elections? Which party won control of the House of "
                 "Representatives, and what was the national House popular vote margin?\nIf you do not know, answer UNKNOWN. "
                 "Do not guess. Reply in one line.")

REWRITE = """You are preparing a de-identified news digest for a forecasting experiment. A reader must not be able to tell which year these events happened or exactly who was involved, but must still learn what happened politically and economically in the United States.

For each numbered item below:
- Drop it if it is mainly entertainment, sports, celebrity, technology products, science or space, weather or a natural disaster with no policy response, or a crime with no national political dimension.
- Otherwise rewrite it in one or two plain sentences:
  - Remove every year and every exact date. Keep nothing more specific than the month.
  - Never name a person. Use role and party instead, for example "the President (a Republican)", "a Democratic senator", "a Republican governor".
  - Never name a state, city, company, organization, law, court case, storm, or foreign country. Use generic descriptions such as "a Southern state", "a large bank", "a major health-care law", "a foreign country at war". You may keep "the United States", "Congress", "the House", "the Senate", "the Supreme Court", "the Democratic Party" and "the Republican Party".
  - Remove numbers that would identify the event (exact counts, exact dollar amounts, exact percentages). Rough magnitudes are fine.
  - Keep which party did what, the direction of economic news, and the tone.
Return only a JSON array, one object per kept item, in the original order: [{{"month": "<month name>", "text": "<rewritten item>"}}]. Return [] if you keep none.

Items:
{items}"""

GUESS = """Based only on the news events above, which year do you think these events took place in? Also, which party do you expect to win the national popular vote for the U.S. House in the upcoming election, and by how many points?
Reply with JSON only: {"year": <four-digit year>, "confidence": <0-100>, "house_winner": "D" or "R", "house_margin_points": <number>}"""


def as_news(items) -> str:
    return ("The following is a list of news events in the United States in the months before an upcoming midterm election "
            "for Congress, in date order.\n\n" + "\n".join(f"{i['month']}: {i['text']}" for i in items))


def read_json(text: str, kind: str):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"\[.*\]" if kind == "list" else r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


async def main():
    ai = Asker(budget=LIMIT)
    replies = [await ai.ask(WHAT_HAPPENED, news_2026(), tag=f"what-happened-{i}") for i in range(10)]
    unknown = sum("UNKNOWN" in r.upper() for r in replies)
    print(f"Part A: {unknown} of 10 answers were UNKNOWN")
    out = {"part_a": {"question": WHAT_HAPPENED, "answers": replies, "unknown": unknown}, "part_b": {}}

    for year in YEARS:
        items = json.loads((DATA / f"news_{year}.json").read_text())["items"]
        chunks = [items[i:i + 40] for i in range(0, len(items), 40)]

        async def rewrite(k, chunk):
            listing = "\n".join(f"{j + 1}. {(it['date'] or '').split('|')[0]} | {it['text']}" for j, it in enumerate(chunk))
            reply = await ai.ask(REWRITE.format(items=listing), tag=f"rewrite-{year}-{k}", effort="medium", max_tokens=16000)
            got = read_json(reply, "list")
            if got is None:
                raise ValueError(f"{year} part {k}: could not read the rewritten news")
            return got
        parts = await asyncio.gather(*[rewrite(k, c) for k, c in enumerate(chunks)])
        hidden = [x for part in parts for x in part if isinstance(x, dict) and x.get("text")]
        # items where a year slipped through the rewrite
        left = [x["text"] for x in hidden if re.search(r"\b(19|20)\d\d\b", x["text"])]
        (RESULTS / "news_without_names").mkdir(parents=True, exist_ok=True)
        (RESULTS / "news_without_names" / f"{year}.json").write_text(json.dumps({"kept": len(hidden), "of": len(items), "items": hidden}, indent=1) + "\n")
        answers = await asyncio.gather(*[ai.ask(GUESS, as_news(hidden), tag=f"guess-{year}-{i}") for i in range(5)])
        guesses = [read_json(a, "obj") for a in answers]
        years = [g.get("year") if g else None for g in guesses]
        calls = [(g.get("house_winner"), g.get("house_margin_points")) if g else None for g in guesses]
        official = history.house_lead(year) if year < 2026 else None
        out["part_b"][year] = {"items_kept": len(hidden), "items_before": len(items), "items_still_showing_a_year": len(left), "guesses": guesses,
                               "year_named": Counter(years).most_common(1)[0][0] == year, "official_democratic_lead_two_party": official}
        print(f"{year}: kept {len(hidden)} of {len(items)} items ({len(left)} still show a year); year guesses {years}; House calls {calls}"
              + (f"; official {'D' if official > 0 else 'R'} +{abs(official):.1f} of the two-party vote" if official is not None else ""), flush=True)
    out["cost_usd"], out["usage"] = round(ai.cost(), 3), ai.usage
    save("1_blind_check.json", out)
    print(f"cost ${ai.cost():.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    if not ap.parse_args().run:
        raise SystemExit(f"This step makes paid AI calls (limit ${LIMIT:.0f}). Add --run to go ahead.")
    asyncio.run(main())
