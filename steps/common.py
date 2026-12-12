# Small helpers the steps share.

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
RESULTS = ROOT / "results"
DATA = ROOT / "data"
ELECTION_DAY = {2010: "November 2, 2010", 2014: "November 4, 2014", 2018: "November 6, 2018", 2022: "November 8, 2022",
                2026: "November 3, 2026"}
PAST_MIDTERMS = (2010, 2014, 2018, 2022)


def news(year: int = 2026) -> str:
    items = json.loads((DATA / f"news_{year}.json").read_text())["items"]
    return (f"The following is a list of news events in the United States between July and early November {year}, in date order. "
            f"It describes what was happening in the months before the {ELECTION_DAY[year]} election.\n\n"
            + "\n".join(f"{i['date']}: {i['text']}" if i["date"] else i["text"] for i in items))


def news_2026() -> str:
    return news(2026)


def save(name: str, obj) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(obj, indent=1, default=float) + "\n")


def show_lead(x: float) -> str:
    return f"D +{x:.1f}" if x >= 0 else f"R +{-x:.1f}"
